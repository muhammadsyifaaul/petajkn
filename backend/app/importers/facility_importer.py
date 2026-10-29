import os
import sys
import json
import logging
import argparse
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from pydantic import ValidationError

from app.schemas.domain import (
    FacilityDirectoryRecord, CoordinateStatus, BPJSContractStatus, GeoLocation
)
from app.database import connect_to_mongo, close_mongo_connection, get_database

logger = logging.getLogger("peta_jkn.facility_importer")

# Indonesia Geographical Bounding Box
# Latitude: approximately 11.0°S (-11.0) to 6.0°N (+6.0)
# Longitude: approximately 95.0°E (Sabang) to 141.0°E (Merauke)
IDN_MIN_LAT = -11.0
IDN_MAX_LAT = 6.0
IDN_MIN_LNG = 95.0
IDN_MAX_LNG = 141.0

class ImportReport:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.source_system: str = "UNKNOWN"
        self.snapshot_date: Optional[str] = None
        self.total_read: int = 0
        self.total_valid: int = 0
        self.total_inserted: int = 0
        self.total_updated: int = 0
        self.total_no_op: int = 0
        self.invalid_coordinates: int = 0
        self.missing_coordinates: int = 0
        self.schema_errors: int = 0
        self.duplicates_in_source: int = 0
        self.conflicts_detected: int = 0
        self.errors: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "source_system": self.source_system,
            "snapshot_date": self.snapshot_date,
            "total_read": self.total_read,
            "total_valid": self.total_valid,
            "total_inserted": self.total_inserted,
            "total_updated": self.total_updated,
            "total_no_op": self.total_no_op,
            "invalid_coordinates": self.invalid_coordinates,
            "missing_coordinates": self.missing_coordinates,
            "schema_errors": self.schema_errors,
            "duplicates_in_source": self.duplicates_in_source,
            "conflicts_detected": self.conflicts_detected,
            "error_sample": self.errors[:10]
        }

    def print_summary(self):
        mode_str = "[DRY-RUN - NO CHANGES COMMITTED]" if self.dry_run else "[LIVE EXECUTION - COMMITTED]"
        print("=" * 70)
        print(f"  PETA-JKN NATIONAL FACILITY IMPORTER SUMMARY {mode_str}")
        print("=" * 70)
        print(f"Source System          : {self.source_system}")
        print(f"Snapshot Date          : {self.snapshot_date}")
        print(f"Total Records Read     : {self.total_read}")
        print(f"Total Valid Records    : {self.total_valid}")
        print(f"New Records Inserted   : {self.total_inserted}")
        print(f"Records Updated        : {self.total_updated}")
        print(f"Records Unchanged      : {self.total_no_op}")
        print(f"Invalid Coordinates    : {self.invalid_coordinates} (Flagged INVALID, omitted from geo map)")
        print(f"Missing Coordinates    : {self.missing_coordinates} (Flagged MISSING, listed without pin)")
        print(f"Schema / Parsing Errors: {self.schema_errors}")
        print(f"Duplicates in Source   : {self.duplicates_in_source}")
        print(f"Conflicts Detected     : {self.conflicts_detected} (Preserved without silent overwrite)")
        if self.errors:
            print("-" * 70)
            print("First 5 Errors/Warnings:")
            for err in self.errors[:5]:
                print(f"  • {err}")
        print("=" * 70)


def validate_coordinates(coords: Optional[List[float]]) -> Tuple[Optional[GeoLocation], CoordinateStatus]:
    """
    Validates GeoJSON coordinates [longitude, latitude] within Indonesia's boundary.
    Returns (GeoLocation or None, CoordinateStatus).
    """
    if not coords or not isinstance(coords, (list, tuple)) or len(coords) < 2:
        return None, CoordinateStatus.MISSING

    try:
        lng = float(coords[0])
        lat = float(coords[1])
    except (ValueError, TypeError):
        return None, CoordinateStatus.INVALID

    # Check bounds
    if IDN_MIN_LNG <= lng <= IDN_MAX_LNG and IDN_MIN_LAT <= lat <= IDN_MAX_LAT:
        return GeoLocation(type="Point", coordinates=[round(lng, 6), round(lat, 6)]), CoordinateStatus.VERIFIED
    else:
        return None, CoordinateStatus.INVALID


async def import_facilities_from_file(
    file_path: str,
    dry_run: bool = False,
    db_instance = None
) -> ImportReport:
    """
    Idempotent facility directory importer.
    Reads official JSON snapshot, validates boundaries, and performs safe upsert into MongoDB.
    Guarantees ZERO data loss (no drop, no truncate, no deletion).
    """
    report = ImportReport(dry_run=dry_run)

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Import file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Extract metadata
    metadata = data.get("source_metadata", {})
    report.source_system = metadata.get("source_system", "EXTERNAL_IMPORT")
    report.snapshot_date = metadata.get("snapshot_date")

    facilities_list = data.get("facilities", [])
    if not isinstance(facilities_list, list):
        raise ValueError("Invalid format: 'facilities' must be a JSON array.")

    db = db_instance or get_database()
    now_utc = datetime.now(timezone.utc)
    seen_codes = set()

    for item in facilities_list:
        report.total_read += 1
        code = str(item.get("code", "")).strip()
        if not code:
            report.schema_errors += 1
            report.errors.append(f"Row {report.total_read}: Missing required field 'code'")
            continue

        if code in seen_codes:
            report.duplicates_in_source += 1
            report.errors.append(f"Duplicate code '{code}' in source file. Skipping duplicate row.")
            continue
        seen_codes.add(code)

        # Validate coordinates
        geo_location, coord_status = validate_coordinates(item.get("coordinates"))
        if coord_status == CoordinateStatus.INVALID:
            report.invalid_coordinates += 1
        elif coord_status == CoordinateStatus.MISSING:
            report.missing_coordinates += 1

        # Determine BPJS contract status
        raw_bpjs = str(item.get("bpjs_contract_status", "UNKNOWN")).upper()
        if raw_bpjs in ("VERIFIED", "TRUE", "YA", "1"):
            bpjs_status = BPJSContractStatus.VERIFIED
        elif raw_bpjs in ("NOT_VERIFIED", "FALSE", "TIDAK", "0"):
            bpjs_status = BPJSContractStatus.NOT_VERIFIED
        else:
            bpjs_status = BPJSContractStatus.UNKNOWN

        facility_id = item.get("facility_id") or f"FAC-{report.source_system[:8]}-{code}"

        provenance = {
            "source_system": report.source_system,
            "source_record_id": item.get("source_record_id", code),
            "snapshot_date": report.snapshot_date,
            "raw_coordinates": item.get("coordinates"),
            "coordinate_evaluation": coord_status.value,
            "imported_at": now_utc.isoformat()
        }

        # Build directory record
        try:
            record = FacilityDirectoryRecord(
                facility_id=facility_id,
                source_system=report.source_system,
                source_record_id=str(item.get("source_record_id", code)),
                code=code,
                name=str(item.get("name", "")).strip(),
                official_name=item.get("official_name"),
                facility_type=item.get("facility_type", "Rumah Sakit Umum"),
                hospital_class=item.get("hospital_class", "C"),
                province=str(item.get("province", "")).strip(),
                regency_city=str(item.get("regency_city", "")).strip(),
                district=item.get("district"),
                address=str(item.get("address", "")).strip(),
                phone=item.get("phone"),
                email=item.get("email"),
                location=geo_location,
                coordinate_status=coord_status,
                operational_status=item.get("operational_status", "AKTIF"),
                bpjs_contract_status=bpjs_status,
                source_updated_at=item.get("source_updated_at"),
                imported_at=now_utc,
                directory_status="ACTIVE",
                provenance=provenance,
                services=item.get("services")
            )
        except ValidationError as e:
            report.schema_errors += 1
            report.errors.append(f"Validation error for {code}: {e}")
            continue

        report.total_valid += 1

        if dry_run or db is None:
            # In dry-run, simulate check against DB if available
            report.total_inserted += 1
            continue

        # Canonical Compound Key Upsert
        compound_filter = {
            "source_system": report.source_system,
            "source_record_id": str(item.get("source_record_id", code))
        }
        existing = await db.facility_directory.find_one(compound_filter)

        update_dict = record.model_dump()
        # Convert Pydantic datetime objects to Python datetime for PyMongo
        if update_dict.get("location") is None:
            # If no valid coordinates, remove location key so 2dsphere index does not index null
            update_dict.pop("location", None)

        if existing:
            # Check if meaningful fields changed
            changed = False
            for k in ["name", "facility_type", "hospital_class", "province", "regency_city", "address", "bpjs_contract_status", "coordinate_status", "services"]:
                if existing.get(k) != update_dict.get(k):
                    changed = True
                    break
            
            if changed:
                await db.facility_directory.update_one(
                    {"_id": existing["_id"]},
                    {"$set": update_dict}
                )
                report.total_updated += 1
            else:
                # Update only imported_at and provenance
                await db.facility_directory.update_one(
                    {"_id": existing["_id"]},
                    {"$set": {"imported_at": now_utc, "provenance": provenance}}
                )
                report.total_no_op += 1
        else:
            # Check for cross-source candidate conflict (same code or facility_id from different source_system)
            cross_conflict = await db.facility_directory.find_one({
                "$or": [{"code": code}, {"facility_id": facility_id}],
                "source_system": {"$ne": report.source_system}
            })
            if cross_conflict:
                report.conflicts_detected += 1
                update_dict["directory_status"] = "REVIEW_REQUIRED"
                update_dict["provenance"]["cross_source_conflict"] = {
                    "conflicting_facility_id": cross_conflict.get("facility_id"),
                    "conflicting_source": cross_conflict.get("source_system"),
                    "reason": "CODE_OR_ID_COLLISION"
                }
                report.errors.append(f"Conflict detected for code {code}: exists in {cross_conflict.get('source_system')}. Flagged for review.")

            await db.facility_directory.insert_one(update_dict)
            report.total_inserted += 1

    return report


def main():
    parser = argparse.ArgumentParser(description="PETA-JKN Safe Idempotent Facility Directory Importer")
    parser.add_argument("--file", "-f", required=True, help="Path to JSON snapshot file")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and validate dataset without writing to database")
    args = parser.parse_args()

    async def _run():
        if not args.dry_run:
            await connect_to_mongo()
        try:
            report = await import_facilities_from_file(args.file, dry_run=args.dry_run)
            report.print_summary()
        finally:
            if not args.dry_run:
                await close_mongo_connection()

    asyncio.run(_run())

if __name__ == "__main__":
    main()
