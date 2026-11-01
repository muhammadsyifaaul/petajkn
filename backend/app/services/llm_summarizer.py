"""
llm_summarizer.py
=================
PETA-JKN — Task 10: AI Verifier Summarizer (Gemini LLM)

Takes a structured risk signal dict (R1, R2, R3, R5, or A1) and returns:
  - summary_id    : factual 2–3 sentence Indonesian summary
  - questions     : list of 2–3 clarification questions for the verifier
  - mode          : "gemini" | "fallback"
  - disclaimer    : mandatory static label for UI display

GUARDRAILS (enforced in TWO layers):
  1. Prompt-level  : Gemini is explicitly forbidden from using accusatory language.
  2. Output-level  : _guardrail_filter() scans every word of LLM output.
                     If any forbidden word is found the response is discarded
                     and the template fallback is used instead.

FORBIDDEN WORDS: kecurangan, fraud, pelanggaran, bersalah, melanggar,
                 korupsi, tindak pidana, manipulasi, suap

MANDATORY UI LABEL: "Ringkasan AI, perlu diverifikasi peninjau manusia"
"""

import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger("peta_jkn.llm_summarizer")

# ---------------------------------------------------------------------------
# Guardrail word list
# ---------------------------------------------------------------------------
_FORBIDDEN_WORDS = [
    "kecurangan", "fraud", "pelanggaran", "bersalah",
    "melanggar", "korupsi", "tindak pidana", "manipulasi", "suap",
]

_MANDATORY_DISCLAIMER = "Ringkasan AI, perlu diverifikasi peninjau manusia"

# ---------------------------------------------------------------------------
# Signal type labels (Indonesian)
# ---------------------------------------------------------------------------
_SIGNAL_LABELS: Dict[str, str] = {
    "R1": "Ketidaksesuaian Layanan",
    "R2": "Alternatif Lebih Baik Dilewati",
    "R3": "Konsentrasi Rujukan Abnormal",
    "R5": "Keputusan Berdasar Data Usang",
    "A1": "Pola Tidak Lazim (Model Statistik)",
}

# ---------------------------------------------------------------------------
# Guardrail filter
# ---------------------------------------------------------------------------

def _guardrail_filter(text: str) -> bool:
    """
    Returns True if text is safe, False if any forbidden word is found.
    Case-insensitive, normalises whitespace.
    """
    normalised = text.lower()
    for word in _FORBIDDEN_WORDS:
        if re.search(r'\b' + re.escape(word) + r'\b', normalised):
            logger.warning(f"Guardrail triggered: forbidden word '{word}' found in LLM output.")
            return False
    return True


# ---------------------------------------------------------------------------
# Template-based fallback summaries (deterministic, zero-latency)
# ---------------------------------------------------------------------------

def _fallback_summary(signal: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates a safe, deterministic summary without calling any LLM.
    Used when Gemini is unavailable OR when output fails the guardrail filter.
    """
    code = signal.get("signal_code", "")
    fktp = signal.get("fktp_code", "FKTP tidak diketahui")
    hosp = signal.get("hospital_code", "FKRTL tidak diketahui")
    ev = signal.get("evidence", {})

    if code == "R1":
        service = ev.get("service_code_requested", "layanan terkait")
        summary = (
            f"Sinyal R1 menunjukkan bahwa layanan '{service}' yang diminta kemungkinan "
            f"tidak tercantum dalam katalog layanan {hosp}. "
            f"Verifikator perlu mengonfirmasi apakah layanan tersebut tersedia secara aktual."
        )
        questions = [
            f"Apakah {hosp} benar-benar menyediakan layanan '{service}' saat ini?",
            "Apakah terdapat alasan klinis yang mendukung pemilihan faskes ini meski katalog menunjukkan ketidaksesuaian?",
            "Apakah ada pembaruan katalog layanan yang belum tercatat di sistem?",
        ]

    elif code == "R2":
        ignored = ev.get("ignored_hospital", "faskes alternatif")
        gap = ev.get("dws_gap", 0)
        kode_alasan = ev.get("kode_alasan", "tidak diketahui")
        summary = (
            f"Sinyal R2 menunjukkan bahwa {ignored} memiliki skor DWS lebih tinggi "
            f"(selisih {gap:.3f}) dengan data kapasitas yang lebih segar, namun tidak dipilih. "
            f"Kode alasan yang tercatat adalah '{kode_alasan}'."
        )
        questions = [
            f"Apakah terdapat pertimbangan klinis khusus yang membuat {ignored} tidak sesuai untuk pasien ini?",
            "Apakah preferensi faskes tersebut telah didiskusikan dan didokumentasikan bersama pasien?",
            "Apakah ketersediaan dokter spesialis di faskes tujuan sudah dikonfirmasi?",
        ]

    elif code == "R3":
        share = ev.get("share_pct", 0)
        peer_avg = ev.get("peer_avg_share_pct", 0)
        summary = (
            f"Sinyal R3 menunjukkan bahwa {share:.1f}% rujukan dari {fktp} diarahkan ke "
            f"{hosp}, dibandingkan rerata sejawat sebesar {peer_avg:.1f}%. "
            "Pola ini merupakan temuan statistik yang memerlukan konteks dan verifikasi."
        )
        questions = [
            f"Apakah ada alasan pelayanan atau geografis yang menjelaskan konsentrasi tinggi rujukan ke {hosp}?",
            f"Bagaimana distribusi rujukan ke faskes lain dari {fktp} dalam periode yang sama?",
            "Apakah ada faktor ketersediaan layanan spesifik di wilayah ini yang perlu dipertimbangkan?",
        ]

    elif code == "R5":
        max_age = ev.get("max_data_age_minutes", 0)
        threshold = ev.get("stale_threshold_minutes", 720)
        summary = (
            f"Sinyal R5 mencatat bahwa seluruh data kapasitas faskes yang tersedia saat "
            f"keputusan rujukan dibuat berusia hingga {max_age:.0f} menit "
            f"(ambang batas: {threshold:.0f} menit). "
            "Keputusan berdasar data yang sudah lama meningkatkan risiko ketidakakuratan."
        )
        questions = [
            "Apakah kondisi kapasitas faskes tujuan sudah dikonfirmasi via telepon sebelum merujuk pasien?",
            f"Mengapa data kapasitas tidak diperbarui selama {max_age:.0f} menit sebelum rujukan ini dibuat?",
            "Apakah ada mekanisme pembaruan data kapasitas yang perlu diperbaiki?",
        ]

    elif code == "A1":
        top_feats = signal.get("top_features", [])
        feat_text = (" ".join(f"({i+1}) {f}" for i, f in enumerate(top_feats[:2]))
                     if top_feats else "pola statistik umum")
        summary = (
            f"Model IsolationForest mendeteksi pola tidak lazim pada pasangan rujukan "
            f"{fktp} → {hosp}. Fitur paling berkontribusi: {feat_text}. "
            "Ini adalah sinyal statistik yang memerlukan verifikasi kontekstual, "
            "bukan kesimpulan tentang niat atau kesalahan."
        )
        questions = [
            f"Apakah ada karakteristik layanan atau populasi pasien di wilayah {fktp} yang menjelaskan pola ini?",
            f"Apakah ada faktor operasional atau geografis yang membuat {hosp} menjadi pilihan dominan?",
            "Apakah pola serupa juga terlihat di periode sebelumnya atau hanya pada data terbaru?",
        ]

    else:
        summary = (
            f"Sinyal '{code}' terdeteksi pada pasangan {fktp} → {hosp}. "
            "Temuan ini memerlukan tinjauan lebih lanjut oleh verifikator untuk memahami konteks klinis dan administratif."
        )
        questions = [
            "Apakah ada konteks klinis atau operasional yang menjelaskan pola ini?",
            "Apakah dokumentasi rujukan sudah lengkap dan sesuai prosedur?",
        ]

    return {
        "summary": summary,
        "questions": questions,
        "mode": "fallback",
        "disclaimer": _MANDATORY_DISCLAIMER,
        "signal_code": code,
        "signal_label": _SIGNAL_LABELS.get(code, code),
    }


# ---------------------------------------------------------------------------
# Gemini prompt builder
# ---------------------------------------------------------------------------

def _build_gemini_prompt(signal: Dict[str, Any]) -> str:
    """Builds the structured prompt sent to Gemini with Co-Pilot persona (Task 16)."""
    code = signal.get("signal_code", "")
    label = _SIGNAL_LABELS.get(code, code)
    ev = signal.get("evidence", {})
    top_feats = signal.get("top_features", [])

    prompt = f"""Anda adalah Kopilot Navigasi Rujukan PETA-JKN — asisten AI yang mendampingi verifikator BPJS Kesehatan.

Seperti kopilot pesawat yang membaca kondisi penerbangan secara objektif dan mendukung pilot mengambil keputusan terbaik, tugas Anda adalah menyajikan temuan sistem secara faktual, netral, dan mendukung — bukan menghakimi.

Anda menerima sinyal risiko dari sistem Decision Support PETA-JKN dengan detail berikut:

Kode Sinyal  : {code} — {label}
Tingkat      : {signal.get("severity", "perlu_ditinjau")}
FKTP Perujuk : {signal.get("fktp_code", "—")}
FKRTL Tujuan : {signal.get("hospital_code", "—")}
Deskripsi    : {signal.get("description", "—")}
Bukti        : {ev}
Fitur utama  : {top_feats if top_feats else "Tidak tersedia"}

TUGAS ANDA:
1. Tulis ringkasan faktual 2–3 kalimat dalam Bahasa Indonesia yang menjelaskan temuan ini dengan jelas dan netral, dari perspektif kopilot yang mendukung keputusan verifikator.
2. Tulis tepat 3 pertanyaan klarifikasi yang perlu ditanyakan verifikator kepada pihak FKTP — fokus pada pemahaman konteks, bukan penghakiman.

FORMAT JAWABAN ANDA (ikuti persis):
RINGKASAN:
[2–3 kalimat ringkasan faktual di sini]

PERTANYAAN:
1. [Pertanyaan pertama]
2. [Pertanyaan kedua]
3. [Pertanyaan ketiga]

LARANGAN KERAS — sebagai kopilot yang objektif, JANGAN SEKALI-KALI menggunakan kata-kata berikut atau sinonimnya:
kecurangan, fraud, pelanggaran, bersalah, melanggar, korupsi, tindak pidana, manipulasi, suap.
Sistem ini adalah alat bantu navigasi informatif, bukan alat penuntutan. Fokus pada verifikasi faktual dan pemahaman konteks klinis.
"""
    return prompt.strip()


# ---------------------------------------------------------------------------
# Gemini response parser
# ---------------------------------------------------------------------------

def _parse_gemini_response(text: str) -> Optional[Dict[str, Any]]:
    """
    Parses the structured Gemini response into summary + questions.
    Returns None if parsing fails (caller falls back to template).
    """
    try:
        summary_match = re.search(
            r"RINGKASAN\s*:\s*\n(.*?)(?=\nPERTANYAAN\s*:|$)",
            text, re.DOTALL | re.IGNORECASE
        )
        questions_match = re.search(
            r"PERTANYAAN\s*:\s*\n(.*?)$",
            text, re.DOTALL | re.IGNORECASE
        )

        summary = summary_match.group(1).strip() if summary_match else None
        questions_raw = questions_match.group(1).strip() if questions_match else None

        if not summary:
            return None

        questions: List[str] = []
        if questions_raw:
            for line in questions_raw.split("\n"):
                line = re.sub(r"^\s*\d+[\.\)]\s*", "", line).strip()
                if line:
                    questions.append(line)

        if not questions:
            return None

        return {"summary": summary, "questions": questions[:3]}
    except Exception as exc:
        logger.warning(f"Failed to parse Gemini response: {exc}")
        return None


# ---------------------------------------------------------------------------
# Main public async entry point
# ---------------------------------------------------------------------------

async def summarize_signal(signal: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main entry point called by the router.

    Attempts Gemini API → if unavailable or guardrail fails → returns fallback.
    Always returns a dict with keys: summary, questions, mode, disclaimer, signal_code, signal_label.
    """
    # Import here to avoid circular import (settings → config)
    from app.config import settings
    import httpx

    gemini_key = settings.effective_gemini_key if hasattr(settings, "effective_gemini_key") else settings.GEMINI_API_KEY.strip()

    if not gemini_key:
        logger.info("No Gemini API key configured — using template fallback.")
        return _fallback_summary(signal)

    prompt = _build_gemini_prompt(signal)
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 600,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=settings.GEMINI_API_TIMEOUT_SECONDS) as client:
            resp = await client.post(endpoint, params={"key": gemini_key}, json=body)

        if resp.status_code != 200:
            logger.warning(f"Gemini API returned HTTP {resp.status_code} — using fallback.")
            return _fallback_summary(signal)

        result = resp.json()
        candidates = result.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        raw_text = "".join(p.get("text", "") for p in parts if isinstance(p.get("text"), str)).strip()

        if not raw_text:
            logger.warning("Gemini returned empty response — using fallback.")
            return _fallback_summary(signal)

        # Guardrail filter — output layer
        if not _guardrail_filter(raw_text):
            logger.warning("Gemini output failed guardrail — using fallback.")
            return _fallback_summary(signal)

        parsed = _parse_gemini_response(raw_text)
        if not parsed:
            logger.warning("Failed to parse Gemini structured output — using fallback.")
            return _fallback_summary(signal)

        return {
            "summary": parsed["summary"],
            "questions": parsed["questions"],
            "mode": "gemini",
            "disclaimer": _MANDATORY_DISCLAIMER,
            "signal_code": signal.get("signal_code", ""),
            "signal_label": _SIGNAL_LABELS.get(signal.get("signal_code", ""), ""),
        }

    except Exception as exc:
        logger.warning(f"Gemini API call failed ({exc}) — using fallback.")
        return _fallback_summary(signal)


# ---------------------------------------------------------------------------
# Sync convenience wrapper (for use in scripts / tests)
# ---------------------------------------------------------------------------

def summarize_signal_sync(signal: Dict[str, Any]) -> Dict[str, Any]:
    """Synchronous wrapper around summarize_signal for use in scripts."""
    import asyncio
    return asyncio.run(summarize_signal(signal))
