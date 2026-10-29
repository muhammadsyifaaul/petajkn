import pytest
from pymongo import MongoClient
from app.config import settings

@pytest.fixture(autouse=True)
def reset_test_quotas():
    """Ensure hospital simulation quotas have slots for tests that verify unlocked referrals."""
    try:
        client = MongoClient(settings.MONGODB_URI)
        db = client[settings.MONGODB_DB_NAME]
        db.hospitals.update_one(
            {"code": "RS-KDS-02", "services.code": "POLI_JANTUNG"},
            {"$set": {"services.$.quota_remaining": 18}}
        )
        db.hospitals.update_one(
            {"code": "RS-KDS-02", "services.code": "POLI_PENYAKIT_DALAM"},
            {"$set": {"services.$.quota_remaining": 18}}
        )
    except Exception:
        pass
    yield
