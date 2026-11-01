"""
risk_dashboard.py
=================
PETA-JKN Risk Dashboard API Router — Task 3 + Task 10

Exposes aggregated risk signal data for BPJS verifiers.
All responses carry mandatory data classification headers.

Endpoints:
  GET  /api/risk/dashboard          — Full aggregated dashboard payload (includes A1 signals)
  GET  /api/risk/signals            — Paginated list of individual signals
  GET  /api/risk/fktp/{fktp_code}   — Per-FKTP signal detail
  GET  /api/risk/meta               — Engine metadata / threshold documentation
  POST /api/risk/summarize          — Task 10: LLM summarizer for any signal (R1/R2/R3/R5/A1)
  GET  /api/risk/a1-signals         — All A1 anomaly signals from DB

GUARDRAILS:
  - Small-cell hiding enforced in the engine layer (count ≤ 5 suppressed)
  - No PII — only pseudonyms and codes
  - No fraud language — severity uses "perlu_ditinjau" / "informasi" only
  - DATA SINTETIS watermark on every response
"""

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.database import get_database
from app.services.risk_engine import (
    compute_dashboard_summary,
    STALE_DATA_THRESHOLD_MINUTES,
    R3_CONCENTRATION_ABSOLUTE_THRESHOLD,
    R2_DWS_GAP_THRESHOLD,
    SMALL_CELL_HIDE_THRESHOLD,
    KNOWN_HOSPITAL_SERVICES,
)
from app.services.llm_summarizer import summarize_signal, _MANDATORY_DISCLAIMER

router = APIRouter(prefix="/api/risk", tags=["Dashboard Sinyal Risiko Verifikator"])

_DATA_HEADERS = {
    "X-Demo-Environment": "PETA-JKN-PROTOTYPE",
    "X-Data-Classification": "DATA-SINTETIS-BUKAN-DATA-JKN-NYATA",
}


def _apply_headers(response: Response) -> None:
    for k, v in _DATA_HEADERS.items():
        response.headers[k] = v


# ---------------------------------------------------------------------------
# GET /api/risk/dashboard
# ---------------------------------------------------------------------------

@router.get("/dashboard")
async def get_risk_dashboard(
    response: Response,
    stale_threshold_minutes: float = Query(
        default=STALE_DATA_THRESHOLD_MINUTES,
        description="Ambang batas usia data kapasitas (menit) untuk sinyal R5. Default: 720 menit (12 jam)."
    ),
    cache_bust: Optional[str] = Query(
        default=None,
        description="Opsional: nilai acak untuk memaksa kalkulasi ulang (lewati cache browser)."
    ),
):
    """
    Menghitung dan mengembalikan ringkasan dashboard sinyal risiko lengkap.

    Meliputi:
    - KPI cards (total rujukan dianalisis, sinyal perlu_ditinjau, sinyal informasi)
    - Tabel per-FKTP dengan jumlah sinyal (small-cell hiding diterapkan)
    - Rincian distribusi jenis sinyal (R1, R2, R3, R5)
    - Panel kualitas data (cakupan snapshot, alasan terstruktur, data usang)
    - 50 sinyal individual terbaru

    ⚠️ DATA SINTETIS — Bukan data peserta JKN nyata.
    Khusus untuk verifikator BPJS dalam konteks prototipe Healthkathon 2026.
    """
    _apply_headers(response)
    try:
        db = get_database()
        summary = await compute_dashboard_summary(
            db=db,
            stale_threshold_minutes=stale_threshold_minutes,
            hospital_catalog=KNOWN_HOSPITAL_SERVICES,
        )
        return summary
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal menghitung ringkasan dashboard risiko: {str(e)}"
        )


# ---------------------------------------------------------------------------
# GET /api/risk/signals
# ---------------------------------------------------------------------------

@router.get("/signals")
async def get_risk_signals(
    response: Response,
    signal_code: Optional[str] = Query(
        default=None,
        description="Filter berdasar kode sinyal: R1, R2, R3, atau R5."
    ),
    severity: Optional[str] = Query(
        default=None,
        description="Filter berdasar tingkat keparahan: 'perlu_ditinjau' atau 'informasi'."
    ),
    fktp_code: Optional[str] = Query(
        default=None,
        description="Filter berdasar kode FKTP perujuk."
    ),
    limit: int = Query(
        default=100,
        le=500,
        description="Jumlah maksimum sinyal yang dikembalikan (maks. 500)."
    ),
    stale_threshold_minutes: float = Query(
        default=STALE_DATA_THRESHOLD_MINUTES,
        description="Ambang batas usia data untuk sinyal R5 (menit)."
    ),
):
    """
    Mengembalikan daftar sinyal risiko individual yang telah difilter.

    Gunakan endpoint ini untuk tabel detail atau ekspor analitik.
    Small-cell hiding **tidak** diterapkan pada endpoint sinyal individual
    karena tidak ada informasi agregat FKTP di sini.
    """
    _apply_headers(response)
    try:
        db = get_database()
        summary = await compute_dashboard_summary(
            db=db,
            stale_threshold_minutes=stale_threshold_minutes,
            hospital_catalog=KNOWN_HOSPITAL_SERVICES,
        )
        signals = summary.get("recent_signals", [])

        # Apply filters
        if signal_code:
            signals = [s for s in signals if s.get("signal_code") == signal_code.upper()]
        if severity:
            signals = [s for s in signals if s.get("severity") == severity.lower()]
        if fktp_code:
            signals = [s for s in signals if s.get("fktp_code") == fktp_code]

        return {
            "total": len(signals),
            "limit": limit,
            "filters_applied": {
                "signal_code": signal_code,
                "severity": severity,
                "fktp_code": fktp_code,
            },
            "signals": signals[:limit],
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengambil daftar sinyal risiko: {str(e)}"
        )


# ---------------------------------------------------------------------------
# GET /api/risk/fktp/{fktp_code}
# ---------------------------------------------------------------------------

@router.get("/fktp/{fktp_code}")
async def get_fktp_signal_detail(
    fktp_code: str,
    response: Response,
    stale_threshold_minutes: float = Query(
        default=STALE_DATA_THRESHOLD_MINUTES,
        description="Ambang batas usia data untuk sinyal R5 (menit)."
    ),
):
    """
    Mengembalikan detail sinyal dan distribusi kode alasan untuk satu FKTP.

    Berguna untuk tampilan modal detail saat verifikator mengklik baris FKTP
    di tabel dashboard.
    """
    _apply_headers(response)
    try:
        db = get_database()
        summary = await compute_dashboard_summary(
            db=db,
            stale_threshold_minutes=stale_threshold_minutes,
            hospital_catalog=KNOWN_HOSPITAL_SERVICES,
        )

        fktp_row = next(
            (r for r in summary.get("fktp_signal_rows", []) if r["fktp_code"] == fktp_code),
            None,
        )
        if fktp_row is None:
            # May be hidden by small-cell rule
            raise HTTPException(
                status_code=404,
                detail=(
                    f"FKTP '{fktp_code}' tidak ditemukan dalam data yang ditampilkan. "
                    f"Kemungkinan disembunyikan karena jumlah rujukan ≤ {SMALL_CELL_HIDE_THRESHOLD} "
                    "(Small Cell Hiding aktif untuk menjaga anonimitas)."
                ),
            )

        # Attach signals specific to this FKTP from the recent_signals pool
        fktp_signals = [
            s for s in summary.get("recent_signals", [])
            if s.get("fktp_code") == fktp_code
        ]

        return {
            "fktp_code": fktp_code,
            "fktp_name": fktp_row.get("fktp_name"),
            "summary": fktp_row,
            "signals": fktp_signals,
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengambil detail FKTP '{fktp_code}': {str(e)}"
        )


# ---------------------------------------------------------------------------
# GET /api/risk/meta
# ---------------------------------------------------------------------------

@router.get("/meta")
async def get_risk_engine_meta(response: Response):
    """
    Mengembalikan dokumentasi teknis Risk Signal Engine:
    kode sinyal, deskripsi, ambang batas, dan catatan metodologi.

    Berguna untuk panel tooltip / info di dashboard verifikator.
    """
    _apply_headers(response)
    return {
        "engine_version": "RISK-ENGINE-2026-V1",
        "methodology_note": (
            "Seluruh sinyal dihasilkan oleh aturan deterministik matematis. "
            "BUKAN model machine learning. Model statistik (IsolationForest) tersedia "
            "di Task 9 sebagai lapisan tambahan, bukan pengganti."
        ),
        "signal_catalogue": [
            {
                "code": "R1",
                "name": "Ketidaksesuaian Layanan",
                "severity": "perlu_ditinjau",
                "description": (
                    "Faskes tujuan yang dipilih kemungkinan tidak menyediakan layanan "
                    "yang diminta pasien. Kecualian: GAWAT_DARURAT."
                ),
                "threshold": "Layanan tidak ada dalam katalog faskes tujuan.",
            },
            {
                "code": "R2",
                "name": "Alternatif Lebih Baik Dilewati",
                "severity": "perlu_ditinjau",
                "description": (
                    "Terdapat faskes dengan skor DWS lebih tinggi dan data lebih segar "
                    "yang tidak dipilih. Kecualian: GAWAT_DARURAT dan alasan klinis "
                    "(LAYANAN_HANYA_DI_TUJUAN, TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA)."
                ),
                "threshold": f"Gap skor DWS ≥ {R2_DWS_GAP_THRESHOLD} dan data ≤ {120} menit.",
            },
            {
                "code": "R3",
                "name": "Konsentrasi Rujukan Abnormal",
                "severity": "perlu_ditinjau",
                "description": (
                    "Pangsa rujukan dari satu FKTP ke satu FKRTL melebihi ambang batas "
                    "dibanding pola rekan sejawat. Hanya aktif bila FKTP memiliki "
                    f"≥ 10 rujukan total."
                ),
                "threshold": f"Pangsa rujukan > {R3_CONCENTRATION_ABSOLUTE_THRESHOLD*100:.0f}%.",
            },
            {
                "code": "R5",
                "name": "Keputusan Berdasar Data Usang",
                "severity": "informasi",
                "description": (
                    "Seluruh snapshot kandidat faskes pada saat keputusan dibuat "
                    "berusia lebih dari ambang batas. Ini adalah sinyal informasi, "
                    "bukan indikasi masalah klinis."
                ),
                "threshold": f"Semua data_age_minutes > {STALE_DATA_THRESHOLD_MINUTES} menit.",
            },
        ],
        "small_cell_hiding": {
            "active": True,
            "threshold": SMALL_CELL_HIDE_THRESHOLD,
            "description": (
                f"Baris FKTP dengan total rujukan ≤ {SMALL_CELL_HIDE_THRESHOLD} "
                "disembunyikan dari tabel dashboard untuk menjaga anonimitas, "
                "bahkan pada data sintetis (arsitektur siap data nyata)."
            ),
        },
        "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
    }


# ---------------------------------------------------------------------------
# POST /api/risk/summarize  (Task 10 — LLM Summarizer)
# ---------------------------------------------------------------------------

class SummarizeRequest(BaseModel):
    signal: Dict[str, Any]


@router.post("/summarize")
async def summarize_risk_signal(req: SummarizeRequest, response: Response):
    """
    Memanggil AI Verifier Summarizer (Gemini LLM) untuk menghasilkan:
    - Ringkasan faktual 2–3 kalimat dalam Bahasa Indonesia
    - 2–3 pertanyaan klarifikasi untuk verifikator

    Berlaku untuk semua jenis sinyal: R1, R2, R3, R5, dan A1.

    Jika API Gemini tidak tersedia atau output gagal melewati filter guardrail,
    sistem secara otomatis menggunakan ringkasan berbasis template deterministik.

    Label wajib UI: "Ringkasan AI, perlu diverifikasi peninjau manusia"

    ⚠️ DATA SINTETIS — hanya untuk demonstrasi prototipe Healthkathon 2026.
    """
    _apply_headers(response)
    try:
        result = await summarize_signal(req.signal)
        return {
            **result,
            "disclaimer": _MANDATORY_DISCLAIMER,
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal menghasilkan ringkasan sinyal: {str(e)}"
        )


# ---------------------------------------------------------------------------
# GET /api/risk/a1-signals  (Task 9 — IsolationForest A1 signals from DB)
# ---------------------------------------------------------------------------

@router.get("/a1-signals")
async def get_a1_signals(
    response: Response,
    fktp_code: Optional[str] = Query(
        default=None,
        description="Filter berdasar kode FKTP."
    ),
    limit: int = Query(
        default=100,
        le=500,
        description="Jumlah maksimum A1 sinyal yang dikembalikan."
    ),
):
    """
    Mengembalikan sinyal A1 (anomali IsolationForest) yang tersimpan di database.

    Sinyal ini dihasilkan oleh script `scripts/train_anomaly.py`.
    Jalankan script tersebut terlebih dahulu untuk mengisi data.

    Label wajib UI: "Model statistik, bukan keputusan"
    """
    _apply_headers(response)
    try:
        db = get_database()
        query: Dict[str, Any] = {"signal_code": "A1"}
        if fktp_code:
            query["fktp_code"] = fktp_code

        cursor = db.risk_signals_a1.find(query, {"_id": 0}).sort("evidence.anomaly_score", 1).limit(limit)
        signals = await cursor.to_list(length=limit)

        return {
            "total": len(signals),
            "model_label": "Model statistik, bukan keputusan",
            "methodology_note": (
                "Sinyal A1 dihasilkan oleh model IsolationForest (scikit-learn) yang dilatih "
                "secara tidak terawasi (unsupervised) pada data agregat per pasangan FKTP-FKRTL. "
                "Ini adalah sinyal statistik, bukan keputusan tentang niat atau kesalahan. "
                "Setiap temuan memerlukan verifikasi kontekstual oleh peninjau manusia."
            ),
            "signals": signals,
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengambil sinyal A1: {str(e)}"
        )


# ---------------------------------------------------------------------------
# GET /api/risk/dashboard — override to also include A1 signal count
# (We patch the existing dashboard response via a thin wrapper)
# ---------------------------------------------------------------------------

@router.get("/dashboard/a1-summary")
async def get_dashboard_a1_summary(response: Response):
    """
    Ringkasan cepat jumlah sinyal A1 dari DB untuk KPI card dashboard.
    Dipanggil oleh frontend secara terpisah agar dashboard utama tetap cepat.
    """
    _apply_headers(response)
    try:
        db = get_database()
        total_a1 = await db.risk_signals_a1.count_documents({"signal_code": "A1"})
        fktp_with_a1 = len(await db.risk_signals_a1.distinct("fktp_code", {"signal_code": "A1"}))
        return {
            "total_a1_signals": total_a1,
            "fktp_with_a1": fktp_with_a1,
            "model_label": "Model statistik, bukan keputusan",
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal mengambil ringkasan A1: {str(e)}")


# ==============================================================================
# Task 11: Natural Language Search — POST /api/risk/dashboard/nlp-query
# ==============================================================================

import re as _re
import json as _json
import logging as _logging

_nlp_logger = _logging.getLogger("peta_jkn.nlp_query")

# Strict schema: the ONLY keys Gemini is allowed to return
_ALLOWED_FILTER_KEYS = {
    "signal_code",    # one of: R1, R2, R3, R5, A1
    "province",       # province name string
    "fktp_code",      # FKTP code string
    "fktp_name",      # FKTP name substring
    "severity",       # "perlu_ditinjau" | "informasi"
    "hospital_code",  # FKRTL code string
}

_VALID_SIGNAL_CODES = {"R1", "R2", "R3", "R5", "A1"}
_VALID_SEVERITIES   = {"perlu_ditinjau", "informasi"}

# Patterns that indicate PII in the query — reject immediately
_PII_PATTERNS = [
    r"\d{16}",                        # NIK (16 digits)
    r"\b\d{13}\b",                    # BPJS number pattern
    r"(?i)\b(nik|ktp|bpjs)\s*:?\s*\d",
    r"(?i)\b(nama\s+pasien|patient\s+name)\b",
    r"(?i)\b(tanggal\s+lahir|date\s+of\s+birth|dob)\b",
]
_SQL_PATTERNS = [
    r"(?i)\b(select|insert|update|delete|drop|create|alter|exec|union|where|from)\b",
]


def _contains_pii_or_sql(text: str) -> bool:
    for p in _PII_PATTERNS + _SQL_PATTERNS:
        if _re.search(p, text):
            return True
    return False


def _validate_filter_dict(raw: dict) -> dict:
    """
    Strips any keys not in _ALLOWED_FILTER_KEYS, normalises values,
    and raises ValueError if any value looks like SQL or is clearly invalid.
    """
    clean = {}
    for k, v in raw.items():
        if k not in _ALLOWED_FILTER_KEYS:
            continue
        if not isinstance(v, str):
            v = str(v)
        if _contains_pii_or_sql(v):
            raise ValueError(f"Nilai filter mengandung pola tidak diizinkan untuk kunci '{k}'.")
        v = v.strip()
        if not v:
            continue
        # Type-specific validation
        if k == "signal_code" and v.upper() not in _VALID_SIGNAL_CODES:
            continue   # silently drop unknown codes
        if k == "signal_code":
            v = v.upper()
        if k == "severity" and v.lower() not in _VALID_SEVERITIES:
            continue
        if k == "severity":
            v = v.lower()
        clean[k] = v
    return clean


def _fallback_parse(query: str) -> dict:
    """
    Deterministic regex fallback if Gemini is unavailable.
    Extracts signal_code and province from the query text.
    """
    filters: dict = {}
    # Signal code
    m = _re.search(r'\b(R1|R2|R3|R5|A1)\b', query, _re.IGNORECASE)
    if m:
        filters["signal_code"] = m.group(1).upper()
    # Severity keywords
    if _re.search(r'(?i)\b(perlu.ditinjau|needs?\s+review)\b', query):
        filters["severity"] = "perlu_ditinjau"
    elif _re.search(r'(?i)\b(informasi|info)\b', query):
        filters["severity"] = "informasi"
    return filters


async def _call_gemini_nlp_parse(query: str) -> dict:
    """
    Translates a natural-language dashboard query into a structured JSON filter dict.
    Returns only keys from _ALLOWED_FILTER_KEYS.
    NEVER generates SQL.
    """
    from app.config import settings
    import httpx

    gemini_key = getattr(settings, "effective_gemini_key", None) or settings.GEMINI_API_KEY.strip()
    if not gemini_key:
        _nlp_logger.info("No Gemini key — NLP fallback.")
        return _fallback_parse(query)

    allowed_json = (
        '{"signal_code":"R1|R2|R3|R5|A1",'
        '"province":"nama provinsi",'
        '"fktp_code":"kode FKTP",'
        '"fktp_name":"nama FKTP",'
        '"severity":"perlu_ditinjau|informasi",'
        '"hospital_code":"kode FKRTL"}'
    )

    prompt = f"""Anda adalah parser filter untuk dashboard risiko rujukan PETA-JKN.

Pengguna mengetik kueri pencarian bahasa alami berikut:
"{query}"

TUGAS: Ekstrak filter yang relevan dan kembalikan HANYA sebagai objek JSON valid.
Hanya gunakan kunci yang ada dalam skema berikut — abaikan informasi lain:
{allowed_json}

ATURAN KERAS:
1. HANYA keluarkan JSON objek — tidak ada teks lain, tidak ada markdown, tidak ada penjelasan.
2. JANGAN menghasilkan SQL, XPath, kode program, atau query database apapun.
3. Jika tidak ada filter yang cocok, kembalikan: {{}}
4. signal_code HARUS salah satu dari: R1, R2, R3, R5, A1
5. severity HARUS salah satu dari: perlu_ditinjau, informasi
6. Jika ada nama atau identitas pasien dalam kueri, kembalikan: {{"error": "pii_detected"}}

Contoh:
Kueri: "Tampilkan sinyal R3 di Jawa Tengah"
Jawaban: {{"signal_code": "R3", "province": "Jawa Tengah"}}

Kueri: "sinyal yang perlu ditinjau dari puskesmas wergu wetan"
Jawaban: {{"severity": "perlu_ditinjau", "fktp_name": "Wergu Wetan"}}

JSON:"""

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 120},
    }
    try:
        async with httpx.AsyncClient(timeout=settings.GEMINI_API_TIMEOUT_SECONDS) as client:
            resp = await client.post(endpoint, params={"key": gemini_key}, json=body)
        if resp.status_code != 200:
            _nlp_logger.warning(f"Gemini NLP HTTP {resp.status_code}")
            return _fallback_parse(query)

        result = resp.json()
        parts_list = (result.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        raw_text = "".join(p.get("text", "") for p in parts_list).strip()

        # Extract JSON from response (may contain surrounding text)
        json_match = _re.search(r'\{.*\}', raw_text, _re.DOTALL)
        if not json_match:
            return _fallback_parse(query)

        parsed = _json.loads(json_match.group())

        # Guard: if Gemini detected PII
        if parsed.get("error") == "pii_detected":
            raise ValueError("Kueri mengandung informasi yang tidak diizinkan (kemungkinan data identitas).")

        return parsed

    except ValueError:
        raise
    except Exception as exc:
        _nlp_logger.warning(f"Gemini NLP error: {exc}")
        return _fallback_parse(query)


class NlpQueryRequest(BaseModel):
    query: str


@router.post("/dashboard/nlp-query")
async def nlp_dashboard_query(req: NlpQueryRequest, response: Response):
    """
    Task 11 — Natural Language Dashboard Search.

    Translates a natural-language query (e.g. "Tampilkan sinyal R3 di Jawa Tengah")
    into a structured JSON filter object using Gemini LLM.

    Guardrails:
    - Input validated for PII patterns (NIK, BPJS numbers, patient names)
    - Input validated for SQL injection patterns
    - LLM output validated against strict schema (only 6 allowed keys)
    - Deterministic regex fallback if Gemini is unavailable
    - LLM NEVER generates SQL — output is always a JSON filter dict

    The returned `filters` dict should be applied client-side to the dashboard table.
    """
    _apply_headers(response)

    query = (req.query or "").strip()
    if not query:
        raise HTTPException(status_code=422, detail="Kueri tidak boleh kosong.")
    if len(query) > 300:
        raise HTTPException(status_code=422, detail="Kueri terlalu panjang (maks. 300 karakter).")

    # Input guardrail — reject PII or SQL before calling LLM
    if _contains_pii_or_sql(query):
        raise HTTPException(
            status_code=422,
            detail=(
                "Kueri ditolak: mengandung pola yang tidak diizinkan "
                "(identitas pasien, nomor NIK/BPJS, atau karakter query database). "
                "Gunakan nama faskes, kode sinyal (R1-R5/A1), atau nama wilayah."
            ),
        )

    try:
        raw_filters = await _call_gemini_nlp_parse(query)
        clean_filters = _validate_filter_dict(raw_filters)

        # Build human-readable chip labels for the UI
        chip_labels = []
        for k, v in clean_filters.items():
            label_map = {
                "signal_code": f"Sinyal: {v}",
                "province": f"Provinsi: {v}",
                "fktp_code": f"Kode FKTP: {v}",
                "fktp_name": f"FKTP: {v}",
                "severity": f"Tingkat: {'Perlu Ditinjau' if v == 'perlu_ditinjau' else 'Informasi'}",
                "hospital_code": f"RS: {v}",
            }
            chip_labels.append({"key": k, "value": v, "label": label_map.get(k, f"{k}: {v}")})

        return {
            "original_query": query,
            "filters": clean_filters,
            "chips": chip_labels,
            "mode": "gemini" if clean_filters else "fallback",
            "filter_count": len(clean_filters),
            "note": (
                "Filter ini dihasilkan oleh LLM dan harus diverifikasi pengguna. "
                "Tidak ada data pasien yang diproses."
                if clean_filters else
                "Tidak ada filter yang dapat diekstrak dari kueri ini. "
                "Coba gunakan kata kunci seperti nama sinyal (R1-R5), nama wilayah, atau nama FKTP."
            ),
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memproses kueri pencarian: {str(e)}")


# ==============================================================================
# Task 15: Friction Log Audit Dashboard — GET /api/risk/dashboard/friction-logs
# ==============================================================================

@router.get("/dashboard/friction-logs")
async def get_friction_log_audit(
    response: Response,
    min_override_count: int = Query(
        default=1,
        description="Minimum jumlah safeguard override untuk ditampilkan (default: 1)."
    ),
):
    """
    Task 15 — Friction Log Audit Dashboard untuk Verifikator BPJS.

    Mengagregasi seberapa sering setiap FKTP melewati safeguard overcapacity/kuota
    menggunakan Friction Log. Berguna sebagai sistem peringatan dini (early warning)
    bagi verifikator.

    Small Cell Hiding diterapkan: baris FKTP dengan total rujukan ≤ 5 disembunyikan.

    GUARDRAILS:
    - Tidak ada PII — hanya kode FKTP, nama FKTP, dan angka agregat
    - Tidak ada bahasa menuduh — hanya statistik netral
    - friction_log_justification teks TIDAK dikembalikan (hanya hitungan)
    """
    _apply_headers(response)
    try:
        db = get_database()

        # Aggregation pipeline
        pipeline = [
            # Stage 1: hanya referral yang memiliki is_safeguard_override tercatat
            {
                "$group": {
                    "_id": "$fktp_code",
                    "fktp_name": {"$first": "$fktp_name"},
                    "origin_name": {"$first": "$origin_name"},
                    "total_referrals": {"$sum": 1},
                    "override_count": {
                        "$sum": {
                            "$cond": [{"$eq": ["$is_safeguard_override", True]}, 1, 0]
                        }
                    },
                    "friction_log_present_count": {
                        "$sum": {
                            "$cond": [
                                {"$and": [
                                    {"$eq": ["$is_safeguard_override", True]},
                                    {"$ne": ["$friction_log_justification", None]},
                                    {"$ne": ["$friction_log_justification", ""]},
                                ]},
                                1, 0
                            ]
                        }
                    },
                    # Track which hospitals were overridden (for audit transparency)
                    "overridden_hospitals": {
                        "$addToSet": {
                            "$cond": [
                                {"$eq": ["$is_safeguard_override", True]},
                                "$hospital_code",
                                "$$REMOVE"
                            ]
                        }
                    },
                }
            },
            # Stage 2: compute override percentage
            {
                "$addFields": {
                    "override_pct": {
                        "$cond": [
                            {"$gt": ["$total_referrals", 0]},
                            {
                                "$round": [
                                    {"$multiply": [
                                        {"$divide": ["$override_count", "$total_referrals"]},
                                        100
                                    ]},
                                    1
                                ]
                            },
                            0
                        ]
                    }
                }
            },
            # Stage 3: small-cell hiding — suppress rows with total_referrals <= 5
            {
                "$match": {
                    "total_referrals": {"$gt": SMALL_CELL_HIDE_THRESHOLD},
                    "override_count": {"$gte": min_override_count},
                }
            },
            # Stage 4: sort by override_count descending (most frequent first)
            {"$sort": {"override_count": -1, "override_pct": -1}},
        ]

        cursor = db.referrals.aggregate(pipeline)
        rows = await cursor.to_list(length=200)

        # Clean up _id field and resolve fktp_name fallback
        result_rows = []
        for row in rows:
            fktp_code = row.get("_id", "")
            fktp_name = (
                row.get("fktp_name")
                or row.get("origin_name")
                or fktp_code
            )
            result_rows.append({
                "fktp_code": fktp_code,
                "fktp_name": fktp_name,
                "total_referrals": row.get("total_referrals", 0),
                "override_count": row.get("override_count", 0),
                "override_pct": row.get("override_pct", 0.0),
                "friction_log_present_count": row.get("friction_log_present_count", 0),
                # friction_log text is NOT returned — only the count
                "overridden_hospital_codes": sorted(row.get("overridden_hospitals", [])),
                "small_cell_hidden": False,
            })

        # Summary counts
        total_fktp_with_overrides = len(result_rows)
        total_overrides = sum(r["override_count"] for r in result_rows)
        high_frequency = [r for r in result_rows if r["override_pct"] >= 20.0]

        return {
            "generated_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
            "small_cell_hide_threshold": SMALL_CELL_HIDE_THRESHOLD,
            "summary": {
                "fktp_with_overrides": total_fktp_with_overrides,
                "total_override_events": total_overrides,
                "high_frequency_fktp_count": len(high_frequency),
                "note": (
                    "FKTP dengan persentase override ≥ 20% ditandai sebagai frekuensi tinggi. "
                    "Ini adalah statistik informatif, bukan kesimpulan tentang niat atau pelanggaran."
                ),
            },
            "rows": result_rows,
            "methodology_note": (
                "Friction Log mencatat setiap kali dokter FKTP memilih untuk melanjutkan rujukan "
                "ke faskes yang dikunci sistem safeguard (BOR ≥ 85% atau kuota habis). "
                "Sesuai prinsip otonomi klinisi, sistem PETA-JKN tidak memblokir keputusan dokter. "
                "Dashboard ini hanya menyediakan data agregat untuk transparansi dan tinjauan verifikator. "
                "Teks justifikasi individual tidak ditampilkan di sini."
            ),
            "data_classification": "DATA SINTETIS — BUKAN DATA PESERTA JKN NYATA",
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengambil data friction log audit: {str(e)}"
        )
