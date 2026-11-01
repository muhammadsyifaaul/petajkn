"""
generate_synthetic_data.py
==========================
PETA-JKN — Synthetic Referral Log Generator (Task 4)

Populates MongoDB collection `referrals` with 1,000+ mock referral records
for the Kudus region. Deliberately injects five anomaly patterns so the
Risk Engine (Task 2) and Anomaly ML model (Task 9) have labelled ground-truth
data to detect.

ANOMALY LEGEND (stored in doc["_anomaly_label"] for ground-truth verification):
  NORMAL              — baseline, no anomaly
  CONCENTRATION       — abnormal FKTP→FKRTL share (R3 signal target)
  LAINNYA_ABUSE       — one FKTP uses LAINNYA code ≥60% (R2 signal target)
  STALE_DATA          — cuplikan_kandidat data_age_minutes > 720 (R5 signal target)
  SERVICE_MISMATCH    — service_code not in target hospital catalog (R1 signal target)
  BETTER_ALT_IGNORED  — skipped candidate has better score+fresher data (R2 signal target)

GUARDRAILS OBSERVED:
  - ZERO PII: pseudonyms only (Pasien-JKN-XXXX), no NIK/name/BPJS numbers
  - No fraud language in generated data
  - All records tagged is_simulation=True and data_source="SINTETIS_PETA_JKN_GENERATOR"
  - Does NOT drop hospitals / fktps collections

Usage:
    python scripts/generate_synthetic_data.py [--count 1200] [--seed 42]
"""

import argparse
import hashlib
import os
import random
import secrets
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from pymongo import MongoClient, ASCENDING

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = "peta_jkn_db"
WATERMARK = "DATA SINTETIS PETA-JKN — BUKAN DATA PESERTA JKN NYATA — HANYA UNTUK DEMONSTRASI PROTOTIPE"

# ---------------------------------------------------------------------------
# Reference data (mirrors seed_data.py without re-seeding hospitals/fktps)
# ---------------------------------------------------------------------------
FKTPS = [
    {"code": "FKTP-KDS-01", "name": "Puskesmas Wergu Wetan",        "coordinates": [110.8402, -6.8048]},
    {"code": "FKTP-KDS-02", "name": "Puskesmas Jati",               "coordinates": [110.8315, -6.8210]},
    {"code": "FKTP-KDS-03", "name": "Klinik Pratama Sehat Mandiri", "coordinates": [110.8520, -6.8120]},
]

HOSPITALS = [
    {
        "code": "RS-KDS-01",
        "name": "RSUD dr. Loekmono Hadi",
        "type": "Tipe B",
        "bor": 90.0,
        "coordinates": [110.8351, -6.8087],
        "services": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    },
    {
        "code": "RS-KDS-02",
        "name": "RSU 'Aisyiyah Kudus",
        "type": "Tipe C",
        "bor": 45.0,
        "coordinates": [110.8475, -6.8142],
        "services": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    },
    {
        "code": "RS-KDS-03",
        "name": "RS Mardi Rahayu",
        "type": "Tipe B",
        "bor": 70.0,
        "coordinates": [110.8250, -6.8280],
        "services": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    },
    {
        "code": "RS-KDS-04",
        "name": "RS Kumala Siwi Mijen",
        "type": "Tipe D",
        "bor": 38.9,
        "coordinates": [110.7920, -6.8390],
        "services": ["POLI_PENYAKIT_DALAM", "POLI_BEDAH"],
    },
]

ALL_SERVICES = ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"]

SERVICE_NAMES = {
    "POLI_JANTUNG":       "Spesialis Jantung & Pembuluh Darah",
    "POLI_PENYAKIT_DALAM":"Spesialis Penyakit Dalam",
    "POLI_MATA":          "Spesialis Mata",
    "POLI_BEDAH":         "Spesialis Bedah Umum",
}

REFERRAL_TYPES = ["RAWAT_JALAN", "RAWAT_INAP", "GAWAT_DARURAT"]
ACTOR_ROLES    = ["DOKTER_FKTP", "PETUGAS_FKTP"]

REFERRAL_REASON_CODES = [
    "LAYANAN_HANYA_DI_TUJUAN",
    "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA",
    "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG",
    "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA",
    "GAWAT_DARURAT",
    "PERMINTAAN_PASIEN",
    "LAINNYA",
]

# Normal reason distribution (weights) — used for baseline records
NORMAL_REASON_WEIGHTS = [0.25, 0.20, 0.20, 0.10, 0.05, 0.10, 0.10]

STATUSES = ["RESERVED", "CHECKED_IN", "COMPLETED", "EXPIRED", "CANCELLED", "REJECTED_REVIEW_REQUIRED"]
STATUS_WEIGHTS = [0.20, 0.15, 0.45, 0.08, 0.07, 0.05]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _haversine_km(c1: List[float], c2: List[float]) -> float:
    """Approximate straight-line distance between two [lng, lat] points."""
    import math
    lon1, lat1 = math.radians(c1[0]), math.radians(c1[1])
    lon2, lat2 = math.radians(c2[0]), math.radians(c2[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def _road_distance_km(straight_km: float) -> float:
    """Estimate road distance as 1.3× straight-line (typical urban factor)."""
    return round(straight_km * 1.3, 2)


def _duration_minutes(road_km: float, speed_kph: float = 35.0) -> float:
    return round((road_km / speed_kph) * 60, 1)


def _dws_score_quota(quota_remaining: int, quota_total: int = 25) -> float:
    return round(min(quota_remaining / quota_total, 1.0), 4)


def _dws_score_bor(bor: float) -> float:
    """Lower BOR → higher score (inverse). Max score at 0% BOR."""
    return round(max(0.0, 1.0 - bor / 100.0), 4)


def _dws_score_distance(duration_min: float, max_min: float = 120.0) -> float:
    return round(max(0.0, 1.0 - duration_min / max_min), 4)


def _total_dws(quota_s: float, bor_s: float, dist_s: float, referral_type: str = "RAWAT_JALAN") -> float:
    if referral_type == "RAWAT_INAP":
        # Inpatient: 60% BOR, 40% ETA
        return round(0.60 * bor_s + 0.40 * dist_s, 4)
    # Outpatient: 35% Quota, 35% ETA, 30% BOR
    return round(0.35 * quota_s + 0.35 * dist_s + 0.30 * bor_s, 4)


def _build_candidate_snapshot(
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    rank: int,
    is_selected: bool,
    data_age_minutes: float,
    quota_remaining: int,
    rng: random.Random,
    referral_type: str = "RAWAT_JALAN",
) -> Dict:
    """Build a CuplikanKandidat-compatible dict for one hospital candidate."""
    straight_km = _haversine_km(fktp["coordinates"], hospital["coordinates"])
    road_km     = _road_distance_km(straight_km)
    duration    = _duration_minutes(road_km)
    bor         = hospital["bor"] + rng.uniform(-5, 5)
    bor         = max(0.0, min(100.0, bor))
    quota_tot   = 25
    sq = _dws_score_quota(quota_remaining, quota_tot)
    sb = _dws_score_bor(bor)
    sd = _dws_score_distance(duration)
    total = _total_dws(sq, sb, sd, referral_type)
    return {
        "rank": rank,
        "hospital_code": hospital["code"],
        "hospital_name": hospital["name"],
        "total_dws_score": total,
        "score_quota": sq,
        "score_bor": sb,
        "score_distance": sd,
        "bor": round(bor, 1),
        "quota_remaining": quota_remaining,
        "road_distance_km": road_km,
        "duration_minutes": duration,
        "data_age_minutes": round(data_age_minutes, 1),
        "capacity_data_source": "simulasi" if data_age_minutes < 60 else ("cache" if data_age_minutes < 720 else "sampel_siranap"),
        "is_selected": is_selected,
        "is_locked_by_safeguard": bor >= 85.0,
        "snapshot_at": datetime.now(timezone.utc).isoformat(),
    }


def _make_referral_code(now: datetime, suffix: str, is_sim: bool = True) -> str:
    prefix = "SIMULASI" if is_sim else "REF"
    return f"{prefix}-{now.strftime('%Y%m%d')}-{suffix}"


def _make_ticket_code(now: datetime, suffix: str, is_sim: bool = True) -> str:
    prefix = "TKT-SIM" if is_sim else "TKT"
    return f"{prefix}-{now.strftime('%Y%m%d')}-{suffix}"


# ---------------------------------------------------------------------------
# Anomaly builders
# ---------------------------------------------------------------------------

def _build_normal(
    idx: int,
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """Baseline record: reasonable reason, fresh data, best candidate selected."""
    referral_type = rng.choices(["RAWAT_JALAN", "RAWAT_INAP"], weights=[0.75, 0.25])[0]
    reason = rng.choices(REFERRAL_REASON_CODES, weights=NORMAL_REASON_WEIGHTS)[0]
    suffix = secrets.token_hex(3).upper()
    ref_code = _make_referral_code(now, suffix)
    tkt_code = _make_ticket_code(now, suffix)
    status   = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    # Build 3 candidate snapshots: selected + 2 alternatives
    candidates = []
    for rank_i, hosp_i in enumerate(
        [hospital] + [h for h in HOSPITALS if h["code"] != hospital["code"]][:2], start=1
    ):
        q_rem = rng.randint(2, 20)
        data_age = rng.uniform(5, 120)  # fresh
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=service_code,
            rank=rank_i, is_selected=(rank_i == 1),
            data_age_minutes=data_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    return _assemble_doc(
        idx=idx, fktp=fktp, hospital=hospital, service_code=service_code,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="NORMAL",
    )


def _build_concentration(
    idx: int,
    fktp: Dict,
    target_hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """
    CONCENTRATION anomaly (R3 target):
    FKTP-KDS-01 routes ~40% of all referrals to RS-KDS-01 regardless of BOR or quota.
    Selected hospital is always RS-KDS-01 even when score ranks it lower.
    """
    referral_type = "RAWAT_JALAN"
    reason = rng.choices(
        ["LAYANAN_HANYA_DI_TUJUAN", "PERMINTAAN_PASIEN", "LAINNYA"],
        weights=[0.4, 0.35, 0.25],
    )[0]
    suffix = secrets.token_hex(3).upper()
    ref_code = _make_referral_code(now, suffix)
    tkt_code = _make_ticket_code(now, suffix)
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    # RS-KDS-01 may actually rank #2 or #3 — but it was chosen anyway
    alternatives = [h for h in HOSPITALS if h["code"] != target_hospital["code"]][:2]
    candidates = []
    # Put a genuinely better alternative first
    better = rng.choice(alternatives)
    for rank_i, hosp_i in enumerate([better, target_hospital], start=1):
        q_rem = rng.randint(5, 18) if hosp_i["code"] != target_hospital["code"] else rng.randint(1, 4)
        data_age = rng.uniform(10, 90)
        is_sel = hosp_i["code"] == target_hospital["code"]
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=service_code,
            rank=rank_i, is_selected=is_sel,
            data_age_minutes=data_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    doc = _assemble_doc(
        idx=idx, fktp=fktp, hospital=target_hospital, service_code=service_code,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="CONCENTRATION",
    )
    return doc


def _build_lainnya_abuse(
    idx: int,
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """
    LAINNYA_ABUSE anomaly (R2 signal target):
    FKTP-KDS-02 uses LAINNYA ~65% of the time with no meaningful butir_pendukung.
    """
    referral_type = "RAWAT_JALAN"
    reason = "LAINNYA"
    suffix = secrets.token_hex(3).upper()
    ref_code = _make_referral_code(now, suffix)
    tkt_code = _make_ticket_code(now, suffix)
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    candidates = []
    for rank_i, hosp_i in enumerate(
        [hospital] + [h for h in HOSPITALS if h["code"] != hospital["code"]][:2], start=1
    ):
        q_rem = rng.randint(2, 18)
        data_age = rng.uniform(20, 200)
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=service_code,
            rank=rank_i, is_selected=(rank_i == 1),
            data_age_minutes=data_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    doc = _assemble_doc(
        idx=idx, fktp=fktp, hospital=hospital, service_code=service_code,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="LAINNYA_ABUSE",
    )
    # Empty butir_pendukung — no clarification provided, which the Risk Engine flags
    doc["butir_pendukung"] = {}
    return doc


def _build_stale_data(
    idx: int,
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """
    STALE_DATA anomaly (R5 signal target):
    data_age_minutes > 720 (12+ hours old) in all candidate snapshots.
    """
    referral_type = rng.choices(["RAWAT_JALAN", "RAWAT_INAP"], weights=[0.6, 0.4])[0]
    reason = rng.choices(
        ["KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG", "LAINNYA"],
        weights=[0.7, 0.3],
    )[0]
    suffix = secrets.token_hex(3).upper()
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    stale_age = rng.uniform(720, 1440)  # 12–24 hours stale
    candidates = []
    for rank_i, hosp_i in enumerate(
        [hospital] + [h for h in HOSPITALS if h["code"] != hospital["code"]][:2], start=1
    ):
        q_rem = rng.randint(0, 10)
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=service_code,
            rank=rank_i, is_selected=(rank_i == 1),
            data_age_minutes=stale_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    return _assemble_doc(
        idx=idx, fktp=fktp, hospital=hospital, service_code=service_code,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="STALE_DATA",
    )


def _build_service_mismatch(
    idx: int,
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """
    SERVICE_MISMATCH anomaly (R1 signal target):
    The requested service_code is NOT in the selected hospital's catalog.
    Use a service code that RS-KDS-04 doesn't have (POLI_JANTUNG / POLI_MATA).
    Referral type is never GAWAT_DARURAT (R1 is bypassed for emergencies).
    """
    referral_type = rng.choices(["RAWAT_JALAN", "RAWAT_INAP"], weights=[0.7, 0.3])[0]
    # Pick a service NOT in RS-KDS-04's catalog
    mismatched_service = rng.choice(["POLI_JANTUNG", "POLI_MATA"])
    reason = rng.choices(REFERRAL_REASON_CODES[:4], weights=[0.4, 0.3, 0.2, 0.1])[0]
    suffix = secrets.token_hex(3).upper()
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    # Target RS-KDS-04 which lacks POLI_JANTUNG / POLI_MATA
    target_hospital = next(h for h in HOSPITALS if h["code"] == "RS-KDS-04")
    candidates = []
    for rank_i, hosp_i in enumerate(
        [target_hospital] + [h for h in HOSPITALS if h["code"] != target_hospital["code"]][:2], start=1
    ):
        q_rem = rng.randint(2, 18)
        data_age = rng.uniform(10, 90)
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=mismatched_service,
            rank=rank_i, is_selected=(rank_i == 1),
            data_age_minutes=data_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    doc = _assemble_doc(
        idx=idx, fktp=fktp, hospital=target_hospital, service_code=mismatched_service,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="SERVICE_MISMATCH",
    )
    return doc


def _build_better_alt_ignored(
    idx: int,
    fktp: Dict,
    chosen_hospital: Dict,
    service_code: str,
    now: datetime,
    rng: random.Random,
) -> Dict:
    """
    BETTER_ALT_IGNORED anomaly (R2 signal target):
    A skipped candidate (rank 1 in DWS) had fresher data and higher DWS score,
    but the doctor chose rank 2 or 3 for a non-clinical reason (PERMINTAAN_PASIEN / LAINNYA).
    """
    referral_type = "RAWAT_JALAN"
    reason = rng.choices(["PERMINTAAN_PASIEN", "LAINNYA"], weights=[0.6, 0.4])[0]
    suffix = secrets.token_hex(3).upper()
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    # Best candidate (ignored): RS-KDS-02 (low BOR, good quota, fresh data)
    best_hospital = next(h for h in HOSPITALS if h["code"] == "RS-KDS-02")
    candidates = []
    # Rank 1 = best (not selected), Rank 2 = chosen (selected)
    for rank_i, (hosp_i, is_sel) in enumerate(
        [(best_hospital, False), (chosen_hospital, True)], start=1
    ):
        data_age = rng.uniform(5, 30) if not is_sel else rng.uniform(60, 200)
        q_rem    = rng.randint(10, 22) if not is_sel else rng.randint(1, 6)
        candidates.append(_build_candidate_snapshot(
            fktp=fktp, hospital=hosp_i, service_code=service_code,
            rank=rank_i, is_selected=is_sel,
            data_age_minutes=data_age, quota_remaining=q_rem,
            rng=rng, referral_type=referral_type,
        ))

    return _assemble_doc(
        idx=idx, fktp=fktp, hospital=chosen_hospital, service_code=service_code,
        referral_type=referral_type, reason=reason,
        candidates=candidates, status=status, now=now, rng=rng,
        anomaly_label="BETTER_ALT_IGNORED",
    )


# ---------------------------------------------------------------------------
# Core document assembler
# ---------------------------------------------------------------------------

def _assemble_doc(
    idx: int,
    fktp: Dict,
    hospital: Dict,
    service_code: str,
    referral_type: str,
    reason: str,
    candidates: List[Dict],
    status: str,
    now: datetime,
    rng: random.Random,
    anomaly_label: str = "NORMAL",
) -> Dict:
    suffix = secrets.token_hex(3).upper()
    ref_code = _make_referral_code(now, suffix)
    tkt_code = _make_ticket_code(now, suffix)
    plain_token = f"PETA-SIM-{secrets.token_urlsafe(24)}"
    token_hash = hashlib.sha256(plain_token.encode("utf-8")).hexdigest()

    # Spread created_at over past 90 days
    days_ago = rng.uniform(0, 90)
    created_at = now - timedelta(days=days_ago, hours=rng.uniform(0, 12))
    expires_at = created_at + timedelta(minutes=120)

    butir_pendukung: Dict[str, Any] = {}
    if reason == "LAINNYA":
        butir_pendukung["catatan_tambahan"] = rng.choice([
            "Pasien memilih sendiri faskes tujuan",
            "Kondisi klinis spesifik tidak tercakup kategori lain",
            "Sesuai rekomendasi konsultan eksternal",
        ])
    elif reason == "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA":
        alts = [h["code"] for h in HOSPITALS if h["code"] != hospital["code"]]
        butir_pendukung["alternatif_dipertimbangkan"] = rng.sample(alts, k=min(2, len(alts)))
        butir_pendukung["kuota_sisa_alternatif"] = 0
    elif reason == "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG":
        butir_pendukung["bor_alternatif_tertinggi"] = rng.uniform(80, 95)
        butir_pendukung["data_age_menit_alternatif"] = rng.uniform(400, 900)

    return {
        "referral_code": ref_code,
        "ticket_code": tkt_code,
        "idempotency_key": ref_code,
        # ZERO PII: pseudonym only
        "patient_pseudonym": f"Pasien-JKN-{idx:04d}",
        "fktp_code": fktp["code"],
        "fktp_name": fktp["name"],
        "hospital_code": hospital["code"],
        "hospital_name": hospital["name"],
        "service_code": service_code,
        "service_name": SERVICE_NAMES.get(service_code, service_code),
        # Structured reason (Task 1 schema)
        "kode_alasan": reason,
        "butir_pendukung": butir_pendukung,
        "cuplikan_kandidat": candidates,
        # clinical_notes is intentionally empty — no PII
        "clinical_notes": "",
        "referral_type": referral_type,
        "actor_role": rng.choice(ACTOR_ROLES),
        "is_safeguard_override": hospital.get("bor", 0) >= 85 and rng.random() < 0.3,
        "override_reason": "Kondisi klinis memerlukan faskes ini" if hospital.get("bor", 0) >= 85 and rng.random() < 0.3 else None,
        "status": status,
        "is_draft_only": False,
        "is_simulation": True,
        "simulation_mode": True,
        "created_at": created_at,
        "expires_at": expires_at,
        "origin_type": "SIMULATED_FROM_MAPPED_FACILITY",
        "origin_name": fktp["name"],
        "origin_coordinates": fktp["coordinates"],
        "data_source": "SINTETIS_PETA_JKN_GENERATOR",
        "watermark": WATERMARK,
        # Ground-truth label for ML / Risk Engine testing (NOT shown in production UI)
        "_anomaly_label": anomaly_label,
        "_generator_version": "1.0.0",
    }


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate(count: int = 1200, seed: int = 42) -> List[Dict]:
    rng = random.Random(seed)
    records: List[Dict] = []
    now = datetime.now(timezone.utc)

    # --- Anomaly budget (approximate proportions) ---
    # ~10% CONCENTRATION   → 120 records, from FKTP-KDS-01 → RS-KDS-01
    # ~8%  LAINNYA_ABUSE   → 96 records, from FKTP-KDS-02
    # ~8%  STALE_DATA      → 96 records, any FKTP
    # ~5%  SERVICE_MISMATCH → 60 records, any FKTP → RS-KDS-04 + wrong service
    # ~10% BETTER_ALT_IGNORED → 120 records, any FKTP → RS-KDS-01 / RS-KDS-03
    # ~59% NORMAL           → 708 records

    n_concentration    = int(count * 0.10)
    n_lainnya_abuse    = int(count * 0.08)
    n_stale_data       = int(count * 0.08)
    n_service_mismatch = int(count * 0.05)
    n_better_alt       = int(count * 0.10)
    n_normal           = count - n_concentration - n_lainnya_abuse - n_stale_data - n_service_mismatch - n_better_alt

    idx = 1

    # NORMAL
    print(f"  Generating {n_normal} NORMAL records...")
    fktp_01 = FKTPS[0]
    for _ in range(n_normal):
        fktp    = rng.choice(FKTPS)
        hosp    = rng.choice(HOSPITALS)
        svc     = rng.choice([s for s in ALL_SERVICES if s in hosp["services"]])
        records.append(_build_normal(idx, fktp, hosp, svc, now, rng))
        idx += 1

    # CONCENTRATION (FKTP-KDS-01 → RS-KDS-01 overrepresented)
    print(f"  Generating {n_concentration} CONCENTRATION records...")
    fktp_conc = FKTPS[0]  # FKTP-KDS-01
    hosp_conc = HOSPITALS[0]  # RS-KDS-01
    for _ in range(n_concentration):
        svc = rng.choice([s for s in ALL_SERVICES if s in hosp_conc["services"]])
        records.append(_build_concentration(idx, fktp_conc, hosp_conc, svc, now, rng))
        idx += 1

    # LAINNYA_ABUSE (FKTP-KDS-02 uses LAINNYA most of the time)
    print(f"  Generating {n_lainnya_abuse} LAINNYA_ABUSE records...")
    fktp_lainnya = FKTPS[1]  # FKTP-KDS-02
    for _ in range(n_lainnya_abuse):
        hosp = rng.choice(HOSPITALS)
        svc  = rng.choice([s for s in ALL_SERVICES if s in hosp["services"]])
        records.append(_build_lainnya_abuse(idx, fktp_lainnya, hosp, svc, now, rng))
        idx += 1

    # STALE_DATA
    print(f"  Generating {n_stale_data} STALE_DATA records...")
    for _ in range(n_stale_data):
        fktp = rng.choice(FKTPS)
        hosp = rng.choice(HOSPITALS)
        svc  = rng.choice([s for s in ALL_SERVICES if s in hosp["services"]])
        records.append(_build_stale_data(idx, fktp, hosp, svc, now, rng))
        idx += 1

    # SERVICE_MISMATCH (→ RS-KDS-04 with service it doesn't have)
    print(f"  Generating {n_service_mismatch} SERVICE_MISMATCH records...")
    for _ in range(n_service_mismatch):
        fktp = rng.choice(FKTPS)
        records.append(_build_service_mismatch(idx, fktp, HOSPITALS[3], "POLI_JANTUNG", now, rng))
        idx += 1

    # BETTER_ALT_IGNORED (→ RS-KDS-01 or RS-KDS-03 when RS-KDS-02 was better)
    print(f"  Generating {n_better_alt} BETTER_ALT_IGNORED records...")
    for _ in range(n_better_alt):
        fktp      = rng.choice(FKTPS)
        chosen    = rng.choice([HOSPITALS[0], HOSPITALS[2]])  # RS-KDS-01 or RS-KDS-03
        svc       = rng.choice([s for s in ALL_SERVICES if s in chosen["services"] and s in HOSPITALS[1]["services"]])
        records.append(_build_better_alt_ignored(idx, fktp, chosen, svc, now, rng))
        idx += 1

    rng.shuffle(records)
    return records


def insert_to_mongo(records: List[Dict], batch_size: int = 200) -> None:
    print(f"\nConnecting to MongoDB at {MONGODB_URI} ...")
    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    # Safety check: do NOT drop hospitals/fktps
    existing_hospitals = db.hospitals.count_documents({})
    if existing_hospitals == 0:
        print("  WARNING: No hospitals found. Run seed_data.py first to seed hospitals/fktps.")

    # Clear only generated synthetic referrals from prior runs (preserve manual test data)
    delete_result = db.referrals.delete_many({"data_source": "SINTETIS_PETA_JKN_GENERATOR"})
    print(f"  Cleared {delete_result.deleted_count} previously generated synthetic referral records.")

    # Insert in batches
    total_inserted = 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        result = db.referrals.insert_many(batch)
        total_inserted += len(result.inserted_ids)
        print(f"  Inserted batch {i // batch_size + 1}: {len(result.inserted_ids)} records (total so far: {total_inserted})")

    # Ensure indexes (idempotent)
    db.referrals.create_index([("referral_code", ASCENDING)], sparse=True)
    db.referrals.create_index([("fktp_code", ASCENDING)])
    db.referrals.create_index([("hospital_code", ASCENDING)])
    db.referrals.create_index([("kode_alasan", ASCENDING)])
    db.referrals.create_index([("created_at", ASCENDING)])
    db.referrals.create_index([("_anomaly_label", ASCENDING)])

    # Audit log entry
    db.audit_logs.insert_one({
        "action": "SYNTHETIC_DATA_GENERATED",
        "actor_role": "SYSTEM",
        "details": {
            "total_records": total_inserted,
            "generator": "generate_synthetic_data.py v1.0.0",
            "anomaly_breakdown": {
                "NORMAL": sum(1 for r in records if r["_anomaly_label"] == "NORMAL"),
                "CONCENTRATION": sum(1 for r in records if r["_anomaly_label"] == "CONCENTRATION"),
                "LAINNYA_ABUSE": sum(1 for r in records if r["_anomaly_label"] == "LAINNYA_ABUSE"),
                "STALE_DATA": sum(1 for r in records if r["_anomaly_label"] == "STALE_DATA"),
                "SERVICE_MISMATCH": sum(1 for r in records if r["_anomaly_label"] == "SERVICE_MISMATCH"),
                "BETTER_ALT_IGNORED": sum(1 for r in records if r["_anomaly_label"] == "BETTER_ALT_IGNORED"),
            },
            "database": DB_NAME,
            "data_source_tag": "SINTETIS_PETA_JKN_GENERATOR",
        },
        "data_source": "SINTETIS_PETA_JKN_GENERATOR",
        "created_at": datetime.now(timezone.utc),
    })

    print(f"\n✓ Done. {total_inserted} synthetic referral records inserted into {DB_NAME}.referrals")
    print(f"  Anomaly breakdown:")
    for label in ["NORMAL", "CONCENTRATION", "LAINNYA_ABUSE", "STALE_DATA", "SERVICE_MISMATCH", "BETTER_ALT_IGNORED"]:
        n = sum(1 for r in records if r["_anomaly_label"] == label)
        print(f"    {label:<28} {n:>5} records")

    client.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="PETA-JKN Synthetic Referral Data Generator (Task 4)"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1200,
        help="Total number of referral records to generate (default: 1200)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate records but do NOT insert into MongoDB. Prints summary only.",
    )
    args = parser.parse_args()

    print(f"PETA-JKN Synthetic Data Generator")
    print(f"  Count  : {args.count}")
    print(f"  Seed   : {args.seed}")
    print(f"  Dry run: {args.dry_run}")
    print(f"  DB     : {DB_NAME} @ {MONGODB_URI}\n")

    records = generate(count=args.count, seed=args.seed)
    print(f"\nGenerated {len(records)} records in memory.")

    if args.dry_run:
        print("\nDry run — no data written to MongoDB.")
        print("Anomaly distribution:")
        for label in ["NORMAL", "CONCENTRATION", "LAINNYA_ABUSE", "STALE_DATA", "SERVICE_MISMATCH", "BETTER_ALT_IGNORED"]:
            n = sum(1 for r in records if r["_anomaly_label"] == label)
            print(f"  {label:<28} {n:>5}")
        sys.exit(0)

    insert_to_mongo(records)
