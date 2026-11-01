"""
fhir_adapter.py
===============
PETA-JKN — Task 14: HL7 FHIR Standard Payload Adapter

Converts a PETA-JKN referral document into a valid HL7 FHIR R4 ServiceRequest
resource, compatible with the Ministry of Health SATUSEHAT ecosystem.

STRICT ZERO PII RULE:
  - Patient identifier = SHA-256 hash of patient_pseudonym (already pseudonymous)
  - No real names, NIK, BPJS numbers, or GPS coordinates included
  - clinical_notes are EXCLUDED from the FHIR output
  - friction_log_justification included only as a non-clinical extension note
    (not in any FHIR clinical field)

References:
  - HL7 FHIR R4 ServiceRequest: https://hl7.org/fhir/R4/servicerequest.html
  - SATUSEHAT FHIR profile: https://satusehat.kemkes.go.id/platform/docs/
"""

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# Mapping: PETA-JKN kode_alasan → FHIR reasonCode coding
# Uses SNOMED CT-like display strings — production would use real SNOMED codes
# ---------------------------------------------------------------------------
_KODE_ALASAN_TO_FHIR: Dict[str, Dict[str, str]] = {
    "LAYANAN_HANYA_DI_TUJUAN": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "LAYANAN_HANYA_DI_TUJUAN",
        "display": "Layanan/spesialisasi yang dibutuhkan hanya tersedia di faskes tujuan",
    },
    "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA",
        "display": "Semua faskes alternatif tidak memiliki layanan yang dibutuhkan atau kuota habis",
    },
    "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG",
        "display": "Kapasitas/BOR faskes alternatif penuh atau data kapasitas terlalu usang",
    },
    "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA",
        "display": "Tenaga medis spesialis atau peralatan tidak tersedia di faskes alternatif",
    },
    "GAWAT_DARURAT": {
        "system": "http://snomed.info/sct",
        "code": "25876001",
        "display": "Kondisi gawat darurat — pengecualian dari pengecekan alternatif",
    },
    "PERMINTAAN_PASIEN": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "PERMINTAAN_PASIEN",
        "display": "Atas permintaan pasien atau keluarga",
    },
    "LAINNYA": {
        "system": "https://petajkn.id/CodeSystem/kode-alasan-rujukan",
        "code": "LAINNYA",
        "display": "Alasan lain yang tidak tercakup kode standar",
    },
}

# Mapping: referral_type → FHIR orderDetail coding
_REFERRAL_TYPE_TO_FHIR: Dict[str, Dict[str, str]] = {
    "RAWAT_JALAN": {
        "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
        "code": "AMB",
        "display": "Ambulatory / Rawat Jalan",
    },
    "RAWAT_INAP": {
        "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
        "code": "IMP",
        "display": "Inpatient Encounter / Rawat Inap",
    },
    "GAWAT_DARURAT": {
        "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
        "code": "EMER",
        "display": "Emergency / Gawat Darurat",
    },
}


# ---------------------------------------------------------------------------
# Main adapter function
# ---------------------------------------------------------------------------

def referral_to_fhir_service_request(referral: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converts a PETA-JKN referral MongoDB document to an HL7 FHIR R4 ServiceRequest.

    ZERO PII:
      - Patient identifier = one-way SHA-256 hash of patient_pseudonym
      - clinical_notes excluded entirely
      - origin_coordinates excluded
      - friction_log_justification included only as a FHIR extension (non-clinical)

    Args:
        referral: Raw referral document from MongoDB (with _id already stringified)

    Returns:
        FHIR R4 ServiceRequest dict, JSON-serialisable
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    # ── Patient pseudonym → one-way hash (ZERO PII) ──────────────────────
    pseudonym = referral.get("patient_pseudonym", "UNKNOWN")
    patient_id_hash = hashlib.sha256(pseudonym.encode("utf-8")).hexdigest()[:16]
    patient_reference = f"Patient/petajkn-{patient_id_hash}"

    # ── Referral timing ───────────────────────────────────────────────────
    created_at = referral.get("created_at")
    authored_on = (
        created_at.isoformat()
        if isinstance(created_at, datetime)
        else (created_at if isinstance(created_at, str) else now_iso)
    )

    # ── Status mapping ────────────────────────────────────────────────────
    peta_status = referral.get("status", "RESERVED")
    fhir_status_map = {
        "DRAFT":                     "draft",
        "CLINICAL_APPROVED":         "active",
        "RESERVED":                  "active",
        "CHECKED_IN":                "completed",
        "COMPLETED":                 "completed",
        "EXPIRED":                   "revoked",
        "CANCELLED":                 "revoked",
        "REJECTED_REVIEW_REQUIRED":  "on-hold",
    }
    fhir_status = fhir_status_map.get(peta_status, "unknown")

    # ── Intent ────────────────────────────────────────────────────────────
    # FHIR intent: proposal → written by PETUGAS_FKTP (draft), order → DOKTER_FKTP
    actor_role = referral.get("actor_role", "DOKTER_FKTP")
    fhir_intent = "proposal" if actor_role == "PETUGAS_FKTP" else "order"

    # ── reasonCode from kode_alasan ───────────────────────────────────────
    kode_alasan = referral.get("kode_alasan", "LAINNYA")
    reason_coding = _KODE_ALASAN_TO_FHIR.get(kode_alasan, _KODE_ALASAN_TO_FHIR["LAINNYA"])
    reason_code = {
        "coding": [reason_coding],
        "text": reason_coding["display"],
    }

    # ── orderDetail from referral_type ────────────────────────────────────
    referral_type = referral.get("referral_type", "RAWAT_JALAN")
    order_detail_coding = _REFERRAL_TYPE_TO_FHIR.get(
        referral_type, _REFERRAL_TYPE_TO_FHIR["RAWAT_JALAN"]
    )

    # ── Requester (FKTP) ──────────────────────────────────────────────────
    fktp_code = referral.get("fktp_code", "")
    requester = {
        "reference": f"Organization/{fktp_code}",
        "display": referral.get("origin_name", fktp_code),
    }

    # ── Performer (Target Hospital) ───────────────────────────────────────
    hosp_code = referral.get("hospital_code", "")
    performer = [
        {
            "reference": f"Organization/{hosp_code}",
            "display": referral.get("hospital_name", hosp_code),
        }
    ]

    # ── Service code ──────────────────────────────────────────────────────
    service_code = referral.get("service_code", "")
    service_name = referral.get("service_name", service_code)
    code = {
        "coding": [
            {
                "system": "https://petajkn.id/CodeSystem/layanan-poli",
                "code": service_code,
                "display": service_name,
            }
        ],
        "text": service_name,
    }

    # ── Extensions ────────────────────────────────────────────────────────
    extensions = [
        # DWS policy version
        {
            "url": "https://petajkn.id/StructureDefinition/dws-policy-version",
            "valueString": "DWS-2026-V1",
        },
        # Data classification watermark
        {
            "url": "https://petajkn.id/StructureDefinition/data-classification",
            "valueString": referral.get("watermark", "DATA SINTETIS PETA-JKN — BUKAN RUJUKAN RESMI BPJS"),
        },
        # Simulation flag
        {
            "url": "https://petajkn.id/StructureDefinition/is-simulation",
            "valueBoolean": referral.get("is_simulation", True),
        },
    ]

    # Safeguard override + friction log — included as non-clinical extension
    if referral.get("is_safeguard_override"):
        extensions.append({
            "url": "https://petajkn.id/StructureDefinition/safeguard-override",
            "extension": [
                {
                    "url": "is-override",
                    "valueBoolean": True,
                },
                {
                    # Friction log justification — included as a note, NOT a clinical field
                    # Verifiers can see it; it is NOT used for clinical decision-making
                    "url": "friction-log-justification",
                    "valueString": referral.get("friction_log_justification") or "(tidak tersedia)",
                },
            ],
        })

    # butir_pendukung as supporting info note (if non-empty)
    butir = referral.get("butir_pendukung") or {}
    if butir.get("catatan_tambahan"):
        extensions.append({
            "url": "https://petajkn.id/StructureDefinition/butir-pendukung",
            "valueString": butir["catatan_tambahan"],
        })

    # ── Identifier ────────────────────────────────────────────────────────
    referral_code = referral.get("referral_code", "")
    identifier = [
        {
            "use": "official",
            "system": "https://petajkn.id/identifier/referral-code",
            "value": referral_code,
        }
    ]
    if referral.get("idempotency_key"):
        identifier.append({
            "use": "secondary",
            "system": "https://petajkn.id/identifier/idempotency-key",
            "value": referral["idempotency_key"],
        })

    # ── Assemble the FHIR ServiceRequest ─────────────────────────────────
    service_request: Dict[str, Any] = {
        "resourceType": "ServiceRequest",
        "id": referral_code or "unknown",
        "meta": {
            "profile": [
                "https://satusehat.kemkes.go.id/fhir/StructureDefinition/ServiceRequest"
            ],
            "lastUpdated": now_iso,
            "tag": [
                {
                    "system": "https://petajkn.id/CodeSystem/data-source",
                    "code": "SINTETIS_PETA_JKN",
                    "display": "Data sintetis prototipe PETA-JKN — bukan data peserta JKN nyata",
                }
            ],
        },
        "text": {
            "status": "generated",
            "div": (
                f'<div xmlns="http://www.w3.org/1999/xhtml">'
                f"Rujukan {referral_code} | Pasien pseudonim (hash): {patient_id_hash} | "
                f"Faskes tujuan: {referral.get('hospital_name', hosp_code)} | "
                f"Layanan: {service_name} | Status: {fhir_status}"
                f"</div>"
            ),
        },
        "extension": extensions,
        "identifier": identifier,
        "status": fhir_status,
        "intent": fhir_intent,
        "priority": "stat" if referral_type == "GAWAT_DARURAT" else "routine",
        "code": code,
        "orderDetail": [
            {
                "coding": [order_detail_coding],
                "text": order_detail_coding["display"],
            }
        ],
        "subject": {
            "reference": patient_reference,
            # display uses only the pseudonym — never real name
            "display": f"Pasien pseudonim PETA-JKN ({patient_id_hash[:8]}...)",
        },
        "authoredOn": authored_on,
        "requester": requester,
        "performer": performer,
        "reasonCode": [reason_code],
        # clinical_notes are intentionally EXCLUDED (Zero PII, clinical privacy)
        # origin_coordinates are intentionally EXCLUDED (Zero PII)
    }

    return service_request


def build_fhir_response_envelope(
    service_request: Dict[str, Any],
    referral_code: str,
) -> Dict[str, Any]:
    """
    Wraps the ServiceRequest in a FHIR Bundle for API response consistency.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "resourceType": "Bundle",
        "id": f"bundle-{referral_code}",
        "type": "searchset",
        "timestamp": now_iso,
        "total": 1,
        "entry": [
            {
                "fullUrl": f"https://petajkn.id/fhir/ServiceRequest/{referral_code}",
                "resource": service_request,
                "search": {"mode": "match"},
            }
        ],
        "meta": {
            "tag": [
                {
                    "system": "https://petajkn.id/CodeSystem/data-source",
                    "code": "SINTETIS_PETA_JKN",
                    "display": "DATA SINTETIS — Bukan data peserta JKN nyata",
                }
            ]
        },
    }
