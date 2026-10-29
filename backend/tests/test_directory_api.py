import pytest
from starlette.testclient import TestClient
from app.main import app

def test_directory_facilities_pagination_and_filters():
    with TestClient(app) as client:
        # 1. Base listing with default pagination (excludes test fixtures)
        res = client.get("/api/directory/facilities?limit=5&page=1")
        assert res.status_code == 200
        data = res.json()
        assert "items" in data
        assert data["total"] >= 19
        assert len(data["items"]) == 5
        assert data["page"] == 1
        assert data["limit"] == 5

        # 1b. Check include_fixtures=true includes edge cases
        res_fix = client.get("/api/directory/facilities?include_fixtures=true")
        assert res_fix.status_code == 200
        assert res_fix.json()["total"] >= 21

        # 2. Filter by province (DKI Jakarta)
        res_jkt = client.get("/api/directory/facilities?province=DKI%20Jakarta")
        assert res_jkt.status_code == 200
        jkt_data = res_jkt.json()
        assert jkt_data["total"] >= 2
        for item in jkt_data["items"]:
            assert "JAKARTA" in item["province"].upper()

        # 3. Filter by BPJS only
        res_bpjs = client.get("/api/directory/facilities?bpjs_only=true")
        assert res_bpjs.status_code == 200
        bpjs_data = res_bpjs.json()
        assert bpjs_data["total"] >= 15
        for item in bpjs_data["items"]:
            assert item["bpjs_contract_status"] == "VERIFIED"

        # 4. Filter by has_coords=true
        res_coords = client.get("/api/directory/facilities?has_coords=true")
        assert res_coords.status_code == 200
        coords_data = res_coords.json()
        for item in coords_data["items"]:
            assert item["coordinate_status"] == "VERIFIED"
            assert item["location"] is not None
            assert len(item["location"]["coordinates"]) == 2

        # 5. Check operational capacity mode separation
        # Kudus facility should be marked SIMULATION
        kudus_item = next((i for i in data["items"] if "RS-KDS" in i["code"]), None)
        if not kudus_item:
            res_kds = client.get("/api/directory/facilities?q=Kudus")
            assert res_kds.status_code == 200
            kudus_item = next((i for i in res_kds.json()["items"] if "RS-KDS" in i["code"]), None)
        
        if kudus_item:
            assert kudus_item["capacity_summary"]["data_mode"] == "SIMULATION"
            assert kudus_item["capacity_summary"]["bor"] is not None

        # National facility outside simulation (e.g. RSCM or Sardjito) should be UNAVAILABLE
        res_nat = client.get("/api/directory/facilities?q=Cipto")
        assert res_nat.status_code == 200
        cipto_items = res_nat.json()["items"]
        if cipto_items:
            assert cipto_items[0]["capacity_summary"]["data_mode"] == "UNAVAILABLE"
            assert "belum tersedia" in cipto_items[0]["capacity_summary"]["note"]

def test_directory_facility_detail():
    with TestClient(app) as client:
        # Search for RSUD dr. Loekmono Hadi
        res = client.get("/api/directory/facilities?q=Loekmono")
        assert res.status_code == 200
        items = res.json()["items"]
        assert len(items) >= 1
        fac_id = items[0]["facility_id"]

        # Get detail
        detail_res = client.get(f"/api/directory/facilities/{fac_id}")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["facility_id"] == fac_id
        assert detail["name"] is not None
        assert "capacity_summary" in detail
        assert "services" in detail

        # Non existent facility should return 404
        not_found_res = client.get("/api/directory/facilities/NON-EXISTENT-999")
        assert not_found_res.status_code == 404

def test_directory_provinces_and_statistics():
    with TestClient(app) as client:
        # Provinces endpoint
        prov_res = client.get("/api/directory/provinces")
        assert prov_res.status_code == 200
        provinces = prov_res.json()
        assert len(provinces) >= 5
        assert any(p["province"] == "DKI Jakarta" for p in provinces)
        assert any(p["province"] == "Jawa Tengah" for p in provinces)

        # Statistics endpoint (public facilities)
        stats_res = client.get("/api/directory/statistics")
        assert stats_res.status_code == 200
        stats = stats_res.json()
        assert stats["total_facilities"] >= 19
        assert stats["bpjs_verified"] >= 15
        assert stats["coordinates"]["verified"] >= 17
        assert "by_class" in stats
        assert stats["total_provinces"] >= 5

        # Statistics with fixtures
        stats_fix_res = client.get("/api/directory/statistics?include_fixtures=true")
        assert stats_fix_res.status_code == 200
        assert stats_fix_res.json()["total_facilities"] >= 21
