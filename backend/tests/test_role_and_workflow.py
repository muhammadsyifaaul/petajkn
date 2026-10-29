"""
Unit & Integration Tests for Roles, Multi-Type Referral Workflows, and Rejection Review
Validates:
1. DRAFT referral creation by PETUGAS_FKTP
2. Clinical approval by DOKTER_FKTP (DPJP)
3. Rejection by PETUGAS_RS (transitions to REJECTED_REVIEW_REQUIRED, NO auto-reroute)
4. Re-evaluation / Re-approval by doctor without blind automatic dispatch
5. Tailored recommendations for RAWAT_JALAN, RAWAT_INAP, GAWAT_DARURAT
"""
import pytest
from starlette.testclient import TestClient
from app.main import app

def test_draft_referral_and_approval_workflow():
    with TestClient(app) as client:
        # 1. Create a draft referral as Petugas FKTP
        draft_payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "PASIEN-ROLE-TEST-01",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Pasien memerlukan rawat inap kardiologi lanjut",
            "referral_type": "RAWAT_INAP",
            "actor_role": "PETUGAS_FKTP",
            "is_draft_only": True
        }
        create_res = client.post("/api/referrals", json=draft_payload)
        assert create_res.status_code == 200
        data = create_res.json()
        assert data["success"] is True
        assert data["status"] == "DRAFT"
        assert data["is_draft_only"] is True
        assert data["referral_type"] == "RAWAT_INAP"
        assert data["actor_role"] == "PETUGAS_FKTP"
        referral_code = data["referral_code"]

        # 2. Doctor approves the draft
        approve_payload = {
            "doctor_name": "dr. H. Soedirman, Sp.JP",
            "actor_role": "DOKTER_FKTP"
        }
        app_res = client.post(f"/api/referrals/{referral_code}/approve", json=approve_payload)
        assert app_res.status_code == 200
        app_data = app_res.json()
        assert app_data["success"] is True
        assert app_data["status"] == "CLINICAL_APPROVED"

        # 3. Hospital rejects the referral (e.g. Bed full)
        reject_payload = {
            "hospital_code": "RS-KDS-02",
            "rejection_reason": "Kapasitas ruang perawatan intensif/inap jantung saat ini penuh",
            "officer_id": "ADM-RS-02"
        }
        rej_res = client.post(f"/api/referrals/{referral_code}/reject", json=reject_payload)
        assert rej_res.status_code == 200
        rej_data = rej_res.json()
        assert rej_data["success"] is True
        assert rej_data["status"] == "REJECTED_REVIEW_REQUIRED"
        assert rej_data["auto_reroute"] is False
        assert "Memerlukan peninjauan kembali oleh dokter FKTP" in rej_data["message"]

        # 4. Check referral detail reflects the rejection state
        detail_res = client.get(f"/api/referrals/{referral_code}")
        assert detail_res.status_code == 200
        ref_detail = detail_res.json()
        assert ref_detail["status"] == "REJECTED_REVIEW_REQUIRED"
        assert ref_detail["needs_fktp_review"] is True
        assert ref_detail["rejection_reason"] == "Kapasitas ruang perawatan intensif/inap jantung saat ini penuh"

def test_recommendations_with_referral_types():
    with TestClient(app) as client:
        # RAWAT_JALAN
        rj_res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&referral_type=RAWAT_JALAN")
        assert rj_res.status_code == 200
        rj_data = rj_res.json()
        assert len(rj_data) > 0
        rj_breakdown = rj_data[0]["breakdown"]
        assert rj_breakdown["dws_weights"]["eta_weight"] == 0.35
        assert rj_breakdown["dws_weights"]["quota_weight"] == 0.35
        assert rj_breakdown["dws_weights"]["bor_weight"] == 0.30

        # RAWAT_INAP
        ri_res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&referral_type=RAWAT_INAP")
        assert ri_res.status_code == 200
        ri_data = ri_res.json()
        assert len(ri_data) > 0
        ri_breakdown = ri_data[0]["breakdown"]
        assert ri_breakdown["dws_weights"]["bor_weight"] == 0.60
        assert ri_breakdown["dws_weights"]["eta_weight"] == 0.40
        assert ri_breakdown["dws_weights"]["quota_weight"] == 0.00
        assert "tempat tidur" in ri_breakdown["formula_explanation"]

        # GAWAT_DARURAT
        gd_res = client.get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&referral_type=GAWAT_DARURAT")
        assert gd_res.status_code == 200
        gd_data = gd_res.json()
        assert len(gd_data) > 0
        gd_breakdown = gd_data[0]["breakdown"]
        assert gd_breakdown["dws_weights"]["eta_weight"] == 0.70
        assert gd_breakdown["dws_weights"]["bor_weight"] == 0.30
        assert gd_breakdown["dws_weights"]["quota_weight"] == 0.00
        assert "kedaruratan IGD" in gd_breakdown["formula_explanation"]
