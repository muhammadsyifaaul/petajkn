from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.schemas.domain import (
    HospitalBase, FKTPBase, RecommendationRequest,
    HospitalRecommendation, CapacityUpdateRequest,
    RegionHierarchyResponse, ServiceCatalogItem, OriginType
)
from app.services.recommendation import generate_hospital_recommendations
from app.adapters.directory import get_directory_adapter
from app.adapters.capacity import get_capacity_adapter

router = APIRouter(prefix="/api/faskes", tags=["Fasilitas Kesehatan & Rekomendasi"])

@router.get("/regions", response_model=RegionHierarchyResponse)
async def get_regions():
    """
    Returns administrative regional hierarchy (Provinces -> Regencies/Cities -> Districts)
    and transparently denotes current prototype simulation scope vs national directory requirements.
    """
    adapter = get_directory_adapter()
    return await adapter.get_regional_hierarchy()

@router.get("/services", response_model=List[ServiceCatalogItem])
async def get_services():
    """Returns official service catalog of clinical referral specialties and competencies."""
    adapter = get_directory_adapter()
    return await adapter.get_service_catalog()

@router.get("/fktp", response_model=List[FKTPBase])
async def list_fktp(
    province: Optional[str] = Query(None, description="Filter provinsi"),
    regency: Optional[str] = Query(None, description="Filter kabupaten/kota"),
    q: Optional[str] = Query(None, description="Pencarian teks (nama, kode, alamat)"),
    patient_lat: Optional[float] = Query(None, description="Koordinat latitude pasien opsional (hanya untuk menghitung jarak fktp terdekat)"),
    patient_lng: Optional[float] = Query(None, description="Koordinat longitude pasien opsional (hanya untuk menghitung jarak fktp terdekat)")
):
    """
    Returns list of FKTP (Puskesmas / Klinik Pratama).
    Optionally filters by region or text query, and computes distance to patient if coordinates given.
    """
    if (patient_lat is not None and patient_lng is None) or (patient_lat is None and patient_lng is not None):
        raise HTTPException(
            status_code=422,
            detail="Parameter patient_lat dan patient_lng harus disediakan berpasangan."
        )
    if patient_lat is not None and patient_lng is not None:
        if not (-11.5 <= patient_lat <= 6.5 and 95.0 <= patient_lng <= 141.0):
            raise HTTPException(
                status_code=422,
                detail=f"Koordinat pasien [{patient_lat}, {patient_lng}] di luar batas wilayah Indonesia (-11.5 s/d 6.5 LU/LS, 95.0 s/d 141.0 BT)."
            )

    adapter = get_directory_adapter()
    return await adapter.list_fktp(
        province=province,
        regency=regency,
        search_query=q,
        patient_lat=patient_lat,
        patient_lng=patient_lng
    )

@router.get("/hospitals", response_model=List[HospitalBase])
async def list_hospitals(
    service_code: Optional[str] = Query(None, description="Filter ketersediaan layanan klinis tertentu"),
    province: Optional[str] = Query(None, description="Filter provinsi"),
    regency: Optional[str] = Query(None, description="Filter kabupaten/kota"),
    q: Optional[str] = Query(None, description="Pencarian nama atau kode RS"),
    include_national: bool = Query(False, description="Sertakan rumah sakit direktori nasional")
):
    """Returns referral hospitals with bed capacity, BOR, and poliklinik quotas."""
    adapter = get_directory_adapter()
    return await adapter.search_candidate_hospitals(
        service_code=service_code,
        province=province,
        regency=regency,
        search_query=q,
        include_national=include_national
    )

@router.post("/recommendations", response_model=List[HospitalRecommendation])
async def get_recommendations_post(req: RecommendationRequest):
    """
    Computes real-time hospital recommendations using Dynamic Weight Score (DWS)
    strictly originating from the referring FKTP and evaluates Safeguard BOR > 85% limits.
    """
    if not req.fktp_code or not req.fktp_code.strip():
        raise HTTPException(
            status_code=400,
            detail="Kode faskes asal (fktp_code) wajib disertakan sebagai titik tolak rute rujukan."
        )
    try:
        recommendations = await generate_hospital_recommendations(req)
        return recommendations
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Terjadi kesalahan saat menghitung rekomendasi: {str(e)}")

@router.get("/recommendations", response_model=List[HospitalRecommendation])
async def get_recommendations_get(
    fktp_code: str = Query(..., description="Kode FKTP perujuk (Wajib - Titik awal rujukan)"),
    service_code: str = Query(..., description="Kode layanan/poli rujukan"),
    urgency_level: str = Query("REGULER", description="Tingkat urgensi klinis (REGULER / PRIORITAS)"),
    max_candidates: int = Query(5, description="Jumlah kandidat maksimal"),
    search_radius_km: Optional[float] = Query(None, description="Radius pencarian maksimal dari FKTP perujuk (opsional)"),
    province: Optional[str] = Query(None, description="Filter provinsi destinasi rujukan"),
    regency: Optional[str] = Query(None, description="Filter kabupaten/kota destinasi rujukan"),
    regency_city: Optional[str] = Query(None, description="Alias untuk filter kabupaten/kota"),
    referral_type: Optional[str] = Query("RAWAT_JALAN", description="Jenis rujukan (RAWAT_JALAN, RAWAT_INAP, GAWAT_DARURAT)"),
    q: Optional[str] = Query(None, description="Pencarian nama atau kode RS"),
    include_national: bool = Query(False, description="Sertakan fasilitas dari direktori nasional"),
    bpjs_status: Optional[str] = Query(None, description="Filter status BPJS (VERIFIED / NOT_VERIFIED)"),
    bpjs_only: Optional[bool] = Query(None, description="Hanya faskes dengan kerjasama BPJS terverifikasi"),
    simulation_mode: bool = Query(False, description="Mode simulasi regional"),
    origin_type: Optional[str] = Query(None, description="Tipe titik awal rujukan"),
    origin_name: Optional[str] = Query(None, description="Nama titik awal simulasi"),
    origin_lat: Optional[float] = Query(None, description="Latitude titik awal simulasi"),
    origin_lng: Optional[float] = Query(None, description="Longitude titik awal simulasi")
):
    """
    Computes real-time hospital recommendations via GET query parameters.
    Origin for routing is strictly the referring FKTP.
    """
    if not fktp_code or not fktp_code.strip():
        raise HTTPException(
            status_code=400,
            detail="Kode faskes asal (fktp_code) wajib disertakan sebagai titik tolak rute rujukan."
        )
    try:
        dest_regency = regency or regency_city
        is_bpjs_only = bpjs_only if bpjs_only is not None else (bpjs_status == "VERIFIED")
        parsed_origin_type = None
        if origin_type:
            try:
                parsed_origin_type = OriginType(origin_type)
            except Exception:
                parsed_origin_type = None

        origin_coords = None
        if origin_lat is not None and origin_lng is not None:
            if not (-11.5 <= origin_lat <= 6.5 and 95.0 <= origin_lng <= 141.0):
                raise HTTPException(
                    status_code=422,
                    detail=f"Koordinat origin [{origin_lat}, {origin_lng}] di luar batas wilayah Indonesia (-11.5 s/d 6.5 LU/LS, 95.0 s/d 141.0 BT)."
                )
            origin_coords = [float(origin_lng), float(origin_lat)]

        req = RecommendationRequest(
            fktp_code=fktp_code,
            service_code=service_code,
            referral_type=referral_type or "RAWAT_JALAN",
            urgency_level=urgency_level,
            max_candidates=max_candidates,
            search_radius_km=search_radius_km,
            province=province,
            regency_city=dest_regency,
            search_query=q,
            include_national=include_national,
            bpjs_only=is_bpjs_only,
            simulation_mode=simulation_mode,
            origin_type=parsed_origin_type,
            origin_name=origin_name,
            origin_coordinates=origin_coords
        )
        recommendations = await generate_hospital_recommendations(req)
        return recommendations
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Terjadi kesalahan saat menghitung rekomendasi: {str(e)}")

@router.put("/capacity")
@router.patch("/capacity")
async def update_capacity(req: CapacityUpdateRequest):
    """Allows hospital officer or capacity manager to update occupied beds or specific poliklinik quota in simulation."""
    try:
        adapter = get_capacity_adapter()
        result = await adapter.update_capacity(req)
        return {"message": "Kapasitas berhasil diperbarui", **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memperbarui kapasitas: {str(e)}")
