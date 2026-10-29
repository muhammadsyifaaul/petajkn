import pytest
from starlette.testclient import TestClient
from app.main import app

def test_referrals_list_redaction_and_headers():
    with TestClient(app) as client:
        res = client.get("/api/referrals")
        assert res.status_code == 200
        assert res.headers.get("X-Demo-Environment") == "PETA-JKN-PROTOTYPE"
        assert res.headers.get("X-Data-Classification") == "SYNTHETIC-SIMULATION"
        
        referrals = res.json()
        assert isinstance(referrals, list)
        for ref in referrals:
            # Clinical notes should NOT be exposed in general list
            assert "clinical_notes" not in ref
            assert ref.get("clinical_notes_redacted") is True

import uuid

def test_idempotent_reservation_key_preservation():
    with TestClient(app) as client:
        test_key = f"IDEMP-TEST-{uuid.uuid4().hex[:12].upper()}"
        payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "PASIEN-IDEMP-CHECK",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Uji coba stabilitas idempotency",
            "is_safeguard_override": False,
            "idempotency_key": test_key
        }
        res1 = client.post("/api/referrals", json=payload)
        assert res1.status_code == 200
        data1 = res1.json()
        assert data1["idempotency_key"] == test_key
        assert data1["replayed"] is False

        # Replay same payload with identical idempotency key (simulating network retry)
        res2 = client.post("/api/referrals", json=payload)
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["idempotency_key"] == test_key
        assert data2["replayed"] is True
        assert data2["referral_code"] == data1["referral_code"]

def test_checkin_by_ticket_code_and_resilient_resolution():
    with TestClient(app) as client:
        # Create a referral for RS-KDS-02
        ref_payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "PASIEN-CHECKIN-FLEX-01",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_PENYAKIT_DALAM",
            "clinical_notes": "Uji checkin fleksibel",
            "is_safeguard_override": False
        }
        ref_res = client.post("/api/referrals", json=ref_payload)
        assert ref_res.status_code == 200
        data = ref_res.json()
        ticket_code = data["ticket_code"]
        referral_code = data["referral_code"]

        # 1. Hospital mismatch informative error
        wrong_hosp = client.post("/api/tickets/checkin", json={
            "token": ticket_code,
            "hospital_code": "RS-KDS-03",
            "officer_id": "TEST-OFFICER"
        })
        assert wrong_hosp.status_code == 400
        assert "dialokasikan untuk RS RS-KDS-02" in wrong_hosp.json()["detail"]
        assert "bukan faskes RS-KDS-03" in wrong_hosp.json()["detail"]

        # 2. Resilient check-in using ticket_code directly (e.g. from printed slip)
        checkin_res = client.post("/api/tickets/checkin", json={
            "token": ticket_code,
            "hospital_code": "RS-KDS-02",
            "officer_id": "TEST-OFFICER"
        })
        assert checkin_res.status_code == 200
        assert checkin_res.json()["success"] is True
        assert checkin_res.json()["ticket_code"] == ticket_code

        # 3. Double-checkin rejection
        double_checkin = client.post("/api/tickets/checkin", json={
            "token": ticket_code,
            "hospital_code": "RS-KDS-02",
            "officer_id": "TEST-OFFICER"
        })
        assert double_checkin.status_code == 400
        assert "Scan ganda dicegah" in double_checkin.json()["detail"]
