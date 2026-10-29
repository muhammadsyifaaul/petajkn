import pytest
from starlette.testclient import TestClient
from app.main import app

def test_regional_hierarchy_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/faskes/regions")
        assert res.status_code == 200
        data = res.json()
        assert "provinces" in data
        assert "demo_scope" in data
        assert any(p["name"] == "Jawa Tengah" and p["has_active_simulation"] for p in data["provinces"])

def test_service_catalog_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/faskes/services")
        assert res.status_code == 200
        data = res.json()
        assert len(data) >= 4
        codes = [s["code"] for s in data]
        assert "POLI_JANTUNG" in codes
        assert "POLI_PENYAKIT_DALAM" in codes

def test_fktp_filtering_and_patient_proximity():
    with TestClient(app) as client:
        # 1. Search by name
        res = client.get("/api/faskes/fktp?q=Wergu")
        assert res.status_code == 200
        data = res.json()
        assert len(data) >= 1
        assert "Wergu" in data[0]["name"]

        # 2. Patient GPS helper (computes distance to patient)
        res_gps = client.get("/api/faskes/fktp?patient_lat=-6.8048&patient_lng=110.8402")
        assert res_gps.status_code == 200
        data_gps = res_gps.json()
        assert len(data_gps) >= 1
        assert data_gps[0]["distance_to_patient_km"] is not None

def test_recommendations_provenance_and_distance():
    with TestClient(app) as client:
        res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG")
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0
        cand = recs[0]
        breakdown = cand["breakdown"]
        assert "straight_line_km" in breakdown
        assert "road_distance_km" in breakdown
        assert "routing_engine" in breakdown
        assert "data_provenance" in breakdown
        assert breakdown["straight_line_km"] > 0
        assert breakdown["road_distance_km"] >= breakdown["straight_line_km"]

def test_invalid_fktp_validation():
    with TestClient(app) as client:
        res = client.get("/api/faskes/recommendations?fktp_code=FKTP-NON-EXISTENT&service_code=POLI_JANTUNG")
        assert res.status_code == 400
        assert "tidak ditemukan" in res.json()["detail"]

def test_national_directory_in_recommendations():
    with TestClient(app) as client:
        # Referring FKTP with include_national=true to retrieve cross-regional catalog facilities
        res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&include_national=true")
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0
        
        # Check if catalog hospitals have honest null metrics and safeguard
        catalog_recs = [r for r in recs if r["hospital"]["capacity_status"] == "UNAVAILABLE"]
        assert len(catalog_recs) > 0
        first_cat = catalog_recs[0]
        assert first_cat["breakdown"]["total_dws_score"] is None
        assert first_cat["breakdown"]["bor"] is None
        assert first_cat["breakdown"]["is_locked_by_safeguard"] is True
        assert first_cat["breakdown"]["is_eligible_for_reservation"] is False
        assert "KATALOG_DIREKTORI" in first_cat["breakdown"]["data_provenance"]
        assert "coverage_status" in first_cat["hospital"]
        assert first_cat["hospital"]["coverage_status"] in ["SERVICE_VERIFIED", "LOCATION_VERIFIED", "CATALOG_ONLY"]

def test_cross_region_and_dws_transparency():
    with TestClient(app) as client:
        # FKTP in Kudus, requesting destination in Kota Semarang (cross-region)
        res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&regency=Kota%20Semarang")
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0
        cand = recs[0]
        # Must be flagged as cross region
        assert cand["breakdown"]["is_cross_region"] is True
        assert cand["breakdown"]["dws_policy_version"] == "v2.0-composite"
        assert cand["breakdown"]["formula_explanation"] is not None


