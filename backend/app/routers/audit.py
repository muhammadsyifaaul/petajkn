from fastapi import APIRouter
from typing import List, Dict, Any
from app.database import get_database

router = APIRouter(prefix="/api/audit", tags=["Governance & Audit Logs"])

@router.get("/logs")
async def list_audit_logs():
    """Lists audit logs for traceability and governance review."""
    db = get_database()
    cursor = db.audit_logs.find({}).sort("created_at", -1).limit(50)
    docs = await cursor.to_list(length=50)
    for d in docs:
        d["_id"] = str(d["_id"])
        if "created_at" in d and hasattr(d["created_at"], "isoformat"):
            d["created_at"] = d["created_at"].isoformat()
    return docs

@router.get("/status")
async def system_status():
    """Returns general health status of PETA-JKN services."""
    db = get_database()
    hosp_count = await db.hospitals.count_documents({})
    fktp_count = await db.fktps.count_documents({})
    ref_count = await db.referrals.count_documents({})
    
    return {
        "status": "ONLINE",
        "app": "PETA-JKN Backend Service",
        "environment": "development",
        "database": "peta_jkn_db",
        "hospitals_registered": hosp_count,
        "fktps_registered": fktp_count,
        "total_referrals": ref_count
    }
