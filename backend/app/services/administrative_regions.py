"""Read-only client for the national administrative-area reference service.

The service provides administrative names/codes only. It is not a source of
health-facility, BPJS-partnership, service, or live-capacity data.
"""

import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

try:
    import httpx
except ImportError:
    import httpx2 as httpx


BASE_URL = "https://wilayah.id/api"
CACHE_TTL_SECONDS = 24 * 60 * 60
REQUEST_TIMEOUT_SECONDS = 5.0
_snapshot: Dict[str, Any] | None = None
_snapshot_expires_at = 0.0
_snapshot_lock = asyncio.Lock()


async def _get_json(client: httpx.AsyncClient, path: str) -> Dict[str, Any]:
    response = await client.get(f"{BASE_URL}/{path}")
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError(f"Format data administratif tidak valid pada {path}")
    return payload


async def get_national_regions(db=None) -> Dict[str, Any]:
    """Return all provinces and regencies, cached in-process for 24 hours.

    Refresh is all-or-nothing. A partial upstream response is never presented
    as a complete national hierarchy.
    """
    global _snapshot, _snapshot_expires_at

    if _snapshot is not None and time.monotonic() < _snapshot_expires_at:
        return _snapshot

    async with _snapshot_lock:
        if _snapshot is not None and time.monotonic() < _snapshot_expires_at:
            return _snapshot

        try:
            timeout = httpx.Timeout(REQUEST_TIMEOUT_SECONDS)
            limits = httpx.Limits(max_connections=12, max_keepalive_connections=8)
            async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
                province_payload = await _get_json(client, "provinces.json")
                raw_provinces = province_payload["data"]
                if len(raw_provinces) != 38:
                    raise ValueError("Master wilayah tidak memuat 38 provinsi yang diharapkan")

                semaphore = asyncio.Semaphore(8)

                async def load_regencies(province: Dict[str, Any]) -> Dict[str, Any]:
                    code = str(province.get("code", ""))
                    if not code:
                        raise ValueError("Kode provinsi kosong pada master wilayah")
                    async with semaphore:
                        payload = await _get_json(client, f"regencies/{code}.json")
                    return {"province": province, "payload": payload}

                batches = await asyncio.gather(*(load_regencies(p) for p in raw_provinces))

            result: List[Dict[str, Any]] = []
            regency_total = 0
            updated_at = province_payload.get("meta", {}).get("updated_at")
            for batch in batches:
                province = batch["province"]
                cities = batch["payload"]["data"]
                if not cities:
                    raise ValueError(f"Daftar kabupaten/kota kosong untuk provinsi {province.get('name')}")
                regency_total += len(cities)
                result.append({
                    "code": str(province["code"]),
                    "name": str(province["name"]),
                    "regencies": [
                        {"code": str(city["code"]), "name": str(city["name"])}
                        for city in cities
                    ],
                })

            if regency_total < 500:
                raise ValueError("Master wilayah tidak memuat cakupan kabupaten/kota nasional")

            _snapshot = {
                "provinces": result,
                "updated_at": updated_at,
                "regency_count": regency_total,
                "provider": "Wilayah.id",
                "source_status": "UPSTREAM_REFRESH",
            }
            _snapshot_expires_at = time.monotonic() + CACHE_TTL_SECONDS
            if db is not None:
                try:
                    await db.administrative_region_snapshots.replace_one(
                        {"_id": "current"},
                        {"_id": "current", "snapshot": _snapshot,
                         "cached_at": datetime.now(timezone.utc)},
                        upsert=True,
                    )
                except Exception:
                    # The upstream result remains usable even when the local cache write fails.
                    pass
            return _snapshot
        except Exception:
            if db is not None:
                cached = await db.administrative_region_snapshots.find_one({"_id": "current"})
                if cached and cached.get("snapshot", {}).get("provinces"):
                    _snapshot = dict(cached["snapshot"])
                    _snapshot["source_status"] = "DATABASE_CACHE"
                    _snapshot_expires_at = time.monotonic() + CACHE_TTL_SECONDS
                    return _snapshot
            raise
