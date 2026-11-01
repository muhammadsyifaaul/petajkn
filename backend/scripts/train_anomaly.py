"""
train_anomaly.py
================
PETA-JKN — Task 9: Anomaly Pattern Detection (IsolationForest)

Reads all synthetic referral logs from MongoDB, engineers per-(FKTP, FKRTL) pair
features, trains a scikit-learn IsolationForest, and writes A1 signals back to
the `risk_signals_a1` collection.

OUTPUT SIGNAL:
  code       : "A1"
  title      : "Pola tidak lazim (model statistik)"
  severity   : "perlu_ditinjau"
  ui_label   : "Model statistik, bukan keputusan"   ← mandatory static UI label
  top_features: list[str]  in Indonesian (≤ 3 items)

GUARDRAILS:
  - No fraud / kecurangan language anywhere in generated text
  - No PII — only FKTP/FKRTL codes and aggregate statistics
  - Signals are advisory only; they never block a referral
  - _anomaly_label field in synthetic data used for validation ONLY,
    never as a training target (unsupervised learning)

Usage:
    python scripts/train_anomaly.py [--contamination 0.12] [--dry-run]
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import numpy as np

# scikit-learn — imported here so the error is clear if missing
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
except ImportError:
    print("ERROR: scikit-learn is not installed. Run: pip install scikit-learn>=1.4.0")
    sys.exit(1)

from pymongo import MongoClient, ASCENDING

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("peta_jkn.train_anomaly")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = "peta_jkn_db"
COLLECTION_SIGNALS = "risk_signals_a1"

# IsolationForest hyperparameters
DEFAULT_CONTAMINATION = 0.12   # ~12 % of pairs expected to be anomalous (matches injected budget)
RANDOM_STATE = 42
N_ESTIMATORS = 200

# Feature names (in order matching the feature matrix columns)
FEATURE_NAMES = [
    "volume",              # total referrals this (FKTP, FKRTL) pair
    "share",               # pair's share of FKTP total referrals (0–1)
    "share_vs_peer_ratio", # share / peer_avg_share (1.0 = same as peers)
    "lainnya_ratio",       # fraction of referrals using LAINNYA reason (0–1)
    "stale_ratio",         # fraction with all-stale data snapshots (0–1)
    "service_mismatch_ratio", # fraction with service not in hospital catalog
    "avg_dws_gap",         # mean DWS gap (ignored best - selected) where > 0
]

# Human-readable feature labels in Indonesian for top-feature extraction
FEATURE_LABELS_ID = {
    "volume": "Volume rujukan ke faskes ini",
    "share": "Pangsa rujukan FKTP ke faskes ini",
    "share_vs_peer_ratio": "Rasio pangsa vs rerata sejawat",
    "lainnya_ratio": "Proporsi alasan 'Lainnya' digunakan",
    "stale_ratio": "Proporsi keputusan berbasis data usang",
    "service_mismatch_ratio": "Proporsi ketidaksesuaian layanan",
    "avg_dws_gap": "Selisih skor DWS rata-rata (alternatif vs dipilih)",
}

# Service catalog (mirrors risk_engine.py — kept in sync manually)
KNOWN_HOSPITAL_SERVICES: Dict[str, List[str]] = {
    "RS-KDS-01": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-02": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-03": ["POLI_JANTUNG", "POLI_PENYAKIT_DALAM", "POLI_MATA", "POLI_BEDAH"],
    "RS-KDS-04": ["POLI_PENYAKIT_DALAM", "POLI_BEDAH"],
}


# ---------------------------------------------------------------------------
# 1. Feature Engineering
# ---------------------------------------------------------------------------

def engineer_features(
    referrals: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], np.ndarray, List[str]]:
    """
    Aggregates referrals into per-(FKTP, FKRTL) pairs and computes features.

    Returns:
        pairs      : list of dicts with fktp_code, hospital_code, metadata
        X          : float32 feature matrix shape (n_pairs, n_features)
        pair_keys  : list of "FKTP::FKRTL" strings for identification
    """
    # Aggregate raw counts per pair
    pair_data: Dict[str, Dict[str, Any]] = {}
    fktp_totals: Dict[str, int] = {}

    for ref in referrals:
        fktp = ref.get("fktp_code", "UNKNOWN")
        hosp = ref.get("hospital_code", "UNKNOWN")
        key = f"{fktp}::{hosp}"

        fktp_totals[fktp] = fktp_totals.get(fktp, 0) + 1

        if key not in pair_data:
            pair_data[key] = {
                "fktp_code": fktp,
                "fktp_name": ref.get("fktp_name", fktp),
                "hospital_code": hosp,
                "hospital_name": ref.get("hospital_name", hosp),
                "count": 0,
                "lainnya_count": 0,
                "stale_count": 0,
                "mismatch_count": 0,
                "dws_gaps": [],
            }

        pd = pair_data[key]
        pd["count"] += 1

        # LAINNYA reason
        if ref.get("kode_alasan") == "LAINNYA":
            pd["lainnya_count"] += 1

        # Stale data: all candidates > 720 min
        candidates = ref.get("cuplikan_kandidat") or []
        if candidates:
            ages = [c.get("data_age_minutes") for c in candidates if c.get("data_age_minutes") is not None]
            if ages and min(ages) > 720:
                pd["stale_count"] += 1

        # Service mismatch
        service = ref.get("service_code", "")
        hosp_services = KNOWN_HOSPITAL_SERVICES.get(hosp)
        if hosp_services is not None and service and service not in hosp_services:
            pd["mismatch_count"] += 1

        # DWS gap: best non-selected score - selected score (if > 0)
        if len(candidates) >= 2:
            selected = next((c for c in candidates if c.get("is_selected")), None)
            if selected:
                sel_score = selected.get("total_dws_score") or 0.0
                others = [c.get("total_dws_score") or 0.0 for c in candidates if not c.get("is_selected")]
                if others:
                    best_other = max(others)
                    gap = best_other - sel_score
                    if gap > 0:
                        pd["dws_gaps"].append(gap)

    # Compute peer average share per hospital (across all FKTPs)
    hosp_total: Dict[str, int] = {}
    grand_total = sum(fktp_totals.values())
    for key, pd in pair_data.items():
        h = pd["hospital_code"]
        hosp_total[h] = hosp_total.get(h, 0) + pd["count"]

    peer_avg_share: Dict[str, float] = {}
    for h, cnt in hosp_total.items():
        peer_avg_share[h] = cnt / grand_total if grand_total else 0.0

    # Build feature matrix
    pairs: List[Dict[str, Any]] = []
    rows: List[List[float]] = []
    pair_keys: List[str] = []

    for key, pd in pair_data.items():
        fktp = pd["fktp_code"]
        hosp = pd["hospital_code"]
        cnt = pd["count"]
        fktp_total = fktp_totals.get(fktp, 1)
        share = cnt / fktp_total
        avg = peer_avg_share.get(hosp, 0.0)
        share_vs_peer = share / avg if avg > 0 else 1.0
        lainnya_ratio = pd["lainnya_count"] / cnt
        stale_ratio = pd["stale_count"] / cnt
        mismatch_ratio = pd["mismatch_count"] / cnt
        avg_dws_gap = float(np.mean(pd["dws_gaps"])) if pd["dws_gaps"] else 0.0

        feature_row = [
            float(cnt),
            float(share),
            float(share_vs_peer),
            float(lainnya_ratio),
            float(stale_ratio),
            float(mismatch_ratio),
            float(avg_dws_gap),
        ]

        pairs.append({
            **pd,
            "share": share,
            "share_vs_peer_ratio": share_vs_peer,
            "peer_avg_share": avg,
            "lainnya_ratio": lainnya_ratio,
            "stale_ratio": stale_ratio,
            "mismatch_ratio": mismatch_ratio,
            "avg_dws_gap": avg_dws_gap,
            "fktp_total": fktp_total,
        })
        rows.append(feature_row)
        pair_keys.append(key)

    X = np.array(rows, dtype=np.float32) if rows else np.empty((0, len(FEATURE_NAMES)), dtype=np.float32)
    return pairs, X, pair_keys


# ---------------------------------------------------------------------------
# 2. Explain top features in Indonesian
# ---------------------------------------------------------------------------

def _format_feature_explanation(
    feat_name: str,
    feat_value: float,
    feat_mean: float,
    feat_std: float,
) -> str:
    """
    Produces a single-sentence Indonesian explanation for one anomalous feature.
    All language is neutral and statistical — no fraud/blame accusations.
    """
    ratio = feat_value / feat_mean if feat_mean > 0 else 0.0
    std_factor = abs(feat_value - feat_mean) / feat_std if feat_std > 0 else 0.0

    if feat_name == "volume":
        return (
            f"Volume rujukan ke pasangan faskes ini ({feat_value:.0f}) "
            f"sekitar {ratio:.1f}× median pasangan lainnya."
        )
    elif feat_name == "share":
        return (
            f"Pangsa rujukan FKTP ke faskes ini mencapai {feat_value*100:.1f}% "
            f"dari total, jauh di atas rerata {feat_mean*100:.1f}%."
        )
    elif feat_name == "share_vs_peer_ratio":
        return (
            f"Pangsa rujukan {feat_value:.1f}× lebih tinggi dari rerata pasangan sejawat "
            f"(rerata rasio: {feat_mean:.2f})."
        )
    elif feat_name == "lainnya_ratio":
        return (
            f"Proporsi penggunaan kode alasan 'Lainnya' mencapai {feat_value*100:.1f}% "
            f"(rerata pasangan lain: {feat_mean*100:.1f}%)."
        )
    elif feat_name == "stale_ratio":
        return (
            f"Keputusan rujukan berbasis data usang (>720 menit) mencapai {feat_value*100:.1f}% "
            f"dari total pasangan ini."
        )
    elif feat_name == "service_mismatch_ratio":
        return (
            f"Proporsi rujukan ke layanan yang tidak ada di katalog faskes tujuan: "
            f"{feat_value*100:.1f}%."
        )
    elif feat_name == "avg_dws_gap":
        return (
            f"Rata-rata selisih skor DWS antara alternatif terbaik dan faskes dipilih: "
            f"{feat_value:.3f} (lebih tinggi dari rerata {feat_mean:.3f})."
        )
    else:
        return (
            f"Fitur '{FEATURE_LABELS_ID.get(feat_name, feat_name)}' menyimpang "
            f"{std_factor:.1f} deviasi standar dari rerata ({feat_value:.3f} vs {feat_mean:.3f})."
        )


def extract_top_features(
    feat_vector: np.ndarray,
    feat_mean: np.ndarray,
    feat_std: np.ndarray,
    top_n: int = 3,
) -> List[str]:
    """
    Returns top_n Indonesian sentences describing the most anomalous features,
    ranked by z-score magnitude.
    """
    z_scores = np.abs((feat_vector - feat_mean) / np.where(feat_std > 0, feat_std, 1.0))
    top_indices = np.argsort(z_scores)[::-1][:top_n]

    explanations = []
    for idx in top_indices:
        if z_scores[idx] < 0.5:
            break  # Not meaningfully anomalous
        explanations.append(
            _format_feature_explanation(
                feat_name=FEATURE_NAMES[idx],
                feat_value=float(feat_vector[idx]),
                feat_mean=float(feat_mean[idx]),
                feat_std=float(feat_std[idx]),
            )
        )
    return explanations if explanations else ["Pola statistik menyimpang dari distribusi normal pasangan sejawat."]


# ---------------------------------------------------------------------------
# 3. Train IsolationForest + generate A1 signals
# ---------------------------------------------------------------------------

def run(contamination: float = DEFAULT_CONTAMINATION, dry_run: bool = False) -> List[Dict[str, Any]]:
    """
    Main pipeline: load → feature-engineer → train → detect → explain → (persist).
    Returns list of A1 signal dicts.
    """
    logger.info(f"Connecting to MongoDB at {MONGODB_URI}...")
    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    # Load referrals
    logger.info("Loading referral documents...")
    referrals = list(db.referrals.find(
        {},
        {
            "fktp_code": 1, "fktp_name": 1,
            "hospital_code": 1, "hospital_name": 1,
            "service_code": 1, "kode_alasan": 1,
            "cuplikan_kandidat": 1, "referral_type": 1,
        }
    ))
    logger.info(f"  {len(referrals)} referrals loaded.")

    if len(referrals) < 10:
        logger.error("Insufficient data. Run generate_synthetic_data.py first.")
        client.close()
        return []

    # Feature engineering
    logger.info("Engineering features per (FKTP, FKRTL) pair...")
    pairs, X, pair_keys = engineer_features(referrals)
    logger.info(f"  {len(pairs)} pairs engineered, feature matrix shape: {X.shape}")

    if X.shape[0] < 5:
        logger.error("Too few pairs for IsolationForest (need >= 5).")
        client.close()
        return []

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    feat_mean = scaler.mean_
    feat_std = np.sqrt(scaler.var_)

    # Train IsolationForest
    logger.info(f"Training IsolationForest (n_estimators={N_ESTIMATORS}, contamination={contamination})...")
    clf = IsolationForest(
        n_estimators=N_ESTIMATORS,
        contamination=contamination,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    preds = clf.fit_predict(X_scaled)       # -1 = anomaly, 1 = normal
    scores = clf.score_samples(X_scaled)    # more negative = more anomalous

    n_anomalies = int(np.sum(preds == -1))
    logger.info(f"  Detected {n_anomalies} anomalous pairs out of {len(pairs)} total.")

    # Build A1 signals for anomalous pairs
    now = datetime.now(timezone.utc)
    a1_signals: List[Dict[str, Any]] = []

    for i, pred in enumerate(preds):
        if pred != -1:
            continue

        pair = pairs[i]
        feat_vec = X[i]

        top_features = extract_top_features(feat_vec, feat_mean, feat_std, top_n=3)

        signal = {
            "signal_code": "A1",
            "severity": "perlu_ditinjau",
            "title": "Pola tidak lazim (model statistik)",
            "ui_label": "Model statistik, bukan keputusan",
            "description": (
                f"Model IsolationForest mendeteksi pola statistik tidak lazim pada pasangan "
                f"rujukan FKTP '{pair['fktp_code']}' → FKRTL '{pair['hospital_code']}'. "
                "Ini adalah sinyal statistik, bukan keputusan atau kesimpulan tentang niat. "
                "Temuan ini memerlukan verifikasi kontekstual oleh peninjau manusia."
            ),
            "fktp_code": pair["fktp_code"],
            "fktp_name": pair.get("fktp_name", pair["fktp_code"]),
            "hospital_code": pair["hospital_code"],
            "hospital_name": pair.get("hospital_name", pair["hospital_code"]),
            "top_features": top_features,
            "evidence": {
                "anomaly_score": round(float(scores[i]), 6),
                "volume": int(pair["count"]),
                "share_pct": round(pair["share"] * 100, 2),
                "share_vs_peer_ratio": round(pair["share_vs_peer_ratio"], 3),
                "lainnya_ratio_pct": round(pair["lainnya_ratio"] * 100, 2),
                "stale_ratio_pct": round(pair["stale_ratio"] * 100, 2),
                "mismatch_ratio_pct": round(pair["mismatch_ratio"] * 100, 2),
                "avg_dws_gap": round(pair["avg_dws_gap"], 4),
                "fktp_total_referrals": pair["fktp_total"],
                "contamination_param": contamination,
                "model": "IsolationForest",
                "feature_names": FEATURE_NAMES,
            },
            "generated_at": now.isoformat(),
            "model_version": "ISOLATION-FOREST-2026-V1",
            "data_source": "SINTETIS_PETA_JKN_GENERATOR",
        }
        a1_signals.append(signal)

    if dry_run:
        logger.info(f"Dry run — {len(a1_signals)} A1 signals generated (not written to DB).")
        _print_summary(a1_signals)
        client.close()
        return a1_signals

    # Persist to DB — clear previous A1 signals, insert new batch
    del_result = db[COLLECTION_SIGNALS].delete_many({"signal_code": "A1"})
    logger.info(f"  Cleared {del_result.deleted_count} previous A1 signals.")

    if a1_signals:
        db[COLLECTION_SIGNALS].insert_many(a1_signals)
        db[COLLECTION_SIGNALS].create_index([("fktp_code", ASCENDING)])
        db[COLLECTION_SIGNALS].create_index([("hospital_code", ASCENDING)])
        db[COLLECTION_SIGNALS].create_index([("signal_code", ASCENDING)])
        logger.info(f"  Inserted {len(a1_signals)} A1 signals into '{COLLECTION_SIGNALS}'.")

    # Audit log
    db.audit_logs.insert_one({
        "action": "ANOMALY_DETECTION_RUN",
        "actor_role": "SYSTEM",
        "details": {
            "total_pairs_analyzed": len(pairs),
            "a1_signals_generated": len(a1_signals),
            "contamination": contamination,
            "model": "IsolationForest",
            "n_estimators": N_ESTIMATORS,
        },
        "data_source": "SINTETIS_PETA_JKN_GENERATOR",
        "created_at": now,
    })

    _print_summary(a1_signals)
    client.close()
    return a1_signals


def _print_summary(signals: List[Dict[str, Any]]) -> None:
    print(f"\n{'─'*60}")
    print(f"  A1 Anomaly Signals Summary ({len(signals)} signals)")
    print(f"{'─'*60}")
    for sig in signals:
        ev = sig.get("evidence", {})
        print(f"\n  FKTP: {sig['fktp_code']}  →  FKRTL: {sig['hospital_code']}")
        print(f"  Score: {ev.get('anomaly_score', '?'):.4f}  |  "
              f"Volume: {ev.get('volume')}  |  "
              f"Share: {ev.get('share_pct')}%  |  "
              f"Vs Peer: {ev.get('share_vs_peer_ratio')}×")
        print(f"  Top features:")
        for feat in sig.get("top_features", []):
            print(f"    • {feat}")
    print(f"{'─'*60}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="PETA-JKN IsolationForest Anomaly Detector (Task 9)"
    )
    parser.add_argument(
        "--contamination",
        type=float,
        default=DEFAULT_CONTAMINATION,
        help=f"Expected fraction of anomalous pairs (default: {DEFAULT_CONTAMINATION})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute signals but do NOT write to MongoDB.",
    )
    args = parser.parse_args()

    print(f"PETA-JKN Anomaly Detector (IsolationForest)")
    print(f"  DB          : {DB_NAME} @ {MONGODB_URI}")
    print(f"  Contamination: {args.contamination}")
    print(f"  Dry run     : {args.dry_run}")
    print()

    run(contamination=args.contamination, dry_run=args.dry_run)
