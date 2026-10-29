import abc
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from app.database import get_database
from app.schemas.domain import CapacityUpdateRequest

class ICapacityAdapter(abc.ABC):
    """
    Abstract contract for Bed Capacity and Poliklinik Quota Provider.
    Decouples prototype database updates from future live SIMRS HL7 FHIR or SISRUTE API bridges.
    """

    @abc.abstractmethod
    async def get_hospital_capacity(self, hospital_code: str) -> Optional[Dict[str, Any]]:
        """Retrieves real-time bed count, BOR, and service quotas for a hospital."""
        pass

    @abc.abstractmethod
    async def update_capacity(self, req: CapacityUpdateRequest) -> Dict[str, Any]:
        """Updates bed occupancy or specific poliklinik quota."""
        pass


class MongoCapacityAdapter(ICapacityAdapter):
    """Local MongoDB implementation of capacity and BOR management."""

    async def get_hospital_capacity(self, hospital_code: str) -> Optional[Dict[str, Any]]:
        db = get_database()
        hosp = await db.hospitals.find_one({"code": hospital_code})
        if not hosp:
            return None
        return {
            "code": hosp.get("code"),
            "name": hosp.get("name"),
            "total_beds": hosp.get("total_beds", 0),
            "occupied_beds": hosp.get("occupied_beds", 0),
            "bor": hosp.get("bor", 0.0),
            "services": hosp.get("services", []),
            "updated_at": hosp.get("updated_at"),
            "data_source": hosp.get("data_source", "Data Simulasi PETA-JKN")
        }

    async def update_capacity(self, req: CapacityUpdateRequest) -> Dict[str, Any]:
        db = get_database()
        now = datetime.now(timezone.utc)
        
        hosp = await db.hospitals.find_one({"code": req.hospital_code})
        if not hosp:
            raise ValueError("Rumah sakit tidak ditemukan.")
            
        update_fields: Dict[str, Any] = {"updated_at": now}
        
        total_beds = req.total_beds if req.total_beds is not None else hosp.get("total_beds", 100)
        occupied_beds = req.occupied_beds if req.occupied_beds is not None else hosp.get("occupied_beds", 0)
        
        if req.bor_percentage is not None:
            bor = float(req.bor_percentage)
            occupied_beds = int(round((bor / 100.0) * total_beds))
        else:
            bor = round((occupied_beds / float(total_beds)) * 100.0, 1) if total_beds > 0 else 0.0
            
        update_fields["total_beds"] = total_beds
        update_fields["occupied_beds"] = occupied_beds
        update_fields["bor"] = bor
        
        if req.service_code and req.quota_remaining is not None:
            await db.hospitals.update_one(
                {"code": req.hospital_code, "services.code": req.service_code},
                {"$set": {"services.$.quota_remaining": req.quota_remaining, "updated_at": now}}
            )
            
        await db.hospitals.update_one(
            {"code": req.hospital_code},
            {"$set": update_fields}
        )
        
        updated_hosp = await db.hospitals.find_one({"code": req.hospital_code})
        return {
            "hospital_code": req.hospital_code,
            "bor": updated_hosp.get("bor"),
            "occupied_beds": updated_hosp.get("occupied_beds"),
            "total_beds": updated_hosp.get("total_beds"),
            "updated_at": updated_hosp.get("updated_at")
        }


class SimrsCapacityAdapterMock(ICapacityAdapter):
    """
    Mock adapter representing live SIMRS / SISRUTE Webhook or FHIR Observation endpoint.
    Marked as mock/blueprint; not active until hospital SIMRS endpoints are configured.
    """

    async def get_hospital_capacity(self, hospital_code: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError("Koneksi live SIMRS / SISRUTE memerlukan lisensi integrasi faskes.")

    async def update_capacity(self, req: CapacityUpdateRequest) -> Dict[str, Any]:
        raise NotImplementedError("Pembaruan ke SIMRS live memerlukan izin write API SIMRS.")


_default_capacity_adapter: ICapacityAdapter = MongoCapacityAdapter()

def get_capacity_adapter() -> ICapacityAdapter:
    """Dependency provider for Capacity Adapter."""
    return _default_capacity_adapter
