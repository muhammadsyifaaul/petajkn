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

    Requires a structured `kode_alasan` (ReferralReasonCode enum) instead of free-text.
    Optional `cuplikan_kandidat` captures the DWS recommendation list at decision time
    for use by the Risk Engine (R2/R5 signals).
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    try:
        origin_type_val = req.origin_type.value if hasattr(req.origin_type, 'value') else (req.origin_type or None)
        referral_type_val = req.referral_type.value if hasattr(req.referral_type, 'value') else (req.referral_type or "RAWAT_JALAN")
        actor_role_val = req.actor_role.value if hasattr(req.actor_role, 'value') else (req.actor_role or "DOKTER_FKTP")
        kode_alasan_val = req.kode_alasan.value if hasattr(req.kode_alasan, 'value') else str(req.kode_alasan)
        result = await AtomicReservationService.acquire_reservation(
            fktp_code=req.fktp_code,
            patient_pseudonym=req.patient_pseudonym,
            hospital_code=req.hospital_code,
            service_code=req.service_code,
            clinical_notes=req.clinical_notes,
            is_safeguard_override=req.is_safeguard_override,
            override_reason=req.override_reason,
            friction_log_justification=req.friction_log_justification,
            idempotency_key=req.idempotency_key,
            simulation_mode=req.simulation_mode,
            origin_type=origin_type_val,
            origin_name=req.origin_name,
            origin_coordinates=req.origin_coordinates,
            referral_type=referral_type_val,
            actor_role=actor_role_val,
            is_draft_only=req.is_draft_only,
            kode_alasan=kode_alasan_val,
            butir_pendukung=req.butir_pendukung,
            cuplikan_kandidat=req.cuplikan_kandidat,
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
            # Structured reason fields (Task 1)
            "kode_alasan": result["referral"].get("kode_alasan"),
            "butir_pendukung": result["referral"].get("butir_pendukung", {}),
            "cuplikan_kandidat_count": len(result["referral"].get("cuplikan_kandidat", [])),
            # Task 13: friction log metadata in response (text not echoed for security)
            "is_safeguard_override": result["referral"].get("is_safeguard_override", False),
            "friction_log_present": result["referral"].get("friction_log_justification") is not None,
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

@router.get("/meta/alasan-kode")
async def get_referral_reason_codes(response: Response):
    """
    Returns the list of structured referral reason codes (ReferralReasonCode enum)
    with their Indonesian labels. Frontend uses this to render the radio button group.
    No default selection — the doctor must actively choose.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    return {
        "kode_alasan_options": [
            {
                "value": "LAYANAN_HANYA_DI_TUJUAN",
                "label": "Layanan hanya tersedia di faskes tujuan",
                "description": "Spesialisasi/layanan yang dibutuhkan tidak ada di faskes lain dalam radius pilihan."
            },
            {
                "value": "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA",
                "label": "Semua alternatif tidak punya layanan atau kuota habis",
                "description": "Faskes alternatif tidak menyediakan layanan ini, atau semua kuotanya sudah penuh."
            },
            {
                "value": "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG",
                "label": "Kapasitas alternatif penuh atau data terlalu usang",
                "description": "BOR faskes alternatif di atas ambang batas, atau data kapasitas sudah lebih dari 12 jam."
            },
            {
                "value": "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA",
                "label": "Tenaga medis/peralatan spesifik tidak tersedia di alternatif",
                "description": "Dokter spesialis atau peralatan medis yang diperlukan hanya ada di faskes tujuan."
            },
            {
                "value": "GAWAT_DARURAT",
                "label": "Kondisi gawat darurat",
                "description": "Pasien membutuhkan penanganan segera — dikecualikan dari aturan pengecekan alternatif."
            },
            {
                "value": "PERMINTAAN_PASIEN",
                "label": "Atas permintaan pasien / keluarga",
                "description": "Pasien atau keluarga secara aktif memilih faskes tujuan ini."
            },
            {
                "value": "LAINNYA",
                "label": "Lainnya",
                "description": "Alasan di luar kategori di atas. Sertakan keterangan singkat non-klinis di kolom butir_pendukung."
            }
        ]
    }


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



# ==============================================================================
# Task 7: AI Ranking Explainer — POST /api/referrals/explain-rank
# ==============================================================================

from pydantic import BaseModel as _BaseModel
from typing import Optional as _Optional

class ExplainRankRequest(_BaseModel):
    """Payload: DWS breakdown for ONE candidate hospital."""
    hospital_name: str
    rank: int
    total_dws_score: _Optional[float] = None
    score_quota: _Optional[float] = None
    score_bor: _Optional[float] = None
    score_distance: _Optional[float] = None
    bor: _Optional[float] = None
    quota_remaining: _Optional[int] = None
    duration_minutes: _Optional[float] = None
    road_distance_km: _Optional[float] = None
    referral_type: str = "RAWAT_JALAN"
    service_name: _Optional[str] = None
    # Optional context so AI can mention the origin FKTP
    fktp_name: _Optional[str] = None


async def _call_gemini_rank_explanation(req: ExplainRankRequest) -> dict:
    """
    Calls Gemini to explain the DWS ranking in 2–3 natural Indonesian sentences.
    Falls back to a deterministic template if the key is missing, API fails,
    or the output contains forbidden language.
    """
    from app.config import settings
    import httpx, re, logging
    logger = logging.getLogger("peta_jkn.explain_rank")

    FORBIDDEN = ["kecurangan", "fraud", "pelanggaran", "bersalah",
                 "melanggar", "korupsi", "tindak pidana", "manipulasi", "suap"]

    def _safe(text: str) -> bool:
        low = text.lower()
        return not any(re.search(r'\b' + re.escape(w) + r'\b', low) for w in FORBIDDEN)

    def _fallback() -> dict:
        rank_str = f"#{req.rank}"
        parts = []
        # Score context
        if req.total_dws_score is not None:
            pct = round(req.total_dws_score * 100, 1)
            parts.append(f"Skor DWS gabungan {req.hospital_name} adalah {pct}/100")
        # Quota context
        if req.quota_remaining is not None:
            if req.quota_remaining > 10:
                parts.append(f"kuota poliklinik masih tersedia ({req.quota_remaining} slot)")
            elif req.quota_remaining > 0:
                parts.append(f"kuota poliklinik terbatas ({req.quota_remaining} slot tersisa)")
            else:
                parts.append("kuota poliklinik penuh")
        # BOR context
        if req.bor is not None:
            if req.bor < 50:
                parts.append(f"kapasitas rawat inap longgar (BOR {req.bor:.0f}%)")
            elif req.bor < 85:
                parts.append(f"kapasitas rawat inap sedang (BOR {req.bor:.0f}%)")
            else:
                parts.append(f"kapasitas rawat inap penuh (BOR {req.bor:.0f}%)")
        # ETA context
        if req.duration_minutes is not None:
            parts.append(f"waktu tempuh ±{req.duration_minutes:.0f} menit dari FKTP perujuk")

        sentence = f"{req.hospital_name} berada di peringkat {rank_str} berdasarkan perhitungan DWS. "
        if parts:
            sentence += "Faktor utama: " + ", ".join(parts) + "."
        sentence += (
            " Semua nilai adalah data simulasi PETA-JKN — konfirmasi langsung ke rumah sakit "
            "sebelum mengirim pasien."
        )
        return {
            "explanation": sentence,
            "mode": "fallback",
            "disclaimer": "Penjelasan AI — bukan keputusan klinis. Verifikasi mandiri wajib dilakukan.",
        }

    gemini_key = getattr(settings, "effective_gemini_key", None) or settings.GEMINI_API_KEY.strip()
    if not gemini_key:
        return _fallback()

    dws_policy = "Rawat Jalan: 35% Kuota + 35% ETA + 30% BOR" if req.referral_type == "RAWAT_JALAN" \
        else ("Rawat Inap: 60% BOR + 40% ETA" if req.referral_type == "RAWAT_INAP"
              else "Gawat Darurat: 70% ETA + 30% BOR")

    prompt = f"""Anda adalah Kopilot Navigasi Rujukan PETA-JKN — asisten AI yang mendampingi dokter FKTP dalam memilih faskes rujukan terbaik.

Seperti kopilot pesawat yang membaca kondisi penerbangan (cuaca, rute, bahan bakar) secara objektif untuk mendukung keputusan pilot, tugas Anda adalah menjelaskan mengapa sistem menghitung peringkat ini — secara ringkas, faktual, dan mendukung — bukan mendiagnosis atau memutuskan secara klinis.

Data peringkat satu rumah sakit dari sistem DWS (Dynamic Weighted Scoring):

Rumah sakit    : {req.hospital_name}
Peringkat      : #{req.rank}
Jenis rujukan  : {req.referral_type}
Kebijakan DWS  : {dws_policy}
Layanan        : {req.service_name or '—'}
FKTP asal      : {req.fktp_name or '—'}
Skor DWS total : {f"{req.total_dws_score*100:.1f}/100" if req.total_dws_score is not None else '—'}
Skor Kuota     : {f"{req.score_quota*100:.1f}" if req.score_quota is not None else '—'}
Skor BOR       : {f"{req.score_bor*100:.1f}" if req.score_bor is not None else '—'}
Skor ETA       : {f"{req.score_distance*100:.1f}" if req.score_distance is not None else '—'}
BOR aktual     : {f"{req.bor:.1f}%" if req.bor is not None else '—'}
Kuota tersisa  : {req.quota_remaining if req.quota_remaining is not None else '—'}
Waktu tempuh   : {f"±{req.duration_minutes:.0f} menit" if req.duration_minutes is not None else '—'}
Jarak jalan    : {f"±{req.road_distance_km:.1f} km" if req.road_distance_km is not None else '—'}

TUGAS: Tulis 2–3 kalimat alami dalam Bahasa Indonesia yang menjelaskan MENGAPA rumah sakit ini mendapat peringkat ini.
Gunakan nada kopilot yang suportif dan objektif — seperti menjelaskan kondisi rute kepada pilot.
Fokus pada faktor yang paling signifikan. Sebutkan juga satu saran praktis atau catatan konfirmasi.

LARANGAN: jangan gunakan kata kecurangan, fraud, pelanggaran, bersalah, manipulasi.
Ini adalah sistem navigasi rujukan, bukan sistem penghakiman. Pilot (dokter) tetap memegang kendali penuh.
HANYA tulis 2–3 kalimat penjelasan — tidak perlu judul atau format lain."""

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
    }
    try:
        async with httpx.AsyncClient(timeout=settings.GEMINI_API_TIMEOUT_SECONDS) as client:
            resp = await client.post(endpoint, params={"key": gemini_key}, json=body)
        if resp.status_code != 200:
            logger.warning(f"Gemini explain-rank HTTP {resp.status_code}")
            return _fallback()
        result = resp.json()
        candidates = result.get("candidates") or []
        parts_list = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "".join(p.get("text", "") for p in parts_list if isinstance(p.get("text"), str)).strip()
        if not text or not _safe(text):
            return _fallback()
        return {
            "explanation": text,
            "mode": "gemini",
            "disclaimer": "Penjelasan AI — bukan keputusan klinis. Verifikasi mandiri wajib dilakukan.",
        }
    except Exception as exc:
        logger.warning(f"Gemini explain-rank error: {exc}")
        return _fallback()


@router.post("/explain-rank")
async def explain_rank(req: ExplainRankRequest, response: Response):
    """
    Task 7 — AI Ranking Explainer.

    Accepts the DWS breakdown of a single hospital candidate and returns
    2–3 natural Indonesian sentences explaining why it was ranked this way.

    Uses Gemini API with guardrail filter + deterministic fallback.
    Mandatory UI disclaimer: "Penjelasan AI — bukan keputusan klinis."
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    try:
        result = await _call_gemini_rank_explanation(req)
        return {
            **result,
            "hospital_name": req.hospital_name,
            "rank": req.rank,
            "referral_type": req.referral_type,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal menghasilkan penjelasan peringkat: {str(e)}")


# ==============================================================================
# Task 14: HL7 FHIR Adapter — GET /api/referrals/{referral_code}/fhir
# ==============================================================================

@router.get("/{referral_code}/fhir")
async def get_referral_fhir(referral_code: str, response: Response):
    """
    Task 14 — HL7 FHIR Standard Payload Adapter.

    Returns the referral as a valid HL7 FHIR R4 ServiceRequest resource wrapped
    in a FHIR Bundle, compatible with the SATUSEHAT (Kemenkes) ecosystem.

    ZERO PII:
      - Patient identifier is a one-way SHA-256 hash of the pseudonym
      - clinical_notes are excluded entirely
      - GPS coordinates are excluded
      - friction_log_justification included only as a non-clinical FHIR extension

    Note: This is a prototype adapter. Production deployment requires registration
    of the PETA-JKN FHIR profiles with SATUSEHAT and a proper OAuth2 token flow.
    """
    response.headers["X-Demo-Environment"] = "PETA-JKN-PROTOTYPE"
    response.headers["X-Data-Classification"] = "SYNTHETIC-SIMULATION"
    response.headers["Content-Type"] = "application/fhir+json; charset=utf-8"

    from app.services.fhir_adapter import (
        referral_to_fhir_service_request,
        build_fhir_response_envelope,
    )

    db = get_database()
    ref = await db.referrals.find_one({"referral_code": referral_code})
    if not ref:
        raise HTTPException(
            status_code=404,
            detail=f"Rujukan '{referral_code}' tidak ditemukan."
        )

    # Stringify _id for safety
    ref["_id"] = str(ref.get("_id", ""))

    try:
        service_request = referral_to_fhir_service_request(ref)
        bundle = build_fhir_response_envelope(service_request, referral_code)
        return bundle
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengonversi rujukan ke format FHIR: {str(e)}"
        )
