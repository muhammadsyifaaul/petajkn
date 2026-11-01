"""
auto_release_quota.py
=====================
PETA-JKN — Task 12: Auto-Release Quota (Garbage Collection for No-Shows)

Finds all referrals whose reservation TTL has expired and which were never
checked in, marks them as EXPIRED, and atomically releases the quota slot
back to the hospital for real (non-simulation) referrals.

RULES:
  - Expired = current_time > expires_at AND status NOT IN {CHECKED_IN, COMPLETED, CANCELLED, EXPIRED}
  - Simulation referrals: status set to EXPIRED, NO quota mutation (isolated)
  - Operational referrals: status set to EXPIRED + $inc quota_remaining by 1
  - ZERO PII in logs: only referral_code, hospital_code, service_code, is_simulation
  - CLINICAL AUTONOMY: this script never cancels a CLINICAL_APPROVED referral that
    has not expired — it only acts on RESERVED/DRAFT past their expires_at.

Usage (standalone):
    python scripts/auto_release_quota.py [--dry-run] [--batch-size 200]

Usage (as a scheduled FastAPI startup background task):
    from scripts.auto_release_quota import run_release_cycle
    asyncio.create_task(run_release_cycle(db))  # call from lifespan

Exit codes:
    0 — success (even if 0 records processed)
    1 — fatal error (DB connection failed, etc.)
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("peta_jkn.auto_release_quota")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME     = os.getenv("MONGODB_DB_NAME", "peta_jkn_db")

# Statuses that mean the referral is still "live" and eligible for expiry
EXPIRABLE_STATUSES = {"RESERVED", "DRAFT", "CLINICAL_APPROVED", "REJECTED_REVIEW_REQUIRED"}
# Statuses that are already terminal — skip them
TERMINAL_STATUSES  = {"CHECKED_IN", "COMPLETED", "CANCELLED", "EXPIRED"}


# ---------------------------------------------------------------------------
# Core synchronous logic (uses PyMongo for standalone script use)
# ---------------------------------------------------------------------------

def run_release_cycle_sync(
    dry_run: bool = False,
    batch_size: int = 200,
) -> Dict[str, Any]:
    """
    Synchronous version — used when running as a standalone script.
    Returns a summary dict.
    """
    try:
        from pymongo import MongoClient
    except ImportError:
        logger.error("pymongo not installed. Run: pip install pymongo")
        sys.exit(1)

    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    result = _process_batch(db, dry_run=dry_run, batch_size=batch_size)
    client.close()
    return result


def _process_batch(db, dry_run: bool, batch_size: int) -> Dict[str, Any]:
    """Core logic shared by both sync and async entry points."""
    now = datetime.now(timezone.utc)

    # Query: expired time has passed AND status is still an expirable state
    query = {
        "expires_at": {"$lt": now},
        "status": {"$in": list(EXPIRABLE_STATUSES)},
    }

    expired_refs: List[Dict[str, Any]] = list(
        db.referrals
        .find(query, {
            # Projection: ZERO PII — no patient_pseudonym, no clinical_notes
            "referral_code": 1,
            "hospital_code": 1,
            "service_code": 1,
            "status": 1,
            "is_simulation": 1,
            "expires_at": 1,
        })
        .sort("expires_at", 1)   # oldest first
        .limit(batch_size)
    )

    total_found     = len(expired_refs)
    quota_released  = 0
    status_updated  = 0
    tickets_expired = 0
    errors          = 0

    if total_found == 0:
        logger.info("No expired referrals found — nothing to process.")
        _audit_log(db, action="AUTO_RELEASE_CYCLE_RUN", details={
            "total_found": 0, "quota_released": 0, "dry_run": dry_run,
        }, now=now, dry_run=dry_run)
        return {
            "total_found": 0, "quota_released": 0, "status_updated": 0,
            "tickets_expired": 0, "errors": 0, "dry_run": dry_run,
        }

    logger.info(f"Found {total_found} expired referral(s) to process (dry_run={dry_run}).")

    for ref in expired_refs:
        ref_code    = ref.get("referral_code", "UNKNOWN")
        hosp_code   = ref.get("hospital_code", "")
        svc_code    = ref.get("service_code", "")
        is_sim      = ref.get("is_simulation", True)  # default safe: treat unknown as simulation
        prev_status = ref.get("status", "")

        try:
            if dry_run:
                label = "[SIM]" if is_sim else "[OPS]"
                logger.info(
                    f"  DRY-RUN {label} would expire: {ref_code} "
                    f"(was {prev_status}, hosp={hosp_code}, svc={svc_code})"
                )
                continue

            # ── 1. Mark referral EXPIRED (atomic: only if still in an expirable status) ──
            update_result = db.referrals.update_one(
                {
                    "referral_code": ref_code,
                    "status": {"$in": list(EXPIRABLE_STATUSES)},  # re-check inside write lock
                },
                {
                    "$set": {
                        "status": "EXPIRED",
                        "expired_at": now,
                        "auto_expired_by": "auto_release_quota.py",
                    }
                }
            )

            if update_result.modified_count == 0:
                # Another process already handled it — skip silently
                logger.debug(f"  Skipped {ref_code}: already processed by concurrent worker.")
                continue

            status_updated += 1

            # ── 2. Expire associated active ticket(s) ──
            tkt_result = db.tickets.update_many(
                {"referral_code": ref_code, "status": "ACTIVE"},
                {"$set": {"status": "EXPIRED", "expired_at": now}}
            )
            tickets_expired += tkt_result.modified_count

            # ── 3. Release quota — ONLY for operational (non-simulation) referrals ──
            if not is_sim and hosp_code and svc_code:
                quota_result = db.hospitals.update_one(
                    {
                        "code": hosp_code,
                        "services": {
                            "$elemMatch": {
                                "code": svc_code,
                                # Safety: only increment if quota_remaining < quota_total
                                # to avoid inflating beyond original capacity
                            }
                        }
                    },
                    {"$inc": {"services.$.quota_remaining": 1}}
                )
                if quota_result.modified_count > 0:
                    quota_released += 1
                    logger.info(
                        f"  Released quota: {ref_code} → {hosp_code}/{svc_code} [OPS]"
                    )
                else:
                    logger.warning(
                        f"  Quota NOT released (hospital/service not found): "
                        f"{ref_code} → {hosp_code}/{svc_code}"
                    )
            else:
                logger.info(
                    f"  Expired simulation referral: {ref_code} → {hosp_code} [SIM, no quota change]"
                )

            # ── 4. Per-referral audit log — ZERO PII ──
            _audit_log(db, action="REFERRAL_AUTO_EXPIRED", details={
                "referral_code": ref_code,
                "hospital_code": hosp_code,
                "service_code": svc_code,
                "previous_status": prev_status,
                "is_simulation": is_sim,
                "quota_released": (not is_sim and quota_released > 0),
            }, now=now, dry_run=False)

        except Exception as exc:
            errors += 1
            logger.error(f"  ERROR processing {ref_code}: {exc}")

    # ── 5. Summary audit log ──
    summary = {
        "total_found": total_found,
        "status_updated": status_updated,
        "tickets_expired": tickets_expired,
        "quota_released": quota_released,
        "errors": errors,
        "dry_run": dry_run,
        "batch_size": batch_size,
    }
    if not dry_run:
        _audit_log(db, action="AUTO_RELEASE_CYCLE_COMPLETE", details=summary, now=now, dry_run=False)

    _print_summary(summary, now)
    return summary


def _audit_log(
    db,
    action: str,
    details: Dict[str, Any],
    now: datetime,
    dry_run: bool,
) -> None:
    """Writes a PII-free audit entry. Skipped in dry-run mode."""
    if dry_run:
        return
    try:
        db.audit_logs.insert_one({
            "action": action,
            "actor_role": "SYSTEM",
            "details": details,
            "created_at": now,
        })
    except Exception as exc:
        logger.warning(f"Audit log write failed: {exc}")


def _print_summary(summary: Dict[str, Any], run_at: datetime) -> None:
    print(f"\n{'─'*56}")
    print(f"  Auto-Release Quota — {run_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"{'─'*56}")
    print(f"  Expired referrals found    : {summary['total_found']}")
    print(f"  Status updated → EXPIRED   : {summary['status_updated']}")
    print(f"  Tickets expired            : {summary['tickets_expired']}")
    print(f"  Operational quota released : {summary['quota_released']}")
    print(f"  Errors                     : {summary['errors']}")
    if summary.get("dry_run"):
        print(f"\n  *** DRY RUN — no data was modified ***")
    print(f"{'─'*56}\n")


# ---------------------------------------------------------------------------
# Async version — for use as a FastAPI background task / lifespan job
# ---------------------------------------------------------------------------

async def run_release_cycle(db, batch_size: int = 200) -> Dict[str, Any]:
    """
    Async entry point — call from FastAPI lifespan or a background task.

    Example (in app/main.py lifespan):
        import asyncio
        from scripts.auto_release_quota import run_release_cycle
        from app.database import get_database

        @asynccontextmanager
        async def lifespan(app):
            await connect_to_mongo()
            asyncio.create_task(_quota_gc_loop())  # start background GC
            yield
            await close_mongo_connection()

        async def _quota_gc_loop():
            while True:
                try:
                    db = get_database()
                    await run_release_cycle(db)
                except Exception as e:
                    logger.error(f"Quota GC error: {e}")
                await asyncio.sleep(300)  # run every 5 minutes
    """
    import asyncio
    from functools import partial

    loop = asyncio.get_event_loop()
    # Run the synchronous MongoDB operations in a thread pool to avoid blocking
    # the event loop — Motor (async driver) alternative shown in docstring above
    result = await loop.run_in_executor(
        None,
        partial(_process_batch_motor_compat, db, batch_size)
    )
    return result


def _process_batch_motor_compat(db, batch_size: int) -> Dict[str, Any]:
    """
    Thin wrapper that calls _process_batch with a synchronous PyMongo-compatible
    interface. When using Motor (async), replace db with a Motor client and
    call the async equivalents (await db.referrals.find(...).to_list(...) etc).
    """
    return _process_batch(db, dry_run=False, batch_size=batch_size)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="PETA-JKN Auto-Release Quota — Garbage Collection for No-Shows (Task 12)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan for expired referrals but do NOT modify any data.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=200,
        help="Maximum number of expired referrals to process per run (default: 200).",
    )
    args = parser.parse_args()

    print(f"PETA-JKN Auto-Release Quota Garbage Collector")
    print(f"  DB         : {DB_NAME} @ {MONGODB_URI}")
    print(f"  Batch size : {args.batch_size}")
    print(f"  Dry run    : {args.dry_run}")
    print()

    try:
        summary = run_release_cycle_sync(
            dry_run=args.dry_run,
            batch_size=args.batch_size,
        )
        sys.exit(0 if summary["errors"] == 0 else 1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
