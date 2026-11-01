import hashlib
import secrets
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, Tuple
from app.config import settings
from app.database import get_database
from app.schemas.domain import ReferralStatus, TicketStatus, ActorRole

logger = logging.getLogger("peta_jkn.reservation")

# Lock to synchronize concurrent in-memory reservations
_GLOBAL_LOCK = asyncio.Lock()

class AtomicReservationService:
    @staticmethod
    def generate_opaque_token() -> Tuple[str, str]:
        """Generates (plain_token, token_hash_sha256). Plain token is never stored directly."""
        plain_token = f"PETA-{secrets.token_urlsafe(24)}"
        token_hash = hashlib.sha256(plain_token.encode("utf-8")).hexdigest()
        return plain_token, token_hash

    @staticmethod
    async def acquire_reservation(
        fktp_code: str,
        patient_pseudonym: str,
        hospital_code: str,
        service_code: str,
        clinical_notes: str,
        is_safeguard_override: bool = False,
        override_reason: Optional[str] = None,
        friction_log_justification: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        simulation_mode: bool = False,
        origin_type: Optional[str] = None,
        origin_name: Optional[str] = None,
        origin_coordinates: Optional[Any] = None,
        referral_type: Optional[str] = "RAWAT_JALAN",
        actor_role: Optional[str] = "DOKTER_FKTP",
        is_draft_only: bool = False,
        # Structured referral reason fields (Task 1) — replaces free-text referral_reason
        kode_alasan: Optional[str] = None,
        butir_pendukung: Optional[Dict[str, Any]] = None,
        cuplikan_kandidat: Optional[Any] = None,
        # Deprecated: kept for backward-compat during migration; not stored in analytics
        referral_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Atomically decrements quota and records referral + digital ticket for operational mode,
        or creates isolated simulation referral + ticket without mutating real operational quotas.
        Supports draft creation by Petugas FKTP and clinical approval by DPJP.
        """
        db = get_database()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=settings.RESERVATION_TTL_MINUTES)

        clean_referral_type = str(referral_type.value if hasattr(referral_type, 'value') else (referral_type or "RAWAT_JALAN"))
        clean_actor_role = str(actor_role.value if hasattr(actor_role, 'value') else (actor_role or ("PETUGAS_FKTP" if is_draft_only else "DOKTER_FKTP")))
        initial_status = ReferralStatus.DRAFT.value if is_draft_only else ReferralStatus.RESERVED.value

        is_sim = (
            simulation_mode or
            (fktp_code == "SIMULATED_USER_PIN") or
            (origin_type in ("SIMULATED_USER_PIN", "SIMULATED_FROM_MAPPED_FACILITY")) or
            fktp_code.startswith("SIM-") or
            fktp_code.startswith("FKTP-SIM-")
        )
        
        # 1. Idempotency Check
        if idempotency_key:
            existing_ref = await db.referrals.find_one({"idempotency_key": idempotency_key})
            if existing_ref:
                logger.info(f"Idempotent reservation replay for key: {idempotency_key}")
                ticket = await db.tickets.find_one({"referral_code": existing_ref["referral_code"]})
                return {
                    "referral": existing_ref,
                    "ticket": ticket,
                    "plain_token": None, # token was already delivered
                    "replayed": True
                }

        watermark = "DRAF SIMULASI — BELUM DIKIRIM KE FASILITAS NYATA — BUKAN RUJUKAN RESMI BPJS KESEHATAN"

        # Task 13: Friction Log validation — if override requested, justification is mandatory.
        # Applied in BOTH simulation and operational modes to ensure the friction log
        # is always captured regardless of simulation flag.
        if is_safeguard_override:
            clean_justification = (friction_log_justification or "").strip()
            if not clean_justification:
                raise ValueError(
                    "Justifikasi Klinis (Friction Log) wajib diisi ketika melewati safeguard BOR/kuota. "
                    "Isi kolom 'Justifikasi Klinis Mengabaikan Safeguard' sebelum melanjutkan."
                )
            if len(clean_justification) < 10:
                raise ValueError(
                    "Justifikasi klinis terlalu singkat (minimal 10 karakter). "
                    "Jelaskan alasan medis yang mendasari keputusan ini."
                )
            friction_log_justification = clean_justification  # use cleaned value

        # --- SIMULATION MODE (Isolated from operational quotas) ---
        if is_sim:
            hosp = await db.hospitals.find_one({"code": hospital_code})
            if not hosp:
                hosp = await db.facility_directory.find_one({
                    "$or": [{"code": hospital_code}, {"id": hospital_code}, {"kode_faskes": hospital_code}]
                })
            hosp_name = (hosp.get("name") or hosp.get("nama_faskes") or hospital_code) if hosp else hospital_code

            # Resolve service name if available
            service_name = service_code
            if hosp and "services" in hosp:
                matched_svc = next((s for s in hosp["services"] if s.get("code") == service_code), {})
                if matched_svc and "name" in matched_svc:
                    service_name = matched_svc["name"]

            suffix = secrets.token_hex(3).upper()
            referral_code = f"SIMULASI-{now.strftime('%Y%m%d')}-{suffix}"
            ticket_code = f"TKT-SIM-{now.strftime('%Y%m%d')}-{suffix}"
            plain_token = f"PETA-SIM-{secrets.token_urlsafe(24)}"
            token_hash = hashlib.sha256(plain_token.encode("utf-8")).hexdigest()

            referral_doc = {
                "referral_code": referral_code,
                "idempotency_key": idempotency_key or referral_code,
                "patient_pseudonym": patient_pseudonym,
                "fktp_code": fktp_code,
                "hospital_code": hospital_code,
                "hospital_name": hosp_name,
                "service_code": service_code,
                "service_name": service_name,
                "clinical_notes": clinical_notes,
                # --- Structured referral reason (Task 1) ---
                "kode_alasan": kode_alasan or "LAINNYA",
                "butir_pendukung": butir_pendukung or {},
                "cuplikan_kandidat": [
                    (c.model_dump() if hasattr(c, "model_dump") else dict(c))
                    for c in (cuplikan_kandidat or [])
                ],
                # Deprecated free-text kept only for operational/clinical context (NOT analytics)
                "referral_reason": (referral_reason or "").strip(),
                "is_safeguard_override": is_safeguard_override,
                "override_reason": override_reason,
                # Task 13: Friction Log — stored only when override is active, never contains PII
                "friction_log_justification": friction_log_justification if is_safeguard_override else None,
                "referral_type": clean_referral_type,
                "actor_role": clean_actor_role,
                "is_draft_only": is_draft_only,
                "status": initial_status,
                "created_at": now,
                "expires_at": expires_at,
                "ticket_code": ticket_code,
                "is_simulation": True,
                "simulation_mode": True,
                "origin_type": origin_type,
                "origin_name": origin_name,
                "origin_coordinates": origin_coordinates,
                "watermark": watermark
            }
            res_ref = await db.referrals.insert_one(referral_doc)
            referral_doc["_id"] = str(res_ref.inserted_id)

            ticket_doc = {
                "ticket_code": ticket_code,
                "referral_code": referral_code,
                "referral_id": str(res_ref.inserted_id),
                "token_hash": token_hash,
                "hospital_code": hospital_code,
                "service_name": service_name,
                "status": TicketStatus.ACTIVE.value,
                "created_at": now,
                "expires_at": expires_at,
                "checked_in_at": None,
                "checked_in_by": None,
                "is_simulation": True,
                "simulation_mode": True,
                "watermark": watermark
            }
            res_tkt = await db.tickets.insert_one(ticket_doc)
            ticket_doc["_id"] = str(res_tkt.inserted_id)

            audit_action = "DRAFT_REFERRAL_CREATED" if is_draft_only else "SIMULATION_RESERVATION_ACQUIRED"
            await db.audit_logs.insert_one({
                "action": audit_action,
                "actor_role": clean_actor_role,
                "referral_code": referral_code,
                "hospital_code": hospital_code,
                "service_code": service_code,
                "referral_type": clean_referral_type,
                "is_simulation": True,
                # Task 13: friction log presence recorded in audit (not the text — text is in referral doc)
                "safeguard_override": is_safeguard_override,
                "friction_log_present": bool(friction_log_justification),
                "created_at": now
            })

            return {
                "referral": referral_doc,
                "ticket": ticket_doc,
                "plain_token": plain_token,
                "replayed": False
            }

        # --- OPERATIONAL MODE (Atomic Quota Decrement & Verification) ---
        async with _GLOBAL_LOCK:
            # 2. Check Hospital BOR and service
            hosp = await db.hospitals.find_one({"code": hospital_code})
            if not hosp:
                raise ValueError(f"Rumah Sakit dengan kode {hospital_code} tidak ditemukan.")
            
            # Safeguard Check
            bor = hosp.get("bor", 0.0)
            if bor >= settings.SAFEGUARD_BOR_THRESHOLD and not is_safeguard_override:
                raise ValueError(
                    f"Safeguard Aktif: BOR RS {hosp['name']} adalah {bor:.1f}% (>= {settings.SAFEGUARD_BOR_THRESHOLD}%). "
                    "Rujukan ke RS ini terkunci kecuali dengan persetujuan pengecualian klinis."
                )

            # 3. Atomic Quota Decrement
            # Single-document atomic condition: quota_remaining > 0
            updated_hosp = await db.hospitals.find_one_and_update(
                {
                    "code": hospital_code,
                    "services": {
                        "$elemMatch": {
                            "code": service_code,
                            "quota_remaining": {"$gt": 0}
                        }
                    }
                },
                {
                    "$inc": {"services.$.quota_remaining": -1},
                    "$set": {"updated_at": now}
                },
                return_document=True
            )

            if not updated_hosp:
                raise ValueError(
                    f"Gagal mengunci kuota: Kuota poliklinik {service_code} di RS {hosp['name']} sudah habis atau sedang diperebutkan."
                )

            # 4. Generate referral & ticket codes
            suffix = secrets.token_hex(3).upper()
            referral_code = f"REF-{now.strftime('%Y%m%d')}-{suffix}"
            ticket_code = f"TKT-{now.strftime('%Y%m%d')}-{suffix}"
            plain_token, token_hash = AtomicReservationService.generate_opaque_token()

            matched_service = next((s for s in updated_hosp["services"] if s["code"] == service_code), {})

            # 5. Insert Referral & Ticket Records with Atomic Rollback Protection
            try:
                referral_doc = {
                    "referral_code": referral_code,
                    "idempotency_key": idempotency_key or referral_code,
                    "patient_pseudonym": patient_pseudonym,
                    "fktp_code": fktp_code,
                    "hospital_code": hospital_code,
                    "hospital_name": updated_hosp["name"],
                    "service_code": service_code,
                    "service_name": matched_service.get("name", service_code),
                    "clinical_notes": clinical_notes,
                    # --- Structured referral reason (Task 1) ---
                    "kode_alasan": kode_alasan or "LAINNYA",
                    "butir_pendukung": butir_pendukung or {},
                    "cuplikan_kandidat": [
                        (c.model_dump() if hasattr(c, "model_dump") else dict(c))
                        for c in (cuplikan_kandidat or [])
                    ],
                    # Deprecated free-text kept only for clinical context (NOT analytics)
                    "referral_reason": (referral_reason or "").strip(),
                    "is_safeguard_override": is_safeguard_override,
                    "override_reason": override_reason,
                    # Task 13: Friction Log — stored only when override is active
                    "friction_log_justification": friction_log_justification if is_safeguard_override else None,
                    "referral_type": clean_referral_type,
                    "actor_role": clean_actor_role,
                    "is_draft_only": is_draft_only,
                    "status": initial_status,
                    "created_at": now,
                    "expires_at": expires_at,
                    "ticket_code": ticket_code,
                    "is_simulation": False
                }
                res_ref = await db.referrals.insert_one(referral_doc)
                referral_doc["_id"] = str(res_ref.inserted_id)

                # 6. Insert Ticket Record (Stores ONLY token_hash, not plain_token)
                ticket_doc = {
                    "ticket_code": ticket_code,
                    "referral_code": referral_code,
                    "referral_id": str(res_ref.inserted_id),
                    "token_hash": token_hash,
                    "hospital_code": hospital_code,
                    "service_name": matched_service.get("name", service_code),
                    "status": TicketStatus.ACTIVE.value,
                    "created_at": now,
                    "expires_at": expires_at,
                    "checked_in_at": None,
                    "checked_in_by": None,
                    "is_simulation": False
                }
                res_tkt = await db.tickets.insert_one(ticket_doc)
                ticket_doc["_id"] = str(res_tkt.inserted_id)

                # 7. Audit Log (Sanitized: NO tokens, NO GPS, NO raw clinical notes)
                await db.audit_logs.insert_one({
                    "action": "DRAFT_REFERRAL_CREATED" if is_draft_only else "RESERVATION_ACQUIRED",
                    "actor_role": clean_actor_role,
                    "referral_code": referral_code,
                    "hospital_code": hospital_code,
                    "service_code": service_code,
                    "is_safeguard_override": is_safeguard_override,
                    # Task 13: record friction log presence without storing the text
                    "friction_log_present": bool(friction_log_justification),
                    "is_simulation": False,
                    "created_at": now
                })

                return {
                    "referral": referral_doc,
                    "ticket": ticket_doc,
                    "plain_token": plain_token,
                    "replayed": False
                }
            except Exception as e:
                # Quota Compensation Rollback: Restore decremented quota
                await db.hospitals.update_one(
                    {"code": hospital_code, "services.code": service_code},
                    {"$inc": {"services.$.quota_remaining": 1}}
                )
                logger.error(
                    f"Rollback kuota aktif: Gagal menyimpan rujukan/tiket untuk {hospital_code} ({service_code}). "
                    f"Kuota telah dipulihkan kembali. Detail: {e}"
                )
                raise ValueError(f"Gagal menyelesaikan reservasi rujukan: {str(e)}. Kuota rumah sakit telah dipulihkan secara aman.")

    @staticmethod
    async def validate_and_checkin(
        token: str,
        officer_id: str,
        hospital_code: str
    ) -> Dict[str, Any]:
        """
        Validates token at hospital kiosk, marks ticket as USED, updates referral.
        Prevents replay, reuse, and cross-hospital scanning.
        """
        db = get_database()
        token_clean = token.strip()
        token_hash = hashlib.sha256(token_clean.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc)

        # 1. Primary lookup by token_hash (Opaque token PETA-...)
        ticket = await db.tickets.find_one({"token_hash": token_hash})
        
        # 2. Resilient fallback: Lookup by ticket_code (TKT-...) or referral_code (REF-...)
        if not ticket:
            upper_token = token_clean.upper()
            ticket = await db.tickets.find_one({
                "$or": [
                    {"ticket_code": upper_token},
                    {"referral_code": upper_token}
                ]
            })

        if not ticket:
            raise ValueError("Token tiket rujukan tidak valid atau tidak terdaftar.")

        if ticket["hospital_code"] != hospital_code:
            hosp_target = await db.hospitals.find_one({"code": ticket["hospital_code"]})
            target_name = hosp_target["name"] if hosp_target else ticket["hospital_code"]
            curr_hosp = await db.hospitals.find_one({"code": hospital_code})
            curr_name = curr_hosp["name"] if curr_hosp else hospital_code
            raise ValueError(
                f"Tiket ini dialokasikan untuk RS {ticket['hospital_code']} ({target_name}), bukan faskes {hospital_code} ({curr_name})."
            )

        if ticket["status"] == TicketStatus.USED.value:
            raise ValueError(f"Tiket telah digunakan pada {ticket.get('checked_in_at')} (Scan ganda dicegah).")

        if ticket["status"] != TicketStatus.ACTIVE.value:
            raise ValueError(f"Status tiket tidak aktif ({ticket['status']}).")

        # Expiry check
        ticket_expiry = ticket["expires_at"]
        if ticket_expiry.tzinfo is None:
            ticket_expiry = ticket_expiry.replace(tzinfo=timezone.utc)
            
        if now > ticket_expiry:
            # Mark expired and release quota
            await AtomicReservationService.release_expired_ticket(ticket["ticket_code"])
            raise ValueError("Masa berlaku tiket rujukan telah kedaluwarsa (> 120 menit). Kuota telah dilepas kembali.")

        # Atomic check-in transition using ticket _id
        updated_ticket = await db.tickets.find_one_and_update(
            {"_id": ticket["_id"], "status": TicketStatus.ACTIVE.value},
            {
                "$set": {
                    "status": TicketStatus.USED.value,
                    "checked_in_at": now,
                    "checked_in_by": officer_id
                }
            },
            return_document=True
        )

        if not updated_ticket:
            raise ValueError("Gagal melakukan check-in: Tiket mungkin telah divalidasi oleh petugas lain.")

        # Update Referral
        await db.referrals.update_one(
            {"referral_code": ticket["referral_code"]},
            {"$set": {"status": ReferralStatus.CHECKED_IN.value, "updated_at": now}}
        )

        # Audit Log
        await db.audit_logs.insert_one({
            "action": "TICKET_CHECKED_IN",
            "actor_role": "PETUGAS_RS",
            "officer_id": officer_id,
            "ticket_code": ticket["ticket_code"],
            "referral_code": ticket["referral_code"],
            "hospital_code": hospital_code,
            "created_at": now
        })

        return {
            "success": True,
            "message": "Check-in berhasil. Pasien terverifikasi untuk antrean poliklinik.",
            "ticket_code": ticket["ticket_code"],
            "referral_code": ticket["referral_code"],
            "service_name": ticket["service_name"],
            "checked_in_at": now.isoformat()
        }

    @staticmethod
    async def release_expired_ticket(ticket_code: str):
        """Releases quota back to hospital when a reservation expires or is cancelled."""
        db = get_database()
        ticket = await db.tickets.find_one({"ticket_code": ticket_code})
        if not ticket or ticket["status"] != TicketStatus.ACTIVE.value:
            return

        now = datetime.now(timezone.utc)
        ref = await db.referrals.find_one({"referral_code": ticket["referral_code"]})
        if not ref:
            return

        # Mark ticket & referral expired
        await db.tickets.update_one({"ticket_code": ticket_code}, {"$set": {"status": TicketStatus.EXPIRED.value}})
        await db.referrals.update_one({"referral_code": ticket["referral_code"]}, {"$set": {"status": ReferralStatus.EXPIRED.value}})

        # Increment quota back (only for operational referrals)
        if not ref.get("is_simulation"):
            await db.hospitals.update_one(
                {"code": ref["hospital_code"], "services.code": ref["service_code"]},
                {"$inc": {"services.$.quota_remaining": 1}}
            )
            logger.info(f"Released expired quota for referral {ref['referral_code']} at {ref['hospital_code']}.")
        else:
            logger.info(f"Released expired simulation ticket {ticket_code} (no operational quota mutation).")

    @staticmethod
    async def reject_referral(
        referral_code: str,
        hospital_code: Optional[str] = None,
        rejection_reason: str = "Ruang perawatan / kapasitas poliklinik penuh",
        officer_id: Optional[str] = "PETUGAS_RS"
    ) -> Dict[str, Any]:
        """
        Marks a referral as rejected by receiving hospital.
        Transitions status to REJECTED_REVIEW_REQUIRED.
        CRITICAL: Never auto-reroutes without explicit clinician review & confirmation.
        """
        db = get_database()
        now = datetime.now(timezone.utc)
        ref = await db.referrals.find_one({"referral_code": referral_code})
        if not ref:
            ref = await db.referrals.find_one({"ticket_code": referral_code})
        if not ref:
            token_clean = referral_code.strip()
            token_hash = hashlib.sha256(token_clean.encode("utf-8")).hexdigest()
            tkt = await db.tickets.find_one({"$or": [{"token_hash": token_hash}, {"ticket_code": token_clean}]})
            if tkt:
                ref = await db.referrals.find_one({"referral_code": tkt["referral_code"]})
        if not ref:
            raise ValueError(f"Rujukan dengan kode {referral_code} tidak ditemukan.")

        terminal_statuses = [ReferralStatus.COMPLETED.value, ReferralStatus.CANCELLED.value, ReferralStatus.EXPIRED.value]
        if ref.get("status") in terminal_statuses:
            raise ValueError(f"Rujukan dengan status {ref.get('status')} tidak dapat ditolak.")

        actual_ref_code = ref["referral_code"]

        # Update referral status
        update_fields = {
            "status": ReferralStatus.REJECTED_REVIEW_REQUIRED.value,
            "rejection_reason": rejection_reason,
            "rejected_by": officer_id or "PETUGAS_RS",
            "rejected_at": now,
            "hospital_rejected_code": hospital_code or ref.get("hospital_code"),
            "needs_fktp_review": True,
            "updated_at": now
        }
        await db.referrals.update_one({"referral_code": actual_ref_code}, {"$set": update_fields})

        # Cancel associated active ticket
        await db.tickets.update_many(
            {"referral_code": actual_ref_code, "status": TicketStatus.ACTIVE.value},
            {"$set": {"status": TicketStatus.CANCELLED.value, "cancelled_at": now, "cancel_reason": rejection_reason}}
        )

        # Release operational quota if not simulation
        if not ref.get("is_simulation") and ref.get("hospital_code") and ref.get("service_code"):
            await db.hospitals.update_one(
                {"code": ref["hospital_code"], "services.code": ref["service_code"]},
                {"$inc": {"services.$.quota_remaining": 1}}
            )

        # Audit Log
        await db.audit_logs.insert_one({
            "action": "REFERRAL_REJECTED_BY_HOSPITAL",
            "actor_role": ActorRole.PETUGAS_RS.value,
            "officer_id": officer_id or "PETUGAS_RS",
            "referral_code": actual_ref_code,
            "hospital_code": hospital_code or ref.get("hospital_code"),
            "reason": rejection_reason,
            "auto_reroute": False,
            "needs_fktp_review": True,
            "created_at": now
        })

        return {
            "success": True,
            "referral_code": actual_ref_code,
            "status": ReferralStatus.REJECTED_REVIEW_REQUIRED.value,
            "rejection_reason": rejection_reason,
            "rejected_at": now.isoformat(),
            "auto_reroute": False,
            "message": "Rujukan telah ditolak oleh fasilitas penerima. Memerlukan peninjauan kembali oleh dokter FKTP pengirim (tidak dilakukan pemindahan otomatis)."
        }

    @staticmethod
    async def approve_draft_referral(
        referral_code: str,
        doctor_name: Optional[str] = "dr. DPJP Perujuk",
        actor_role: Optional[str] = "DOKTER_FKTP"
    ) -> Dict[str, Any]:
        """
        Clinically approves a draft referral by DPJP / Doctor.
        Transitions status from DRAFT or REJECTED_REVIEW_REQUIRED to CLINICAL_APPROVED.
        """
        db = get_database()
        now = datetime.now(timezone.utc)
        ref = await db.referrals.find_one({"referral_code": referral_code})
        if not ref:
            ref = await db.referrals.find_one({"ticket_code": referral_code})
        if not ref:
            token_clean = referral_code.strip()
            token_hash = hashlib.sha256(token_clean.encode("utf-8")).hexdigest()
            tkt = await db.tickets.find_one({"$or": [{"token_hash": token_hash}, {"ticket_code": token_clean}]})
            if tkt:
                ref = await db.referrals.find_one({"referral_code": tkt["referral_code"]})
        if not ref:
            raise ValueError(f"Rujukan dengan kode {referral_code} tidak ditemukan.")

        allowed_prev = [ReferralStatus.DRAFT.value, ReferralStatus.REJECTED_REVIEW_REQUIRED.value]
        if ref.get("status") not in allowed_prev:
            raise ValueError(f"Hanya rujukan berstatus DRAFT atau REJECTED_REVIEW_REQUIRED yang dapat disahkan secara klinis. Status saat ini: {ref.get('status')}")

        actual_ref_code = ref["referral_code"]

        update_fields = {
            "status": ReferralStatus.CLINICAL_APPROVED.value,
            "approved_by_doctor": doctor_name or "dr. DPJP Perujuk",
            "doctor_approved_at": now,
            "needs_fktp_review": False,
            "updated_at": now
        }
        await db.referrals.update_one({"referral_code": actual_ref_code}, {"$set": update_fields})

        # Ensure ticket is ACTIVE
        await db.tickets.update_many(
            {"referral_code": actual_ref_code},
            {"$set": {"status": TicketStatus.ACTIVE.value}}
        )

        # Audit Log
        await db.audit_logs.insert_one({
            "action": "DRAFT_REFERRAL_CLINICALLY_APPROVED",
            "actor_role": actor_role or ActorRole.DOKTER_FKTP.value,
            "officer_id": doctor_name or "dr. DPJP Perujuk",
            "referral_code": actual_ref_code,
            "hospital_code": ref.get("hospital_code"),
            "created_at": now
        })

        return {
            "success": True,
            "referral_code": actual_ref_code,
            "status": ReferralStatus.CLINICAL_APPROVED.value,
            "approved_by": doctor_name or "dr. DPJP Perujuk",
            "approved_at": now.isoformat(),
            "message": "Draf rujukan telah disahkan secara klinis oleh dokter perujuk."
        }
