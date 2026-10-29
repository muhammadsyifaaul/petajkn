import logging
import hashlib
import math
import random
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.database import get_database

from app.config import settings
from app.schemas.domain import (
    SiranapFacilitySnapshot, SiranapStatusResponse
)
from app.adapters.siranap import (
    get_siranap_provider, KUDUS_HOSPITAL_MAPPINGS,
    generate_simulated_bed_snapshot
)

logger = logging.getLogger("peta_jkn.routers.siranap")

router = APIRouter(prefix="/api/siranap", tags=["SIRANAP Rawat Inap Kemenkes"])


@router.get("/status", response_model=SiranapStatusResponse)
async def get_siranap_status():
    """
    Returns the current operational status, active mode (simulation vs official),
    upstream configuration, and circuit breaker health of the SIRANAP integration.
    """
    provider = get_siranap_provider()
    active_mode = provider.get_mode()
    is_enabled = provider.is_enabled()
    cb_status = provider.get_circuit_breaker_status()

    disclaimer = (
        "Konektor resmi SIRANAP berstatus aktif." if is_enabled else
        "Konektor resmi SIRANAP belum aktif. Data pada katalog simulasi PETA-JKN dibuat sintetis dan bukan data Kemenkes atau kondisi aktual rumah sakit. "
    ) + "Ketersediaan kamar wajib dikonfirmasi langsung ke rumah sakit."

    return SiranapStatusResponse(
        mode=active_mode,
        enabled=is_enabled,
        active_provider=provider.__class__.__name__,
        upstream_url=settings.SIRANAP_BASE_URL,
        cache_ttl_seconds=settings.SIRANAP_CACHE_TTL_SECONDS,
        circuit_breaker_status=cb_status,
        total_hospitals_mapped=len(KUDUS_HOSPITAL_MAPPINGS),
        disclaimer=disclaimer
    )


@router.get("/hospitals", response_model=List[SiranapFacilitySnapshot])
async def list_siranap_hospitals(
    regency_code: Optional[str] = Query("3319", description="Kode BPS kabupaten/kota (default 3319 = Kudus)")
):
    """
    Returns list of bed availability snapshots for mapped hospitals in the specified region.
    """
    provider = get_siranap_provider()
    return await provider.list_hospitals(regency_code=regency_code)


@router.get("/simulation-catalog")
async def list_simulated_catalog(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    q: Optional[str] = Query(None, description="Cari nama atau kode rumah sakit"),
    province: Optional[str] = Query(None),
    regency_city: Optional[str] = Query(None),
):
    """Paginated deterministic synthetic bed inventory for hospitals in the facility catalog."""
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Katalog fasilitas belum tersedia")

    q_str = q.strip() if isinstance(q, str) and q.strip() else None
    prov_str = province.strip() if isinstance(province, str) and province.strip() else None
    reg_str = regency_city.strip() if isinstance(regency_city, str) and regency_city.strip() else None

    query = {
        "facility_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}},
        "code": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}},
        "facility_type": {"$regex": "rumah sakit|rs|hospital", "$options": "i"},
    }
    if q_str:
        term = {"$regex": q_str, "$options": "i"}
        query["$or"] = [{"name": term}, {"official_name": term}, {"code": term}]
    if prov_str:
        query["province"] = {"$regex": f"^{prov_str}$", "$options": "i"}
    if reg_str:
        query["regency_city"] = {"$regex": f"^{reg_str}$", "$options": "i"}

    total = await db.facility_directory.count_documents(query)
    docs = await db.facility_directory.find(query).sort("name", 1).skip((page - 1) * page_size).limit(page_size).to_list(length=page_size)
    items = []
    provider = get_siranap_provider()

    for doc in docs:
        hosp_code = str(doc.get("code") or "")
        kode_rs = str(doc.get("kode_rs") or "")
        hosp_name = (doc.get("name") or doc.get("official_name") or "").strip()

        # Reconcile with authoritative pilot snapshots if this is a pilot hospital
        pilot_snap = None
        if hasattr(provider, "_snapshots"):
            if hosp_code and hosp_code in provider._snapshots:
                pilot_snap = provider._snapshots[hosp_code]
            elif kode_rs and kode_rs in provider._snapshots:
                pilot_snap = provider._snapshots[kode_rs]
            elif hosp_name:
                for ps in provider._snapshots.values():
                    if ps.hospital_name.lower() == hosp_name.lower():
                        pilot_snap = ps
                        break

        if pilot_snap:
            items.append(pilot_snap.model_dump())
            continue

        identity = str(doc.get("facility_id") or hosp_code or hosp_name or "unknown")
        snap = generate_simulated_bed_snapshot(
            facility_id=identity,
            hospital_code=hosp_code or identity,
            hospital_name=hosp_name or "Rumah Sakit",
            kode_rs=doc.get("kode_rs") or hosp_code,
            hospital_class=doc.get("hospital_class") or "C",
            province=doc.get("province") or "Jawa Tengah",
            regency_city=doc.get("regency_city") or "Kabupaten Kudus",
            address=doc.get("address") or "-",
            phone=doc.get("phone") or "-",
            custom_total_beds=doc.get("total_beds"),
            custom_bor=doc.get("bor")
        )
        items.append(snap.model_dump())

    # Available distinct provinces in hospital catalog for filter convenience
    base_filter = {
        "facility_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}},
        "facility_type": {"$regex": "rumah sakit|rs|hospital", "$options": "i"},
    }
    available_provinces = sorted(await db.facility_directory.distinct("province", base_filter))

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
        "data_mode": "SIMULATION",
        "source_system": "PETAJKN_SIRANAP_SIMULATION",
        "available_provinces": available_provinces,
        "disclaimer": "SIMULASI PETA-JKN: data sintetis, bukan data SIRANAP Kemenkes atau ketersediaan aktual. Tidak boleh dipakai untuk keputusan klinis, rujukan, atau reservasi.",
    }



@router.get("/hospitals/{hospital_identifier}", response_model=SiranapFacilitySnapshot)
async def get_siranap_hospital(hospital_identifier: str):
    """
    Returns bed availability snapshot for a specific hospital by PETA-JKN code (e.g. 'RS-KDS-01')
    or official 7-digit Kemenkes registration code (e.g. '3319011').
    """
    provider = get_siranap_provider()
    snapshot = await provider.get_hospital_beds(hospital_identifier)
    if not snapshot:
        raise HTTPException(
            status_code=404,
            detail=f"Fasilitas kesehatan dengan kode '{hospital_identifier}' belum terpetakan dalam integrasi SIRANAP."
        )
    return snapshot
