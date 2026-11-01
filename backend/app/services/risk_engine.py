"""
risk_engine.py
==============
PETA-JKN Risk Signal Engine — Task 2

Evaluates individual referral log documents and emits structured risk signals.
Signals are INFORMATIONAL / ADVISORY only — never blocking, never accusing.

GUARDRAILS ENFORCED:
  - No fraud language: use `perlu_ditinjau` / `informasi` only
  - Emergency (GAWAT_DARURAT) referrals bypass R1 and R2
  - Signals have severity: "perlu_ditinjau" or "informasi"
  - Every signal records evidence JSON so verifiers can understand the finding
  - No PII stored or returned — only codes, scores, and aggregate counts

SIGNAL CATALOGUE:
  R1  Service Mismatch          — FKRTL dipilih tidak menyediakan layanan yang diminta
  R2  Better Alternative Ignored — FKRTL dengan skor DWS lebih baik dilewati tanpa alasan klinis
  R3  Referral Concentration    — Pangsa rujukan FKTP→FKRTL abnormal tinggi dibanding rerata peer
  R5  Stale Data Decision       — Keputusan dibuat saat data kapasitas berusia > 720 menit

Usage (async):
    from app.services.risk_engine import RiskEngine
    signals = await RiskEngine.evaluate_referral(referral_doc, hospital_catalog)
    summary = await RiskEngine.compute_fktp_summary(db, stale_threshold_minutes=720)
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("peta_jkn.risk_engine")

# ---------------------------------------------------------------------------
# Constants (all thresholds are deterministic — not ML)
# ---------------------------------------------------------------------------

STALE_DATA_THRESHOLD_MINUTES = 720          # R5: 12 hours
R3_CONCENTRATION_ABSOLUTE_THRESHOLD = 0.30  # R3: > 30% of FKTP's referrals to a single FKRTL
R3_MIN_REFERRALS_TO_TRIGGER = 10            # R3: only fire when FKTP has ≥10 referrals total
R2_DWS_GAP_THRESHOLD = 0.05                 # R2: ignored alt score > selected score + this gap
R2_DATA_AGE_FRESHNESS_BONUS_MINUTES = 120   # R2: ignored alt must also have data_age ≤ this value
SMALL_CELL_HIDE_THRESHOLD = 5               # Dashboard: rows with count ≤ 5 are suppressed

# Hospital service catalog — mirrors seed_data.py
# Loaded once at module level; can be replaced by a DB lookup in production.
KNOWN_HOSPITAL_SERVICES: Dict[str, List[str]] = {
    "RS-KDS-01": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-02": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-03": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-04": ["POLI_PENYAKIT_DALAM", "POLI_BEDAH"],
}

# ---------------------------------------------------------------------------
# Data models (plain dicts — no Pydantic dep for pure service layer)
# ---------------------------------------------------------------------------

def _make_signal(
    signal_code: str,
    severity: str,               # "perlu_ditinjau" | "informasi"
    title_id: str,               # Indonesian short title shown in UI
    description_id: str,         # Indonesian description for verifier
    evidence: Dict[str, Any],
    referral_code: Optional[str] = None,
    fktp_code: Optional[str] = None,
    hospital_code: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "signal_code": signal_code,
        "severity": severity,
        "title": title_id,
        "description": description_id,
        "evidence": evidence,
        "referral_code": referral_code,
        "fktp_code": fktp_code,
        "hospital_code": hospital_code,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Individual referral evaluators
# ---------------------------------------------------------------------------

def _check_r1_service_mismatch(
    referral: Dict[str, Any],
    hospital_catalog: Optional[Dict[str, List[str]]] = None,
) -> Optional[Dict[str, Any]]:
    """
    R1 — Service Mismatch
    Fires when the selected FKRTL's service catalog does not include the requested service.
    Bypassed entirely for GAWAT_DARURAT referrals per guardrail spec.
    """
    referral_type = referral.get("referral_type", "RAWAT_JALAN")
    if referral_type == "GAWAT_DARURAT":
        return None  # Exempt — emergency bypass

    hospital_code = referral.get("hospital_code", "")
    service_code  = referral.get("service_code", "")

    catalog = hospital_catalog or KNOWN_HOSPITAL_SERVICES
    hosp_services = catalog.get(hospital_code)

    if hosp_services is None:
        # Hospital not in catalog — cannot determine mismatch; skip
        return None

    if service_code in hosp_services:
        return None  # No mismatch

    return _make_signal(
        signal_code="R1",
        severity="perlu_ditinjau",
        title_id="Ketidaksesuaian Layanan (R1)",
        description_id=(
            f"Layanan '{service_code}' yang diminta kemungkinan tidak tersedia "
            f"di faskes tujuan '{hospital_code}'. "
            "Silakan verifikasi katalog layanan rumah sakit terkait."
        ),
        evidence={
            "service_code_requested": service_code,
            "hospital_code": hospital_code,
            "hospital_known_services": hosp_services,
            "referral_type": referral_type,
            "kode_alasan": referral.get("kode_alasan"),
        },
        referral_code=referral.get("referral_code"),
        fktp_code=referral.get("fktp_code"),
        hospital_code=hospital_code,
    )


def _check_r2_better_alternative_ignored(
    referral: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    R2 — Better Alternative Ignored
    Fires when cuplikan_kandidat contains a non-selected candidate with:
      - total_dws_score > selected score + R2_DWS_GAP_THRESHOLD, AND
      - data_age_minutes ≤ R2_DATA_AGE_FRESHNESS_BONUS_MINUTES

    Bypassed for GAWAT_DARURAT and for clinical reasons
    (LAYANAN_HANYA_DI_TUJUAN / TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA).
    """
    referral_type = referral.get("referral_type", "RAWAT_JALAN")
    if referral_type == "GAWAT_DARURAT":
        return None

    kode_alasan = referral.get("kode_alasan", "")
    clinical_exemptions = {
        "LAYANAN_HANYA_DI_TUJUAN",
        "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA",
        "GAWAT_DARURAT",
    }
    if kode_alasan in clinical_exemptions:
        return None

    candidates: List[Dict] = referral.get("cuplikan_kandidat", []) or []
    if len(candidates) < 2:
        return None  # Only one candidate, nothing to compare

    # Find selected candidate
    selected = next((c for c in candidates if c.get("is_selected")), None)
    if selected is None:
        return None

    selected_score = selected.get("total_dws_score") or 0.0

    # Find best non-selected candidate with fresh data
    best_ignored = None
    best_ignored_score = selected_score + R2_DWS_GAP_THRESHOLD

    for c in candidates:
        if c.get("is_selected"):
            continue
        c_score    = c.get("total_dws_score") or 0.0
        c_data_age = c.get("data_age_minutes") or 9999.0
        if c_score > best_ignored_score and c_data_age <= R2_DATA_AGE_FRESHNESS_BONUS_MINUTES:
            best_ignored = c
            best_ignored_score = c_score

    if best_ignored is None:
        return None

    score_gap = round(best_ignored_score - selected_score, 4)
    return _make_signal(
        signal_code="R2",
        severity="perlu_ditinjau",
        title_id="Alternatif Lebih Baik Dilewati (R2)",
        description_id=(
            f"Terdapat faskes alternatif ('{best_ignored.get('hospital_code')}') "
            f"dengan skor DWS {best_ignored_score:.3f} "
            f"(selisih +{score_gap:.3f} dari faskes dipilih) "
            f"dan data kapasitas berusia {best_ignored.get('data_age_minutes', 'N/A')} menit "
            f"yang dilewati. Alasan rujukan: '{kode_alasan}'. "
            "Silakan verifikasi apakah ada pertimbangan klinis yang mendukung pilihan ini."
        ),
        evidence={
            "selected_hospital": selected.get("hospital_code"),
            "selected_dws_score": selected_score,
            "ignored_hospital": best_ignored.get("hospital_code"),
            "ignored_dws_score": best_ignored_score,
            "dws_gap": score_gap,
            "ignored_data_age_minutes": best_ignored.get("data_age_minutes"),
            "kode_alasan": kode_alasan,
            "referral_type": referral_type,
        },
        referral_code=referral.get("referral_code"),
        fktp_code=referral.get("fktp_code"),
        hospital_code=referral.get("hospital_code"),
    )


def _check_r5_stale_data(
    referral: Dict[str, Any],
    stale_threshold_minutes: float = STALE_DATA_THRESHOLD_MINUTES,
) -> Optional[Dict[str, Any]]:
    """
    R5 — Stale Data Decision (severity: informasi)
    Fires when ALL candidate snapshots have data_age_minutes > threshold,
    meaning the doctor's decision was based on outdated capacity information.
    """
    candidates: List[Dict] = referral.get("cuplikan_kandidat", []) or []
    if not candidates:
        return None

    ages = [c.get("data_age_minutes") for c in candidates if c.get("data_age_minutes") is not None]
    if not ages:
        return None

    max_age = max(ages)
    min_age = min(ages)

    if min_age <= stale_threshold_minutes:
        return None  # At least one fresh snapshot was available

    return _make_signal(
        signal_code="R5",
        severity="informasi",
        title_id="Keputusan Berdasar Data Usang (R5)",
        description_id=(
            f"Seluruh data kapasitas kandidat faskes pada saat rujukan dibuat "
            f"berusia ≥ {stale_threshold_minutes:.0f} menit "
            f"(rentang: {min_age:.0f}–{max_age:.0f} menit). "
            "Data kapasitas mungkin tidak mencerminkan kondisi aktual faskes pada saat itu."
        ),
        evidence={
            "stale_threshold_minutes": stale_threshold_minutes,
            "min_data_age_minutes": min_age,
            "max_data_age_minutes": max_age,
            "candidate_count": len(candidates),
            "all_stale": True,
        },
        referral_code=referral.get("referral_code"),
        fktp_code=referral.get("fktp_code"),
        hospital_code=referral.get("hospital_code"),
    )


# ---------------------------------------------------------------------------
# Per-referral evaluation entry point
# ---------------------------------------------------------------------------

def evaluate_referral_sync(
    referral: Dict[str, Any],
    hospital_catalog: Optional[Dict[str, List[str]]] = None,
    stale_threshold_minutes: float = STALE_DATA_THRESHOLD_MINUTES,
) -> List[Dict[str, Any]]:
    """
    Evaluate a single referral document and return all applicable signals.
    Synchronous — safe to call from both sync and async contexts.
    """
    signals: List[Dict[str, Any]] = []

    r1 = _check_r1_service_mismatch(referral, hospital_catalog)
    if r1:
        signals.append(r1)

    r2 = _check_r2_better_alternative_ignored(referral)
    if r2:
        signals.append(r2)

    r5 = _check_r5_stale_data(referral, stale_threshold_minutes)
    if r5:
        signals.append(r5)

    return signals


# ---------------------------------------------------------------------------
# R3 — Concentration (FKTP-level, requires full dataset aggregate)
# ---------------------------------------------------------------------------

def compute_r3_concentration_signals(
    fktp_hospital_counts: Dict[str, Dict[str, int]],
) -> List[Dict[str, Any]]:
    """
    R3 — Referral Concentration
    Takes a pre-aggregated map of {fktp_code: {hospital_code: count}}
    and returns R3 signals for any (FKTP, FKRTL) pair where share > threshold.

    Called by the router after DB aggregation — not per-referral.

    Args:
        fktp_hospital_counts: dict mapping fktp_code → {hospital_code → count}

    Returns:
        List of R3 signal dicts
    """
    signals: List[Dict[str, Any]] = []

    # Compute overall peer average share per hospital across all FKTPs
    # peer_avg[hospital_code] = mean share across FKTPs that sent ≥1 referral there
    all_hospital_totals: Dict[str, int] = {}
    grand_total = 0
    for fktp_code, hosp_counts in fktp_hospital_counts.items():
        for hc, cnt in hosp_counts.items():
            all_hospital_totals[hc] = all_hospital_totals.get(hc, 0) + cnt
            grand_total += cnt

    peer_avg: Dict[str, float] = {}
    fktp_count_with_referrals = len(fktp_hospital_counts)
    if fktp_count_with_referrals > 0:
        for hc, total in all_hospital_totals.items():
            peer_avg[hc] = total / grand_total if grand_total else 0.0

    for fktp_code, hosp_counts in fktp_hospital_counts.items():
        fktp_total = sum(hosp_counts.values())
        if fktp_total < R3_MIN_REFERRALS_TO_TRIGGER:
            continue  # Not enough data to flag

        for hospital_code, count in hosp_counts.items():
            share = count / fktp_total if fktp_total else 0.0
            if share <= R3_CONCENTRATION_ABSOLUTE_THRESHOLD:
                continue

            avg = peer_avg.get(hospital_code, 0.0)
            # Only flag if this FKTP's share is significantly above the peer average
            if avg > 0 and share < avg * 1.5 and share < R3_CONCENTRATION_ABSOLUTE_THRESHOLD + 0.10:
                continue  # Not abnormal enough

            signals.append(_make_signal(
                signal_code="R3",
                severity="perlu_ditinjau",
                title_id="Konsentrasi Rujukan Abnormal (R3)",
                description_id=(
                    f"{share*100:.1f}% dari seluruh rujukan FKTP '{fktp_code}' "
                    f"diarahkan ke satu faskes ({hospital_code}). "
                    f"Rerata peer lintas FKTP ke faskes ini: {avg*100:.1f}%. "
                    "Silakan tinjau apakah terdapat pertimbangan klinis atau administratif "
                    "yang mendasari pola ini."
                ),
                evidence={
                    "fktp_referral_count_to_hospital": count,
                    "fktp_total_referrals": fktp_total,
                    "share_pct": round(share * 100, 2),
                    "peer_avg_share_pct": round(avg * 100, 2),
                    "threshold_pct": R3_CONCENTRATION_ABSOLUTE_THRESHOLD * 100,
                },
                fktp_code=fktp_code,
                hospital_code=hospital_code,
            ))

    return signals


# ---------------------------------------------------------------------------
# Async aggregation entry points (called by the router)
# ---------------------------------------------------------------------------

async def compute_dashboard_summary(
    db,
    stale_threshold_minutes: float = STALE_DATA_THRESHOLD_MINUTES,
    hospital_catalog: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, Any]:
    """
    Full dashboard aggregation pipeline.

    1. Load all synthetic referral documents from DB
    2. Run R1, R2, R5 per referral
    3. Aggregate counts for R3
    4. Run R3 concentration check
    5. Build per-FKTP summary rows (with small-cell hiding)
    6. Compute top-level KPI cards
    7. Build data quality panel

    Returns a serialisable dict ready to be returned by the router.

    SMALL CELL HIDING:
        Any (FKTP, FKRTL) combination or FKTP row where
        total_referrals <= SMALL_CELL_HIDE_THRESHOLD is suppressed
        to protect anonymity (even though data is synthetic — the architecture
        is correct so it works on real data too).
    """
    catalog = hospital_catalog or KNOWN_HOSPITAL_SERVICES

    # ------------------------------------------------------------------
    # 1. Fetch referrals (only fields needed — projection reduces memory)
    # ------------------------------------------------------------------
    projection = {
        "referral_code": 1,
        "fktp_code": 1,
        "fktp_name": 1,
        "hospital_code": 1,
        "hospital_name": 1,
        "service_code": 1,
        "referral_type": 1,
        "kode_alasan": 1,
        "cuplikan_kandidat": 1,
        "is_simulation": 1,
        "created_at": 1,
        "status": 1,
        "data_source": 1,
        "_anomaly_label": 1,
    }
    cursor = db.referrals.find({}, projection)
    referrals = await cursor.to_list(length=10000)

    total_referrals = len(referrals)
    if total_referrals == 0:
        return _empty_summary()

    # ------------------------------------------------------------------
    # 2. Per-referral R1 / R2 / R5 evaluation
    # ------------------------------------------------------------------
    all_signals: List[Dict[str, Any]] = []
    signals_by_referral: Dict[str, List[str]] = {}  # ref_code → [signal_codes]

    # Aggregation structures for R3
    fktp_hospital_counts: Dict[str, Dict[str, int]] = {}

    # Per-FKTP tracking
    fktp_meta: Dict[str, Dict[str, Any]] = {}

    for ref in referrals:
        ref_code  = ref.get("referral_code", "")
        fktp_code = ref.get("fktp_code", "UNKNOWN")
        hosp_code = ref.get("hospital_code", "UNKNOWN")

        # Track FKTP→FKRTL counts for R3
        if fktp_code not in fktp_hospital_counts:
            fktp_hospital_counts[fktp_code] = {}
        fktp_hospital_counts[fktp_code][hosp_code] = (
            fktp_hospital_counts[fktp_code].get(hosp_code, 0) + 1
        )

        # Track FKTP metadata
        if fktp_code not in fktp_meta:
            fktp_meta[fktp_code] = {
                "fktp_code": fktp_code,
                "fktp_name": ref.get("fktp_name", fktp_code),
                "total_referrals": 0,
                "signal_codes": set(),
                "perlu_ditinjau_count": 0,
                "informasi_count": 0,
                "kode_alasan_counts": {},
            }
        fktp_meta[fktp_code]["total_referrals"] += 1

        # Count kode_alasan distribution
        alasan = ref.get("kode_alasan", "TIDAK_DIKETAHUI")
        fktp_meta[fktp_code]["kode_alasan_counts"][alasan] = (
            fktp_meta[fktp_code]["kode_alasan_counts"].get(alasan, 0) + 1
        )

        # R1 / R2 / R5
        ref_signals = evaluate_referral_sync(ref, catalog, stale_threshold_minutes)
        for sig in ref_signals:
            all_signals.append(sig)
            fktp_meta[fktp_code]["signal_codes"].add(sig["signal_code"])
            if sig["severity"] == "perlu_ditinjau":
                fktp_meta[fktp_code]["perlu_ditinjau_count"] += 1
            else:
                fktp_meta[fktp_code]["informasi_count"] += 1
        if ref_code:
            signals_by_referral[ref_code] = [s["signal_code"] for s in ref_signals]

    # ------------------------------------------------------------------
    # 3. R3 concentration signals (FKTP-level)
    # ------------------------------------------------------------------
    r3_signals = compute_r3_concentration_signals(fktp_hospital_counts)
    for sig in r3_signals:
        all_signals.append(sig)
        fc = sig.get("fktp_code", "UNKNOWN")
        if fc in fktp_meta:
            fktp_meta[fc]["signal_codes"].add("R3")
            fktp_meta[fc]["perlu_ditinjau_count"] += 1

    # ------------------------------------------------------------------
    # 4. Build per-FKTP summary rows (with small-cell hiding)
    # ------------------------------------------------------------------
    fktp_rows = []
    hidden_row_count = 0

    for fktp_code, meta in fktp_meta.items():
        total = meta["total_referrals"]

        # Small Cell Hiding — suppress rows with very low referral counts
        if total <= SMALL_CELL_HIDE_THRESHOLD:
            hidden_row_count += 1
            continue

        signal_codes = sorted(meta["signal_codes"])
        has_r3 = any(
            s.get("fktp_code") == fktp_code
            for s in r3_signals
        )

        fktp_rows.append({
            "fktp_code": fktp_code,
            "fktp_name": meta["fktp_name"],
            "total_referrals": total,
            "perlu_ditinjau_count": meta["perlu_ditinjau_count"],
            "informasi_count": meta["informasi_count"],
            "total_signals": meta["perlu_ditinjau_count"] + meta["informasi_count"],
            "signal_codes": signal_codes,
            "has_concentration_signal": has_r3,
            "kode_alasan_distribution": meta["kode_alasan_counts"],
            "small_cell_hidden": False,
        })

    # Sort: most signals first
    fktp_rows.sort(key=lambda r: r["perlu_ditinjau_count"], reverse=True)

    # ------------------------------------------------------------------
    # 5. Signal type breakdown (for KPI cards)
    # ------------------------------------------------------------------
    signal_counts_by_code: Dict[str, int] = {}
    total_perlu_ditinjau = 0
    total_informasi = 0
    for sig in all_signals:
        code = sig["signal_code"]
        signal_counts_by_code[code] = signal_counts_by_code.get(code, 0) + 1
        if sig["severity"] == "perlu_ditinjau":
            total_perlu_ditinjau += 1
        else:
            total_informasi += 1

    # ------------------------------------------------------------------
    # 6. Data quality panel
    # ------------------------------------------------------------------
    refs_with_snapshots = sum(1 for r in referrals if r.get("cuplikan_kandidat"))
    refs_with_structured_reason = sum(
        1 for r in referrals
        if r.get("kode_alasan") and r.get("kode_alasan") != "TIDAK_DIKETAHUI"
    )
    refs_stale = signal_counts_by_code.get("R5", 0)
    kode_alasan_global: Dict[str, int] = {}
    for ref in referrals:
        a = ref.get("kode_alasan", "TIDAK_DIKETAHUI")
        kode_alasan_global[a] = kode_alasan_global.get(a, 0) + 1

    data_quality = {
        "total_referrals_analyzed": total_referrals,
        "with_candidate_snapshot_pct": round(refs_with_snapshots / total_referrals * 100, 1),
        "with_structured_reason_pct": round(refs_with_structured_reason / total_referrals * 100, 1),
        "stale_data_decision_pct": round(refs_stale / total_referrals * 100, 1),
        "kode_alasan_distribution": kode_alasan_global,
        "snapshot_coverage_note": (
            "cuplikan_kandidat tersedia pada rujukan dari UI yang mendukung Task 1. "
            "Data historis mungkin tidak memiliki snapshot."
        ),
    }

    # ------------------------------------------------------------------
    # 7. Assemble final response
    # ------------------------------------------------------------------
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        "engine_version": "RISK-ENGINE-2026-V1",
        "thresholds": {
            "stale_data_minutes": STALE_DATA_THRESHOLD_MINUTES,
            "r3_concentration_pct": R3_CONCENTRATION_ABSOLUTE_THRESHOLD * 100,
            "r2_dws_gap": R2_DWS_GAP_THRESHOLD,
            "small_cell_hide_threshold": SMALL_CELL_HIDE_THRESHOLD,
        },
        # KPI Cards
        "kpi": {
            "total_referrals": total_referrals,
            "total_signals": len(all_signals),
            "perlu_ditinjau_count": total_perlu_ditinjau,
            "informasi_count": total_informasi,
            "fktp_with_signals": sum(1 for r in fktp_rows if r["total_signals"] > 0),
            "fktp_analyzed": len(fktp_rows),
            "hidden_rows_small_cell": hidden_row_count,
        },
        # Signal type breakdown
        "signal_breakdown": signal_counts_by_code,
        # Per-FKTP table rows
        "fktp_signal_rows": fktp_rows,
        # Most recent individual signals (capped at 50 for API response size)
        "recent_signals": sorted(
            all_signals,
            key=lambda s: s.get("generated_at", ""),
            reverse=True,
        )[:50],
        # Data quality panel
        "data_quality": data_quality,
    }


def _empty_summary() -> Dict[str, Any]:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        "engine_version": "RISK-ENGINE-2026-V1",
        "kpi": {
            "total_referrals": 0,
            "total_signals": 0,
            "perlu_ditinjau_count": 0,
            "informasi_count": 0,
            "fktp_with_signals": 0,
            "fktp_analyzed": 0,
            "hidden_rows_small_cell": 0,
        },
        "signal_breakdown": {},
        "fktp_signal_rows": [],
        "recent_signals": [],
        "data_quality": {
            "total_referrals_analyzed": 0,
            "with_candidate_snapshot_pct": 0,
            "with_structured_reason_pct": 0,
            "stale_data_decision_pct": 0,
            "kode_alasan_distribution": {},
        },
        "thresholds": {
            "stale_data_minutes": STALE_DATA_THRESHOLD_MINUTES,
            "r3_concentration_pct": R3_CONCENTRATION_ABSOLUTE_THRESHOLD * 100,
            "r2_dws_gap": R2_DWS_GAP_THRESHOLD,
            "small_cell_hide_threshold": SMALL_CELL_HIDE_THRESHOLD,
        },
        "message": "Tidak ada data rujukan ditemukan. Jalankan generate_synthetic_data.py terlebih dahulu.",
    }
