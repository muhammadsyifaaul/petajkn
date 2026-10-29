import logging
import hashlib
from fastapi import APIRouter, HTTPException
from app.database import get_database
from app.schemas.domain import TicketCheckInRequest
from app.services.reservation import AtomicReservationService

logger = logging.getLogger("peta_jkn.tickets")
router = APIRouter(prefix="/api/tickets", tags=["Tiket Digital & Check-In"])

@router.get("/{ticket_code}")
async def get_ticket(ticket_code: str):
    """
    Returns public verification data for patient ticket without exposing personal data.
    Supports lookup by ticket_code, referral_code, or opaque token.
    """
    db = get_database()
    clean_code = ticket_code.strip()
    upper_code = clean_code.upper()
    token_hash = hashlib.sha256(clean_code.encode("utf-8")).hexdigest()

    ticket = await db.tickets.find_one({
        "$or": [
            {"ticket_code": upper_code},
            {"referral_code": upper_code},
            {"token_hash": token_hash}
        ]
    })
    if not ticket:
        raise HTTPException(status_code=404, detail="Tiket tidak ditemukan.")
    
    hosp = await db.hospitals.find_one({"code": ticket["hospital_code"]})
    if not hosp:
        hosp = await db.facility_directory.find_one({
            "$or": [{"code": ticket["hospital_code"]}, {"id": ticket["hospital_code"]}, {"kode_faskes": ticket["hospital_code"]}]
        })
    hosp_name = (hosp.get("name") or hosp.get("nama_faskes") or ticket["hospital_code"]) if hosp else ticket["hospital_code"]
    
    return {
        "ticket_code": ticket["ticket_code"],
        "referral_code": ticket.get("referral_code"),
        "hospital_code": ticket["hospital_code"],
        "hospital_name": hosp_name,
        "service_name": ticket["service_name"],
        "status": ticket["status"],
        "created_at": ticket["created_at"].isoformat(),
        "expires_at": ticket["expires_at"].isoformat(),
        "checked_in_at": ticket.get("checked_in_at").isoformat() if ticket.get("checked_in_at") else None,
        "is_simulation": ticket.get("is_simulation", False),
        "watermark": ticket.get("watermark")
    }

@router.post("/checkin")
async def checkin_ticket(req: TicketCheckInRequest):
    """
    Validates token at hospital kiosk and transitions status to CHECKED_IN.
    Guarantees single-use verification.
    """
    try:
        result = await AtomicReservationService.validate_and_checkin(
            token=req.token,
            officer_id=req.officer_id,
            hospital_code=req.hospital_code
        )
        return result
    except ValueError as e:
        logger.warning(f"Check-in ditolak: {e} (token: {req.token[:12]}..., hospital: {req.hospital_code})")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Gagal memvalidasi check-in: {e}")
        raise HTTPException(status_code=500, detail=f"Gagal memvalidasi check-in: {str(e)}")
