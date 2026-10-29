import pytest
from starlette.testclient import TestClient
from app.main import app
from app.config import settings

def test_root_endpoint():
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["app"] == settings.APP_NAME
        assert data["database"] == "peta_jkn_db"

def test_list_fktp_and_hospitals():
    with TestClient(app) as client:
        fktp_res = client.get("/api/faskes/fktp")
        hosp_res = client.get("/api/faskes/hospitals")
        
        assert fktp_res.status_code == 200
        assert len(fktp_res.json()) >= 3
        
        assert hosp_res.status_code == 200
        assert len(hosp_res.json()) >= 4

def test_recommendations_and_safeguard():
    with TestClient(app) as client:
        payload = {
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_JANTUNG",
            "urgency_level": "REGULER"
        }
        res = client.post("/api/faskes/recommendations", json=payload)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) >= 3
        
        # Verify that RSUD (BOR 90%) is locked by safeguard
        rsud = next((r for r in recs if r["hospital"]["code"] == "RS-KDS-01"), None)
        assert rsud is not None
        assert rsud["breakdown"]["is_locked_by_safeguard"] is True
        assert "Keterisian tempat tidur (BOR) kritis" in rsud["breakdown"]["safeguard_reason"]
        
        # Verify that Aisyiyah (BOR 45%) is NOT locked and ranked top
        aisyiyah = next((r for r in recs if r["hospital"]["code"] == "RS-KDS-02"), None)
        assert aisyiyah is not None
        assert aisyiyah["breakdown"]["is_locked_by_safeguard"] is False
        assert aisyiyah["rank"] == 1
        assert aisyiyah["recommendation_label"] == "REKOMENDASI UTAMA"

def test_atomic_reservation_and_ticket_checkin():
    with TestClient(app) as client:
        # 1. Blocked referral to RSUD without override
        blocked_payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "Pasien-Simulasi-001",
            "hospital_code": "RS-KDS-01",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Uji coba safeguard",
            "is_safeguard_override": False
        }
        blocked_res = client.post("/api/referrals", json=blocked_payload)
        assert blocked_res.status_code == 400
        assert "Safeguard Aktif" in blocked_res.json()["detail"]

        # 2. Successful referral to RS Aisyiyah
        success_payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "Pasien-Simulasi-002",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Pasien dengan keluhan nyeri dada angina stabil",
            "is_safeguard_override": False
        }
        ref_res = client.post("/api/referrals", json=success_payload)
        assert ref_res.status_code == 200
        ref_data = ref_res.json()
        assert ref_data["success"] is True
        plain_token = ref_data["plain_token"]
        assert plain_token is not None
        assert plain_token.startswith("PETA-")
        ticket_code = ref_data["ticket_code"]

        # 3. View public ticket info (no PII)
        tkt_res = client.get(f"/api/tickets/{ticket_code}")
        assert tkt_res.status_code == 200
        tkt_data = tkt_res.json()
        assert tkt_data["status"] == "ACTIVE"
        assert tkt_data["hospital_code"] == "RS-KDS-02"

        # 4. Check-in with invalid token
        invalid_res = client.post("/api/tickets/checkin", json={
            "token": "TOKEN_PALSU_123",
            "officer_id": "PETUGAS-01",
            "hospital_code": "RS-KDS-02"
        })
        assert invalid_res.status_code == 400

        # 5. Check-in with wrong hospital
        wrong_hosp_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "officer_id": "PETUGAS-01",
            "hospital_code": "RS-KDS-01"
        })
        assert wrong_hosp_res.status_code == 400
        assert "bukan faskes" in wrong_hosp_res.json()["detail"]

        # 6. Valid Check-in
        valid_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "officer_id": "PETUGAS-01",
            "hospital_code": "RS-KDS-02"
        })
        assert valid_res.status_code == 200
        assert valid_res.json()["success"] is True

        # 7. Replay / Double Check-in prevention
        double_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "officer_id": "PETUGAS-01",
            "hospital_code": "RS-KDS-02"
        })
        assert double_res.status_code == 400
        assert "Scan ganda dicegah" in double_res.json()["detail"]
