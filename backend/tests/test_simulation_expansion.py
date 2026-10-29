import pytest
from starlette.testclient import TestClient
from app.main import app

def test_regional_hierarchy_simulation_readiness():
    with TestClient(app) as client:
        res = client.get("/api/faskes/regions")
        assert res.status_code == 200
        data = res.json()
        assert "provinces" in data
        provinces = data["provinces"]
        
        # 1. Kudus must be OPERATIONAL_CONNECTED
        jt = next((p for p in provinces if p["code"] == "JT" or p["name"] == "Jawa Tengah"), None)
        assert jt is not None
        kudus = next((r for r in jt["regencies"] if "Kudus" in r["name"]), None)
        assert kudus is not None
        assert kudus["simulation_readiness"] == "OPERATIONAL_CONNECTED"
        assert kudus["has_active_simulation"] is True

        # 2. Check DKI Jakarta regencies have simulation readiness
        dki = next((p for p in provinces if "Jakarta" in p["name"]), None)
        assert dki is not None
        jkt_pusat = next((r for r in dki["regencies"] if "Jakarta Pusat" in r["name"]), None)
        assert jkt_pusat is not None
        assert jkt_pusat["simulation_readiness"] in ["SIMULATION_READY", "ORIGIN_REQUIRED"]

def test_mapped_simulation_fktp_origins():
    with TestClient(app) as client:
        # Fetch FKTP in DKI Jakarta
        res = client.get("/api/faskes/fktp?province=DKI%20Jakarta")
        assert res.status_code == 200
        fktp_list = res.json()
        assert len(fktp_list) > 0
        
        # Verify simulated FKTP provenance and fields
        sim_fktp = next((f for f in fktp_list if f["origin_type"] == "SIMULATED_FROM_MAPPED_FACILITY"), None)
        assert sim_fktp is not None
        assert sim_fktp["is_simulation"] is True
        assert "provenance_note" in sim_fktp
        assert "data_source" in sim_fktp

def test_simulation_recommendations_with_mapped_fktp():
    with TestClient(app) as client:
        # Request recommendations using a mapped simulation origin in Jakarta (Gambir)
        res = client.get(
            "/api/faskes/recommendations"
            "?fktp_code=SIM-ORIGIN-3171-01"
            "&service_code=POLI_JANTUNG"
            "&province=DKI%20Jakarta"
            "&simulation_mode=true"
        )
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first_rec = data[0]
        assert "hospital" in first_rec
        assert "breakdown" in first_rec
        breakdown = first_rec["breakdown"]
        assert breakdown["straight_line_km"] > 0
        assert "total_dws_score" in breakdown
        assert breakdown["capacity_status"] in ["AVAILABLE", "LIMITED", "UNAVAILABLE", "SIMULATION"]

def test_simulation_recommendations_with_user_pin():
    with TestClient(app) as client:
        # Interactive user pin placed at Monas, Jakarta
        res = client.get(
            "/api/faskes/recommendations"
            "?fktp_code=SIMULATED_USER_PIN"
            "&service_code=POLI_JANTUNG"
            "&origin_type=SIMULATED_USER_PIN"
            "&origin_name=Titik%20Monas%20Simulasi"
            "&origin_lat=-6.1754"
            "&origin_lng=106.8272"
            "&province=DKI%20Jakarta"
            "&simulation_mode=true"
        )
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) > 0

        # Check distance is calculated relative to Monas
        rec = data[0]
        assert rec["breakdown"]["straight_line_km"] > 0
        assert rec["breakdown"]["routing_engine"] is not None

def test_isolated_simulation_reservation_and_ticket_watermark():
    with TestClient(app) as client:
        # 1. Create a simulated referral using user pin and catalog hospital
        payload = {
            "patient_pseudonym": "PASIEN-SIM-TEST-99",
            "fktp_code": "SIMULATED_USER_PIN",
            "hospital_code": "FAC-DKI-001",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Uji simulasi alur rujukan regional tanpa mengurangi kuota operasional",
            "simulation_mode": True,
            "origin_type": "SIMULATED_USER_PIN",
            "origin_name": "Titik Pin Pengujian",
            "origin_coordinates": [106.8272, -6.1754]
        }
        res = client.post("/api/referrals", json=payload)
        assert res.status_code == 200
        ref_data = res.json()
        
        # Verify simulation flags and watermarks
        assert ref_data["is_simulation"] is True
        assert ref_data["referral_code"].startswith("SIMULASI-")
        assert "SIMULASI" in ref_data["watermark"]
        assert ref_data["ticket_code"].startswith("TKT-SIM-")
        assert ref_data["plain_token"].startswith("PETA-SIM-")

        # 2. Check ticket lookup endpoint by ticket_code
        ticket_res = client.get(f"/api/tickets/{ref_data['ticket_code']}")
        assert ticket_res.status_code == 200
        ticket_view = ticket_res.json()
        assert ticket_view["ticket_code"] == ref_data["ticket_code"]
        assert ticket_view["is_simulation"] is True
        assert "SIMULASI" in ticket_view["watermark"]

        # 3. Check ticket check-in lifecycle
        checkin_res = client.post("/api/tickets/checkin", json={
            "token": ref_data["plain_token"],
            "hospital_code": "FAC-DKI-001",
            "officer_id": "PETUGAS-SIM-01"
        })
        assert checkin_res.status_code == 200
        checkin_data = checkin_res.json()
        assert checkin_data["success"] is True
        assert checkin_data["ticket_code"] == ref_data["ticket_code"]

        # 4. Verify post check-in status
        ticket_after = client.get(f"/api/tickets/{ref_data['ticket_code']}")
        assert ticket_after.status_code == 200
        assert ticket_after.json()["status"] == "USED"
        assert ticket_after.json()["is_simulation"] is True
