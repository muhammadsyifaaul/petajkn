import os
import pytest
from app.importers.facility_importer import validate_coordinates, import_facilities_from_file
from app.schemas.domain import CoordinateStatus
from app.database import connect_to_mongo, close_mongo_connection, get_database

def test_validate_coordinates():
    # Valid Indonesian coordinates (Jakarta)
    loc, status = validate_coordinates([106.8458, -6.1972])
    assert status == CoordinateStatus.VERIFIED
    assert loc is not None
    assert loc.coordinates == [106.8458, -6.1972]

    # Out of bounds (Europe / Italy)
    loc, status = validate_coordinates([12.4964, 41.9028])
    assert status == CoordinateStatus.INVALID
    assert loc is None

    # Missing coordinates
    loc, status = validate_coordinates(None)
    assert status == CoordinateStatus.MISSING
    assert loc is None

@pytest.mark.anyio
async def test_importer_dry_run_and_idempotence():
    await connect_to_mongo()
    try:
        sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "national_facilities_sample.json")
        
        # 1. Test Dry Run
        dry_report = await import_facilities_from_file(sample_path, dry_run=True)
        assert dry_report.dry_run is True
        assert dry_report.total_read >= 20
        assert dry_report.total_valid >= 20
        assert dry_report.invalid_coordinates >= 1
        assert dry_report.missing_coordinates >= 1

        # 2. Test Live Idempotent Run
        report1 = await import_facilities_from_file(sample_path, dry_run=False)
        assert report1.dry_run is False
        assert report1.total_valid >= 20

        # 3. Running again should yield 0 new inserts (all unchanged/updated)
        report2 = await import_facilities_from_file(sample_path, dry_run=False)
        assert report2.total_inserted == 0
        assert report2.total_no_op == report2.total_valid
    finally:
        await close_mongo_connection()

