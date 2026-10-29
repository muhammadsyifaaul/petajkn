"""
End-to-End Integration Test for PETA-JKN
Validates complete lifecycle:
1. Health & Root endpoints
2. Geospatial Discovery & DWS Recommendation Engine (Puskesmas Purwosari Kudus)
3. Safeguard Overcapacity Protection (RSUD dr. Loekmono Hadi BOR 90% >= 85% locked)
4. Atomic Smart Lock Quota Reservation (RSU 'Aisyiyah Kudus quota decremented)
5. Cryptographic Opaque Token Generation & Single-Use Check-in
6. Anti-Replay & Hospital Mismatch Protection
7. Dynamic Capacity Simulation & Automatic Lock Release
8. Audit Trail Verification
"""
import pytest
from starlette.testclient import TestClient
from app.main import app
from app.database import get_sync_db

def test_full_e2e_referral_lifecycle():
    with TestClient(app) as client:
        # 1. Health & Root
        health_res = client.get("/api/health")
        assert health_res.status_code == 200
        health_data = health_res.json()
        assert health_data["status"] == "ok"
        assert health_data["database"] == "connected"

        # 2. FKTP & Hospital discovery
        fktp_res = client.get("/api/faskes/fktp")
        assert fktp_res.status_code == 200
        fktps = fktp_res.json()
        assert len(fktps) >= 3
        test_fktp = fktps[0]
        fktp_code = test_fktp["code"]

        # 3. DWS Recommendations with Overcapacity Safeguard
        rec_res = client.get(f"/api/faskes/recommendations?fktp_code={fktp_code}&service_code=POLI_JANTUNG")
        assert rec_res.status_code == 200
        recommendations = rec_res.json()
        assert len(recommendations) >= 3

        # Check that RSUD dr. Loekmono Hadi (RS-KDS-01, BOR 90%) is LOCKED
        rsud = next((r for r in recommendations if r["hospital"]["code"] == "RS-KDS-01"), None)
        assert rsud is not None
        assert rsud["breakdown"]["is_locked_by_safeguard"] is True
        assert "Keterisian tempat tidur (BOR) kritis" in rsud["breakdown"]["safeguard_reason"]

        # Check that RSU 'Aisyiyah (RS-KDS-02, BOR 45%) is UNLOCKED and TOP RANKED
        aisyiyah = next((r for r in recommendations if r["hospital"]["code"] == "RS-KDS-02"), None)
        assert aisyiyah is not None
        assert aisyiyah["breakdown"]["is_locked_by_safeguard"] is False
        assert aisyiyah["rank"] == 1
        initial_quota = aisyiyah["service"]["quota_remaining"]

        # 4. Safeguard Blocking Check: Attempt referral to RSUD without override
        blocked_payload = {
            "fktp_code": fktp_code,
            "patient_pseudonym": "PASIEN-TEST-E2E-001",
            "hospital_code": "RS-KDS-01",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Uji coba blokir safeguard overcapacity",
            "is_safeguard_override": False
        }
        blocked_res = client.post("/api/referrals", json=blocked_payload)
        assert blocked_res.status_code == 400
        assert "Safeguard Aktif" in blocked_res.json()["detail"]

        # 5. Atomic Smart Lock Reservation on RSU 'Aisyiyah
        success_payload = {
            "fktp_code": fktp_code,
            "patient_pseudonym": "PASIEN-TEST-E2E-002",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Pasien dengan nyeri dada angina stabil evaluasi kardiologi",
            "is_safeguard_override": False
        }
        create_res = client.post("/api/referrals", json=success_payload)
        assert create_res.status_code == 200
        ref_data = create_res.json()
        assert ref_data["success"] is True
        ref_code = ref_data["referral_code"]
        plain_token = ref_data["plain_token"]
        ticket_code = ref_data["ticket_code"]
        assert plain_token.startswith("PETA-")

        # Verify atomic quota decrement in database
        db = get_sync_db()
        h_doc = db.hospitals.find_one({"code": "RS-KDS-02"})
        svc_doc = next(s for s in h_doc["services"] if s["code"] == "POLI_JANTUNG")
        assert svc_doc["quota_remaining"] == initial_quota - 1

        # 6. Anti-Mismatch Hospital Protection: Try check-in at RS Kumalasiwi (RS-KDS-04)
        mismatch_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "hospital_code": "RS-KDS-04",
            "officer_id": "ADM-TEST-WRONG-RS"
        })
        assert mismatch_res.status_code == 400
        assert "bukan faskes" in mismatch_res.json()["detail"].lower()

        # 7. Valid Single-Use Check-In at correct hospital (RS-KDS-02)
        valid_checkin_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "hospital_code": "RS-KDS-02",
            "officer_id": "ADM-TEST-CORRECT-RS"
        })
        assert valid_checkin_res.status_code == 200
        checkin_data = valid_checkin_res.json()
        assert checkin_data["success"] is True
        assert checkin_data["ticket_code"] == ticket_code

        # 8. Anti-Replay Protection: Try checking in again with same token
        replay_res = client.post("/api/tickets/checkin", json={
            "token": plain_token,
            "hospital_code": "RS-KDS-02",
            "officer_id": "ADM-TEST-REPLAY"
        })
        assert replay_res.status_code == 400
        assert "scan ganda dicegah" in replay_res.json()["detail"].lower()

        # 9. Dynamic Simulation: Unlock RSUD dr. Loekmono Hadi by lowering BOR to 70%
        update_res = client.patch("/api/faskes/capacity", json={
            "hospital_code": "RS-KDS-01",
            "bor_percentage": 70.0,
            "service_code": "POLI_JANTUNG",
            "quota_remaining": 15
        })
        assert update_res.status_code == 200

        # Re-check recommendations: Loekmono Hadi should now be UNLOCKED!
        rec_after = client.get(f"/api/faskes/recommendations?fktp_code={fktp_code}&service_code=POLI_JANTUNG").json()
        rsud_after = next(r for r in rec_after if r["hospital"]["code"] == "RS-KDS-01")
        assert rsud_after["breakdown"]["is_locked_by_safeguard"] is False
        assert rsud_after["breakdown"]["total_dws_score"] > 0

        # Restore Loekmono Hadi back to BOR 90%
        client.patch("/api/faskes/capacity", json={
            "hospital_code": "RS-KDS-01",
            "bor_percentage": 90.0,
            "service_code": "POLI_JANTUNG",
            "quota_remaining": 0
        })

        # 10. Audit Trail Verification
        audit_res = client.get("/api/audit/logs")
        assert audit_res.status_code == 200
        logs = audit_res.json()
        assert len(logs) >= 3

        print("\n[SUCCESS] Complete End-to-End Referral Lifecycle Verified Successfully!")
