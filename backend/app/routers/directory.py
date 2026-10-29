import math
import re
from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from app.database import get_database
from app.schemas.domain import (
    FacilityDirectoryRecord,
    FacilityDirectoryListResponse,
    CoordinateStatus,
    BPJSContractStatus,
    DataMode
)
from app.adapters.directory import MASTER_REGENCIES, MASTER_PROVINCES

router = APIRouter(prefix="/api/directory", tags=["Direktori Fasilitas Kesehatan Nasional"])

@router.get("/facilities", response_model=FacilityDirectoryListResponse)
async def list_facilities(
    q: Optional[str] = Query(None, description="Pencarian teks bebas (nama, kode, nama resmi, alamat)"),
    province: Optional[str] = Query(None, description="Filter provinsi"),
    regency_city: Optional[str] = Query(None, description="Filter kabupaten/kota"),
    hospital_class: Optional[str] = Query(None, description="Filter kelas rumah sakit (A, B, C, D)"),
    facility_type: Optional[str] = Query(None, description="Filter tipe fasilitas"),
    bpjs_only: Optional[bool] = Query(None, description="Hanya fasilitas yang bermitra BPJS Kesehatan"),
    coordinate_status: Optional[str] = Query(None, description="Filter status koordinat (VERIFIED, INVALID, MISSING)"),
    has_coords: Optional[bool] = Query(None, description="Hanya fasilitas dengan koordinat valid untuk render pin peta"),
    min_lng: Optional[float] = Query(None, description="BBox Minimum Longitude"),
    min_lat: Optional[float] = Query(None, description="BBox Minimum Latitude"),
    max_lng: Optional[float] = Query(None, description="BBox Maximum Longitude"),
    max_lat: Optional[float] = Query(None, description="BBox Maximum Latitude"),
    page: int = Query(1, ge=1, description="Nomor halaman (mulai dari 1)"),
    limit: int = Query(20, ge=1, le=100, description="Jumlah data per halaman (maks 100)"),
    include_fixtures: bool = Query(False, description="Sertakan test fixtures pengujian (misal EDGE-*)")
):
    """
    Endpoint pencarian direktori fasilitas kesehatan nasional dengan paginasi server-side,
    filter administratif (provinsi, kab/kota, kelas, bpjs), dan filter geospasial / bounding box.
    Menyertakan status data operasional transparan (LIVE, SIMULATION, UNAVAILABLE).
    Secara default mengecualikan data test fixture EDGE-*.
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Koneksi database belum siap")

    filter_query: Dict[str, Any] = {}
    filters_applied: Dict[str, Any] = {}

    # Default fixture exclusion for clean public / user-facing directory
    inc_fix = include_fixtures.default if hasattr(include_fixtures, "default") else bool(include_fixtures)
    if not inc_fix:
        filter_query["facility_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        filter_query["code"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        filter_query["source_record_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}

    # Text search
    if q and q.strip():
        search_term = q.strip()
        escaped_q = re.escape(search_term)
        regex_pattern = {"$regex": escaped_q, "$options": "i"}
        filter_query["$or"] = [
            {"name": regex_pattern},
            {"official_name": regex_pattern},
            {"code": regex_pattern},
            {"address": regex_pattern},
            {"regency_city": regex_pattern},
            {"province": regex_pattern}
        ]
        filters_applied["q"] = search_term

    # Administrative filters
    if province and province.strip():
        filter_query["province"] = {"$regex": f"^{re.escape(province.strip())}$", "$options": "i"}
        filters_applied["province"] = province.strip()

    if regency_city and regency_city.strip():
        filter_query["regency_city"] = {"$regex": f"^{re.escape(regency_city.strip())}$", "$options": "i"}
        filters_applied["regency_city"] = regency_city.strip()

    if hospital_class and hospital_class.strip():
        c = hospital_class.strip().upper()
        # Handle 'Kelas A' or just 'A'
        clean_c = c.replace("KELAS", "").strip()
        filter_query["hospital_class"] = {"$in": [clean_c, f"Kelas {clean_c}"]}
        filters_applied["hospital_class"] = clean_c

    if facility_type and facility_type.strip():
        filter_query["facility_type"] = {"$regex": re.escape(facility_type.strip()), "$options": "i"}
        filters_applied["facility_type"] = facility_type.strip()

    if bpjs_only:
        filter_query["bpjs_contract_status"] = BPJSContractStatus.VERIFIED.value
        filters_applied["bpjs_only"] = True

    if coordinate_status and coordinate_status.strip():
        filter_query["coordinate_status"] = coordinate_status.strip().upper()
        filters_applied["coordinate_status"] = coordinate_status.strip().upper()

    if has_coords:
        filter_query["coordinate_status"] = CoordinateStatus.VERIFIED.value
        filter_query["location"] = {"$ne": None}
        filters_applied["has_coords"] = True

    # Spatial Bounding Box Filter
    if None not in (min_lng, min_lat, max_lng, max_lat):
        filter_query["location"] = {
            "$geoWithin": {
                "$box": [
                    [float(min_lng), float(min_lat)],
                    [float(max_lng), float(max_lat)]
                ]
            }
        }
        filters_applied["bbox"] = [min_lng, min_lat, max_lng, max_lat]

    # Count total documents
    total_docs = await db.facility_directory.count_documents(filter_query)
    total_pages = math.ceil(total_docs / limit) if total_docs > 0 else 1

    skip_count = (page - 1) * limit
    cursor = db.facility_directory.find(filter_query).sort("name", 1).skip(skip_count).limit(limit)
    raw_facilities = await cursor.to_list(length=limit)

    # Collect facility codes and IDs to enrich with capacity summary
    codes = [f.get("code") for f in raw_facilities if f.get("code")]
    fac_ids = [f.get("facility_id") for f in raw_facilities if f.get("facility_id")]

    # Batch lookup simulation data from existing 'hospitals' collection (Port 8009 / Kudus scope)
    hosp_cursor = db.hospitals.find({"code": {"$in": codes}})
    sim_hospitals = {h["code"]: h async for h in hosp_cursor}

    # Batch lookup any live snapshots from 'capacity_snapshots'
    snap_cursor = db.capacity_snapshots.find({"facility_id": {"$in": fac_ids}})
    snapshots = {s["facility_id"]: s async for s in snap_cursor}

    items: List[FacilityDirectoryRecord] = []
    for f in raw_facilities:
        code = f.get("code")
        fac_id = f.get("facility_id")

        capacity_summary = None
        if code in sim_hospitals:
            sh = sim_hospitals[code]
            bor_val = sh.get("bor") if sh.get("bor") is not None else sh.get("bor_percentage")
            capacity_summary = {
                "data_mode": DataMode.SIMULATION.value,
                "source_system": "SIMULASI_LOKAL_PORT_8009",
                "bor": bor_val,
                "total_beds": sh.get("total_beds"),
                "occupied_beds": sh.get("occupied_beds"),
                "available_beds": (sh.get("total_beds", 0) - sh.get("occupied_beds", 0)) if sh.get("total_beds") is not None else None,
                "services_count": len(sh.get("services", [])),
                "is_safeguard_locked": ((bor_val or 0) >= 85.0),
                "last_observed_at": sh.get("updated_at") or sh.get("last_updated")
            }
        elif fac_id in snapshots:
            sn = snapshots[fac_id]
            capacity_summary = {
                "data_mode": sn.get("data_mode", DataMode.LIVE.value),
                "source_system": sn.get("source_system", "TELEMETRY"),
                "bor": sn.get("bor"),
                "total_beds": sn.get("total_beds"),
                "occupied_beds": sn.get("occupied_beds"),
                "available_beds": (sn.get("total_beds", 0) - sn.get("occupied_beds", 0)) if sn.get("total_beds") is not None else None,
                "last_observed_at": sn.get("observed_at")
            }
        else:
            capacity_summary = {
                "data_mode": DataMode.UNAVAILABLE.value,
                "source_system": "DIREKTORI_STATIS_KEMENKES_BPJS",
                "bor": None,
                "total_beds": None,
                "occupied_beds": None,
                "available_beds": None,
                "note": "Data kapasitas operasional belum tersedia untuk faskes ini"
            }

        # Format record
        f_record = dict(f)
        if "_id" in f_record:
            del f_record["_id"]
        f_record["capacity_summary"] = capacity_summary
        
        try:
            items.append(FacilityDirectoryRecord(**f_record))
        except Exception as err:
            # Fallback parsing
            continue

    return FacilityDirectoryListResponse(
        items=items,
        total=total_docs,
        page=page,
        limit=limit,
        total_pages=total_pages,
        filters_applied=filters_applied,
        provenance_summary={
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "simulation_count": sum(1 for item in items if item.capacity_summary and item.capacity_summary.get("data_mode") == "SIMULATION"),
            "unavailable_count": sum(1 for item in items if item.capacity_summary and item.capacity_summary.get("data_mode") == "UNAVAILABLE")
        }
    )

@router.get("/facilities/{facility_id}")
async def get_facility_detail(facility_id: str):
    """
    Mengambil detail lengkap satu fasilitas kesehatan berdasarkan facility_id atau kode faskes,
    lengkap dengan status operasional terverifikasi, ketersediaan poliklinik, dan snapshot kapasitas.
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Koneksi database belum siap")

    doc = await db.facility_directory.find_one({
        "$or": [{"facility_id": facility_id}, {"code": facility_id}]
    })

    if not doc:
        raise HTTPException(status_code=404, detail=f"Fasilitas kesehatan dengan ID '{facility_id}' tidak ditemukan")

    doc_data = dict(doc)
    if "_id" in doc_data:
        del doc_data["_id"]

    code = doc_data.get("code")
    fid = doc_data.get("facility_id")

    # Services
    services_list = []
    # Check if there are services in facility_services collection
    serv_cursor = db.facility_services.find({"facility_id": fid})
    async for s in serv_cursor:
        services_list.append({
            "service_code": s.get("service_code"),
            "service_name": s.get("service_name"),
            "verification_status": s.get("verification_status", "VERIFIED")
        })

    # If empty, check simulation hospitals
    sim_hosp = await db.hospitals.find_one({"code": code})
    if sim_hosp:
        bor_val = sim_hosp.get("bor") if sim_hosp.get("bor") is not None else sim_hosp.get("bor_percentage")
        capacity_summary = {
            "data_mode": DataMode.SIMULATION.value,
            "source_system": "SIMULASI_LOKAL_PORT_8009",
            "bor": bor_val,
            "total_beds": sim_hosp.get("total_beds"),
            "occupied_beds": sim_hosp.get("occupied_beds"),
            "available_beds": (sim_hosp.get("total_beds", 0) - sim_hosp.get("occupied_beds", 0)),
            "is_safeguard_locked": ((bor_val or 0) >= 85.0),
            "last_observed_at": sim_hosp.get("updated_at") or sim_hosp.get("last_updated")
        }
        if not services_list and "services" in sim_hosp:
            for s in sim_hosp["services"]:
                services_list.append({
                    "service_code": s.get("code"),
                    "service_name": s.get("name"),
                    "quota_total": s.get("quota_total"),
                    "quota_remaining": s.get("quota_remaining"),
                    "verification_status": "VERIFIED"
                })
    else:
        # Check capacity snapshots
        snap = await db.capacity_snapshots.find_one({"facility_id": fid})
        if snap:
            capacity_summary = {
                "data_mode": snap.get("data_mode", DataMode.LIVE.value),
                "source_system": snap.get("source_system", "TELEMETRY"),
                "bor": snap.get("bor"),
                "total_beds": snap.get("total_beds"),
                "occupied_beds": snap.get("occupied_beds"),
                "available_beds": (snap.get("total_beds", 0) - snap.get("occupied_beds", 0)) if snap.get("total_beds") is not None else None,
                "last_observed_at": snap.get("observed_at")
            }
        else:
            capacity_summary = {
                "data_mode": DataMode.UNAVAILABLE.value,
                "source_system": "DIREKTORI_STATIS_KEMENKES_BPJS",
                "bor": None,
                "total_beds": None,
                "occupied_beds": None,
                "available_beds": None,
                "note": "Data kapasitas operasional belum tersedia untuk faskes ini"
            }

    doc_data["capacity_summary"] = capacity_summary
    doc_data["services"] = services_list

    return doc_data

@router.get("/provinces")
async def list_provinces(include_fixtures: bool = Query(False, description="Sertakan test fixtures")):
    """
    Mengambil daftar seluruh provinsi yang memiliki fasilitas kesehatan terdata,
    beserta jumlah fasilitas di masing-masing provinsi.
    Secara default mengecualikan test fixtures.
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Koneksi database belum siap")

    match_stage: Dict[str, Any] = {"province": {"$exists": True, "$ne": ""}}
    inc_fix = include_fixtures.default if hasattr(include_fixtures, "default") else bool(include_fixtures)
    if not inc_fix:
        match_stage["facility_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        match_stage["code"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        match_stage["source_record_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}

    pipeline = [
        {"$match": match_stage},
        {"$group": {"_id": "$province", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]

    cursor = db.facility_directory.aggregate(pipeline)
    results = []
    async for row in cursor:
        results.append({
            "province": row["_id"],
            "facility_count": row["count"]
        })

    return results

@router.get("/regencies")
async def list_regencies(
    province: Optional[str] = Query(None, description="Filter provinsi tertentu"),
    include_fixtures: bool = Query(False, description="Sertakan test fixtures")
):
    """
    Mengambil daftar kabupaten/kota yang memiliki fasilitas kesehatan terdata,
    lengkap dengan jumlah fasilitas, tipe administratif (KOTA/KABUPATEN), dan kode BPS.
    Secara default mengecualikan data test fixture (EDGE-*).
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Koneksi database belum siap")

    match_stage: Dict[str, Any] = {"regency_city": {"$exists": True, "$ne": ""}}
    inc_fix = include_fixtures.default if hasattr(include_fixtures, "default") else bool(include_fixtures)
    if not inc_fix:
        match_stage["facility_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        match_stage["code"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        match_stage["source_record_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}

    if province and province.strip() and province.strip() != "Semua Provinsi":
        match_stage["province"] = {"$regex": f"^{re.escape(province.strip())}$", "$options": "i"}

    pipeline = [
        {"$match": match_stage},
        {"$group": {
            "_id": {"province": "$province", "regency": "$regency_city"},
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id.regency": 1}}
    ]

    cursor = db.facility_directory.aggregate(pipeline)
    results = []
    seen_regencies = set()
    async for row in cursor:
        reg_name = row["_id"]["regency"]
        prov_name = row["_id"]["province"]
        seen_regencies.add(reg_name)
        reg_meta = MASTER_REGENCIES.get(reg_name, {})
        is_sim = (reg_name == "Kabupaten Kudus" or "kudus" in reg_name.lower())
        results.append({
            "name": reg_name,
            "province": prov_name,
            "facility_count": row["count"],
            "type": reg_meta.get("type", "KOTA" if reg_name.startswith("Kota") else "KABUPATEN"),
            "bps_code": reg_meta.get("bps_code", ""),
            "code": reg_meta.get("code", ""),
            "has_active_simulation": is_sim,
            "coverage_status": "CAPACITY_CONNECTED" if is_sim else "CATALOG_ONLY"
        })

    # Ensure Kabupaten Kudus is present if province is Jawa Tengah or not specified
    if (not province or "jawa tengah" in province.lower() or province == "Semua Provinsi") and "Kabupaten Kudus" not in seen_regencies:
        sim_hosp_count = await db.hospitals.count_documents({})
        kudus_meta = MASTER_REGENCIES.get("Kabupaten Kudus", {})
        results.insert(0, {
            "name": "Kabupaten Kudus",
            "province": "Jawa Tengah",
            "facility_count": sim_hosp_count or 4,
            "type": "KABUPATEN",
            "bps_code": kudus_meta.get("bps_code", "3319"),
            "code": kudus_meta.get("code", "3319"),
            "has_active_simulation": True,
            "coverage_status": "CAPACITY_CONNECTED"
        })

    # Sort: active simulation first, then alphabetically by name
    results.sort(key=lambda x: (not x.get("has_active_simulation", False), x.get("name", "")))
    return results

@router.get("/statistics")
async def get_directory_statistics(include_fixtures: bool = Query(False, description="Sertakan test fixtures")):
    """
    Statistik ringkasan direktori fasilitas kesehatan nasional:
    Total faskes, sebaran per kelas, mitra BPJS vs non-mitra, dan status geospasial.
    Secara default mengecualikan test fixtures (EDGE-*).
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Koneksi database belum siap")

    base_filter: Dict[str, Any] = {}
    inc_fix_stats = include_fixtures.default if hasattr(include_fixtures, "default") else bool(include_fixtures)
    if not inc_fix_stats:
        base_filter["facility_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        base_filter["code"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
        base_filter["source_record_id"] = {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}

    total = await db.facility_directory.count_documents(base_filter)
    bpjs_filter = {**base_filter, "bpjs_contract_status": BPJSContractStatus.VERIFIED.value}
    bpjs_count = await db.facility_directory.count_documents(bpjs_filter)
    non_bpjs_count = total - bpjs_count

    verified_coords = await db.facility_directory.count_documents({**base_filter, "coordinate_status": CoordinateStatus.VERIFIED.value})
    missing_coords = await db.facility_directory.count_documents({**base_filter, "coordinate_status": CoordinateStatus.MISSING.value})
    invalid_coords = await db.facility_directory.count_documents({**base_filter, "coordinate_status": CoordinateStatus.INVALID.value})

    # Group by class
    class_pipeline = [
        {"$match": base_filter} if base_filter else {"$match": {}},
        {"$group": {"_id": "$hospital_class", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    class_cursor = db.facility_directory.aggregate(class_pipeline)
    by_class: Dict[str, int] = {}
    async for row in class_cursor:
        c_name = row["_id"] or "Belum Ditetapkan"
        by_class[c_name] = row["count"]

    # Total provinces
    prov_pipeline = [
        {"$match": base_filter} if base_filter else {"$match": {}},
        {"$group": {"_id": "$province"}},
        {"$count": "total_provinces"}
    ]
    prov_res = await db.facility_directory.aggregate(prov_pipeline).to_list(1)
    total_provinces = prov_res[0]["total_provinces"] if prov_res else 0

    return {
        "total_facilities": total,
        "bpjs_verified": bpjs_count,
        "non_bpjs": non_bpjs_count,
        "coordinates": {
            "verified": verified_coords,
            "missing": missing_coords,
            "invalid": invalid_coords
        },
        "by_class": by_class,
        "total_provinces": total_provinces,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
