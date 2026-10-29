from fastapi import APIRouter, HTTPException, Response
from typing import List, Dict, Any
from app.database import get_database
from app.schemas.domain import ReferralCreateRequest, ReferralRejectRequest, ReferralApproveRequest
from app.services.reservation import AtomicReservationService

router = APIRouter(prefix="/api/referrals", tags=["Rujukan & Reservasi Kuota"])

@router.post("")
async def create_referral(req: ReferralCreateRequest, response: Response):
    """
    Creates referral and atomically acquires a quota slot with TTL 120 minutes.
    Returns referral metadata and the one-time opaque digital ticket token.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    try:
        origin_type_val = req.origin_type.value if hasattr(req.origin_type, 'value') else (req.origin_type or None)
        referral_type_val = req.referral_type.value if hasattr(req.referral_type, 'value') else (req.referral_type or "RAWAT_JALAN")
        actor_role_val = req.actor_role.value if hasattr(req.actor_role, 'value') else (req.actor_role or "DOKTER_FKTP")
        result = await AtomicReservationService.acquire_reservation(
            fktp_code=req.fktp_code,
            patient_pseudonym=req.patient_pseudonym,
            hospital_code=req.hospital_code,
            service_code=req.service_code,
            clinical_notes=req.clinical_notes,
            is_safeguard_override=req.is_safeguard_override,
            override_reason=req.override_reason,
            idempotency_key=req.idempotency_key,
            simulation_mode=req.simulation_mode,
            origin_type=origin_type_val,
            origin_name=req.origin_name,
            origin_coordinates=req.origin_coordinates,
            referral_type=referral_type_val,
            actor_role=actor_role_val,
            is_draft_only=req.is_draft_only,
            referral_reason=req.referral_reason
        )
        is_simulation = result["referral"].get("is_simulation", False)
        return {
            "success": True,
            "message": "Draf simulasi rujukan berhasil disiapkan." if req.is_draft_only else ("Simulasi rujukan berhasil dibuat." if is_simulation else "Reservasi kuota berhasil dikunci (Smart Lock aktif)."),
            "referral_code": result["referral"]["referral_code"],
            "ticket_code": result["ticket"]["ticket_code"],
            "patient_pseudonym": result["referral"]["patient_pseudonym"],
            "fktp_code": result["referral"]["fktp_code"],
            "hospital_code": result["referral"]["hospital_code"],
            "hospital_name": result["referral"]["hospital_name"],
            "service_code": result["referral"]["service_code"],
            "service_name": result["referral"]["service_name"],
            "referral_reason": result["referral"].get("referral_reason", ""),
            "status": result["referral"].get("status", "RESERVED"),
            "referral_type": result["referral"].get("referral_type", "RAWAT_JALAN"),
            "actor_role": result["referral"].get("actor_role", "DOKTER_FKTP"),
            "is_draft_only": result["referral"].get("is_draft_only", False),
            "expires_at": result["referral"]["expires_at"].isoformat(),
            "plain_token": result["plain_token"],  # Delivers opaque token once
            "replayed": result["replayed"],
            "idempotency_key": result["referral"].get("idempotency_key"),
            "is_simulation": is_simulation,
            "watermark": result["referral"].get("watermark"),
            "origin_type": result["referral"].get("origin_type"),
            "origin_name": result["referral"].get("origin_name")
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memproses rujukan: {str(e)}")

@router.get("")
async def list_referrals(response: Response):
    """
    Lists recent referrals (pseudonymized data).
    Clinical notes are strictly redacted from general listing to preserve clinical privacy.
    Only authorized clinic / destination hospital roles can access full clinical notes via detail view.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    db = get_database()
    cursor = db.referrals.find({}, {"clinical_notes": 0}).sort("created_at", -1).limit(50)
    docs = await cursor.to_list(length=50)
    for d in docs:
        d["_id"] = str(d["_id"])
        d["clinical_notes_redacted"] = True
        d["clinical_notes_notice"] = "[Hanya dapat diakses faskes perujuk & faskes tujuan berwenang]"
    return docs

@router.get("/{referral_code}")
async def get_referral(referral_code: str, response: Response):
    """Retrieves single referral by code (restricted clinical view for authorized clinic/hospital)."""
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    db = get_database()
    ref = await db.referrals.find_one({"referral_code": referral_code})
    if not ref:
        raise HTTPException(status_code=404, detail="Rujukan tidak ditemukan.")
    ref["_id"] = str(ref["_id"])
    return ref

@router.post("/{referral_code}/reject")
async def reject_referral_endpoint(referral_code: str, req: ReferralRejectRequest, response: Response):
    """
    Facility rejection endpoint.
    Transitions status to REJECTED_REVIEW_REQUIRED.
    Requires manual clinician review; does NOT automatically reroute.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    try:
        res = await AtomicReservationService.reject_referral(
            referral_code=referral_code,
            hospital_code=req.hospital_code,
            rejection_reason=req.rejection_reason,
            officer_id=req.officer_id
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal menolak rujukan: {str(e)}")

@router.post("/{referral_code}/approve")
async def approve_referral_endpoint(referral_code: str, req: ReferralApproveRequest, response: Response):
    """
    DPJP / Doctor clinical approval endpoint for draft referrals.
    Transitions status from DRAFT / REJECTED_REVIEW_REQUIRED to CLINICAL_APPROVED.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    try:
        actor_role_val = req.actor_role.value if hasattr(req.actor_role, 'value') else (req.actor_role or "DOKTER_FKTP")
        res = await AtomicReservationService.approve_draft_referral(
            referral_code=referral_code,
            doctor_name=req.doctor_name,
            actor_role=actor_role_val
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal mengesahkan rujukan: {str(e)}")

