"""
load_siranap.py
===============
PETA-JKN — Task 5: SIRANAP Sample Loader

Reads the cleaned SIRANAP room-level CSV (`hasil_clean/siranap_ruangan_clean.csv`),
aggregates per (rs_id, kelas) to produce per-class empty-bed counts, then upserts
records into the MongoDB collection `kapasitas_rs`.

CRITICAL DATA CONSTRAINT (from AI_AGENT_INSTRUCTIONS.md):
  - This CSV contains ONLY `bed_kosong` (empty beds).
  - It does NOT contain total beds.
  - BOR (Bed Occupancy Rate) CANNOT be calculated and MUST NOT be stored.
  - Any field that would imply BOR is explicitly excluded.

LOCK LOGIC:
  - If bed_kosong == 0 for a class  →  status_kelas = "Terkunci (0 bed kosong)"
  - If bed_kosong >  0 for a class  →  status_kelas = "Tersedia"

DATA SOURCE TAG:
  - All records: data_source = "sampel_siranap_20261027"
  - freshness_status = "SAMPEL_SIRANAP_20261027"

UPSERT STRATEGY:
  - Primary key per document: rs_id (one doc per hospital)
  - Each document contains a list of bed_classes (one entry per kelas)
  - If a hospital already exists in kapasitas_rs it is fully replaced (replace_one + upsert=True)
  - Collection `kapasitas_rs` is NOT dropped; existing records from other sources are untouched
    unless they share an rs_id that appears in this CSV

Usage:
    python scripts/load_siranap.py [--dry-run] [--csv PATH]
"""

import argparse
import csv
import logging
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, DefaultDict, Dict, List

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("peta_jkn.load_siranap")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = "peta_jkn_db"
COLLECTION = "kapasitas_rs"

# Path relative to the project root (d:\petajkn)
# Script lives at: <project_root>/backend/scripts/load_siranap.py
#   parents[0] = <project_root>/backend/scripts
#   parents[1] = <project_root>/backend
#   parents[2] = <project_root>          ← correct
DEFAULT_CSV_PATH = Path(__file__).resolve().parents[2] / "hasil_clean" / "siranap_ruangan_clean.csv"

DATA_SOURCE_TAG = "sampel_siranap_20261027"

# Quality flag columns — rows with any of these True are skipped (dirty data)
SKIP_FLAGS = [
    "f_bed_negatif",
    "f_bed_tak_terbaca",
]
# Note: f_data_lama (stale data), f_bed_outlier, f_dup_persis are kept but annotated


# ---------------------------------------------------------------------------
# CSV parsing & aggregation
# ---------------------------------------------------------------------------

def load_and_aggregate(csv_path: Path) -> Dict[str, Any]:
    """
    Reads the room-level CSV and aggregates into a nested dict:
        {
            rs_id: {
                "meta": { nama_rs, alamat_rs, provinsi, nama_kabkota, kabkota_kode },
                "kelas": {
                    "I":   { bed_kosong: int, room_count: int, has_stale: bool, has_outlier: bool },
                    "II":  { ... },
                    "III": { ... },
                    ...
                },
                "waktu_update_wib": latest timestamp string seen for this hospital,
                "waktu_scrape_wib": latest scrape timestamp string,
            }
        }

    BOR is NEVER computed — total_beds is not available in this dataset.
    """
    hospitals: DefaultDict[str, Dict[str, Any]] = defaultdict(lambda: {
        "meta": {},
        "kelas": defaultdict(lambda: {
            "bed_kosong": 0,
            "room_count": 0,
            "has_stale": False,
            "has_outlier": False,
            "has_duplicate": False,
        }),
        "waktu_update_wib": None,
        "waktu_scrape_wib": None,
    })

    rows_total = 0
    rows_skipped = 0
    rows_processed = 0

    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows_total += 1

            # Skip rows with hard data quality flags
            skip = False
            for flag in SKIP_FLAGS:
                if row.get(flag, "").strip().lower() == "true":
                    skip = True
                    break
            if skip:
                rows_skipped += 1
                continue

            rs_id = row["rs_id"].strip()
            kelas = row["kelas"].strip()

            try:
                bed_kosong = int(row["bed_kosong"])
            except (ValueError, TypeError):
                rows_skipped += 1
                continue

            # Clamp negative values (shouldn't exist after f_bed_negatif filter, but defensive)
            bed_kosong = max(0, bed_kosong)

            h = hospitals[rs_id]

            # Populate metadata once (first row per hospital wins for meta)
            if not h["meta"]:
                h["meta"] = {
                    "rs_id": rs_id,
                    "nama_rs": row.get("nama_rs", "").strip(),
                    "alamat_rs": row.get("alamat_rs", "").strip(),
                    "provinsi": row.get("provinsi", "").strip(),
                    "nama_kabkota": row.get("nama_kabkota", "").strip(),
                    "kabkota_kode": row.get("kabkota_kode", "").strip(),
                }

            # Track latest timestamps
            ts_update = row.get("waktu_update_wib", "").strip()
            ts_scrape = row.get("waktu_scrape_wib", "").strip()
            if ts_update and (h["waktu_update_wib"] is None or ts_update > h["waktu_update_wib"]):
                h["waktu_update_wib"] = ts_update
            if ts_scrape and (h["waktu_scrape_wib"] is None or ts_scrape > h["waktu_scrape_wib"]):
                h["waktu_scrape_wib"] = ts_scrape

            # Aggregate per class
            kd = h["kelas"][kelas]
            kd["bed_kosong"] += bed_kosong
            kd["room_count"] += 1
            if row.get("f_data_lama", "").strip().lower() == "true":
                kd["has_stale"] = True
            if row.get("f_bed_outlier", "").strip().lower() == "true":
                kd["has_outlier"] = True
            if row.get("f_dup_persis", "").strip().lower() == "true":
                kd["has_duplicate"] = True

            rows_processed += 1

    logger.info(
        f"CSV parsing complete: {rows_total} rows total, "
        f"{rows_processed} processed, {rows_skipped} skipped (dirty flags)."
    )
    return dict(hospitals)


# ---------------------------------------------------------------------------
# Document builder
# ---------------------------------------------------------------------------

def build_document(rs_id: str, data: Dict[str, Any], loaded_at: datetime) -> Dict[str, Any]:
    """
    Converts aggregated hospital data into a MongoDB document.

    CRITICAL:
      - NO total_beds field
      - NO bor field
      - NO occupied_beds field
      - These would require total bed data which is NOT available in this CSV.
      - Lock logic: bed_kosong == 0 → status_kelas = "Terkunci (0 bed kosong)"
    """
    meta = data["meta"]
    bed_classes: List[Dict[str, Any]] = []
    total_kosong = 0

    for kelas, kd in sorted(data["kelas"].items()):
        bed_kls = kd["bed_kosong"]
        total_kosong += bed_kls

        # Lock logic per instruction spec
        status_kelas = "Terkunci (0 bed kosong)" if bed_kls == 0 else "Tersedia"

        freshness = "STALE" if kd["has_stale"] else "SAMPEL"

        bed_classes.append({
            "kelas": kelas,
            "bed_kosong": bed_kls,
            "room_count": kd["room_count"],
            "status_kelas": status_kelas,
            # Data quality annotations (for transparency)
            "has_stale_data": kd["has_stale"],
            "has_outlier": kd["has_outlier"],
            "has_duplicate": kd["has_duplicate"],
            "freshness_status": freshness,
            # EXPLICIT: no total_beds, no bor, no occupied_beds
            "total_beds": None,   # NOT AVAILABLE in this data source
            "bor": None,          # CANNOT BE CALCULATED — no total beds
        })

    return {
        "rs_id": rs_id,
        "nama_rs": meta.get("nama_rs"),
        "alamat_rs": meta.get("alamat_rs"),
        "provinsi": meta.get("provinsi"),
        "nama_kabkota": meta.get("nama_kabkota"),
        "kabkota_kode": meta.get("kabkota_kode"),

        # Aggregated totals
        "total_bed_kosong": total_kosong,
        # EXPLICIT: no total_beds, no bor
        "total_beds": None,    # NOT AVAILABLE in this data source
        "bor": None,           # CANNOT BE CALCULATED — no total beds
        "bor_note": (
            "BOR tidak dapat dihitung dari data ini. "
            "CSV sampel SIRANAP hanya memuat bed kosong, bukan total tempat tidur."
        ),

        # Bed class breakdown
        "bed_classes": bed_classes,

        # Source metadata
        "data_source": DATA_SOURCE_TAG,
        "freshness_status": "SAMPEL_SIRANAP_20261027",
        "source_note": (
            "Data sampel SIRANAP 27 Oktober 2026. "
            "Hanya memuat jumlah bed kosong per kelas ruangan. "
            "BUKAN data live SIRANAP Kemenkes. "
            "Konfirmasi ketersediaan langsung ke rumah sakit."
        ),
        "waktu_update_rs": data.get("waktu_update_wib"),
        "waktu_scrape": data.get("waktu_scrape_wib"),
        "loaded_at": loaded_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# MongoDB upsert
# ---------------------------------------------------------------------------

def upsert_to_mongo(
    documents: List[Dict[str, Any]],
    dry_run: bool = False,
) -> None:
    try:
        from pymongo import MongoClient, ASCENDING
    except ImportError:
        logger.error("pymongo not installed. Run: pip install pymongo")
        sys.exit(1)

    logger.info(f"Connecting to MongoDB at {MONGODB_URI}...")
    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    if dry_run:
        logger.info(f"[DRY RUN] Would upsert {len(documents)} documents into {COLLECTION}.")
        _print_summary(documents)
        client.close()
        return

    upserted = 0
    modified = 0

    for doc in documents:
        rs_id = doc["rs_id"]
        result = db[COLLECTION].replace_one(
            {"rs_id": rs_id, "data_source": DATA_SOURCE_TAG},
            doc,
            upsert=True,
        )
        if result.upserted_id:
            upserted += 1
        elif result.modified_count:
            modified += 1

    # Ensure indexes
    db[COLLECTION].create_index([("rs_id", ASCENDING)])
    db[COLLECTION].create_index([("provinsi", ASCENDING)])
    db[COLLECTION].create_index([("nama_kabkota", ASCENDING)])
    db[COLLECTION].create_index([("data_source", ASCENDING)])

    # Audit log
    now = datetime.now(timezone.utc)
    db.audit_logs.insert_one({
        "action": "SIRANAP_SAMPLE_LOADED",
        "actor_role": "SYSTEM",
        "details": {
            "total_hospitals": len(documents),
            "upserted": upserted,
            "modified": modified,
            "data_source": DATA_SOURCE_TAG,
            "bor_calculated": False,
            "total_beds_available": False,
        },
        "data_source": DATA_SOURCE_TAG,
        "created_at": now,
    })

    logger.info(
        f"Upsert complete: {upserted} new, {modified} updated "
        f"in collection '{COLLECTION}' (DB: {DB_NAME})."
    )
    _print_summary(documents)
    client.close()


# ---------------------------------------------------------------------------
# Summary printer
# ---------------------------------------------------------------------------

def _print_summary(documents: List[Dict[str, Any]]) -> None:
    print(f"\n{'─'*64}")
    print(f"  SIRANAP Sample Loader — {DATA_SOURCE_TAG}")
    print(f"  {len(documents)} hospitals | BOR: NOT CALCULATED (no total beds)")
    print(f"{'─'*64}")

    total_kosong_all = sum(d.get("total_bed_kosong", 0) for d in documents)
    locked_classes = sum(
        1 for d in documents
        for bc in d.get("bed_classes", [])
        if bc["status_kelas"] == "Terkunci (0 bed kosong)"
    )
    total_classes = sum(len(d.get("bed_classes", [])) for d in documents)
    stale_hospitals = sum(
        1 for d in documents
        if any(bc.get("has_stale_data") for bc in d.get("bed_classes", []))
    )

    print(f"  Total bed kosong (semua RS + kelas) : {total_kosong_all}")
    print(f"  Kelas ruangan terkunci (0 bed)       : {locked_classes} / {total_classes}")
    print(f"  RS dengan data agak usang (f_data_lama): {stale_hospitals}")
    print(f"\n  Contoh 5 RS pertama:")
    for doc in documents[:5]:
        klases = ", ".join(
            f"{bc['kelas']}={bc['bed_kosong']}({'🔒' if bc['status_kelas'].startswith('Terkunci') else '✓'})"
            for bc in doc["bed_classes"]
        )
        print(f"    [{doc['rs_id']}] {doc['nama_rs'][:40]:<40}  {klases}")
    print(f"{'─'*64}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run(csv_path: Path, dry_run: bool = False) -> List[Dict[str, Any]]:
    if not csv_path.exists():
        logger.error(
            f"CSV file not found: {csv_path}\n"
            "Expected location: hasil_clean/siranap_ruangan_clean.csv\n"
            "Use --csv PATH to specify an alternative path."
        )
        sys.exit(1)

    logger.info(f"Reading CSV: {csv_path}")
    hospitals = load_and_aggregate(csv_path)
    logger.info(f"Aggregated {len(hospitals)} unique hospitals.")

    loaded_at = datetime.now(timezone.utc)
    documents = [
        build_document(rs_id, data, loaded_at)
        for rs_id, data in hospitals.items()
    ]

    upsert_to_mongo(documents, dry_run=dry_run)
    return documents


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="PETA-JKN SIRANAP Sample Loader (Task 5)"
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help=f"Path to siranap_ruangan_clean.csv (default: {DEFAULT_CSV_PATH})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and aggregate CSV but do NOT write to MongoDB.",
    )
    args = parser.parse_args()

    print(f"PETA-JKN SIRANAP Sample Loader")
    print(f"  CSV     : {args.csv}")
    print(f"  DB      : {DB_NAME} @ {MONGODB_URI}")
    print(f"  Dry run : {args.dry_run}")
    print(f"  Tag     : {DATA_SOURCE_TAG}")
    print(f"  BOR     : NOT CALCULATED (no total beds in this dataset)\n")

    run(csv_path=args.csv, dry_run=args.dry_run)
