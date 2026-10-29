import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient, GEOSPHERE, ASCENDING
from app.config import settings

logger = logging.getLogger("peta_jkn.database")

class DatabaseManager:
    client: AsyncIOMotorClient = None
    db: AsyncIOMotorDatabase = None

db_manager = DatabaseManager()

async def connect_to_mongo():
    logger.info(f"Connecting to MongoDB at {settings.MONGODB_URI} (DB: {settings.MONGODB_DB_NAME})...")
    db_manager.client = AsyncIOMotorClient(settings.MONGODB_URI)
    db_manager.db = db_manager.client[settings.MONGODB_DB_NAME]
    
    # Ensure geospatial and query indexes
    try:
        await db_manager.db.hospitals.create_index([("location", GEOSPHERE)])
        await db_manager.db.hospitals.create_index([("code", ASCENDING)], unique=True)
        await db_manager.db.fktps.create_index([("code", ASCENDING)], unique=True)
        await db_manager.db.referrals.create_index([("referral_code", ASCENDING)], unique=True)
        await db_manager.db.referrals.create_index([("status", ASCENDING)])
        await db_manager.db.tickets.create_index([("token_hash", ASCENDING)], unique=True)
        await db_manager.db.tickets.create_index([("referral_id", ASCENDING)])
        await db_manager.db.audit_logs.create_index([("created_at", ASCENDING)])
        
        # Additive indexes for national directory & capacity snapshots
        await db_manager.db.facility_directory.create_index([("location", GEOSPHERE)])
        await db_manager.db.facility_directory.create_index([("code", ASCENDING)], unique=True)
        await db_manager.db.facility_directory.create_index([("facility_id", ASCENDING)], unique=True)
        await db_manager.db.facility_directory.create_index([("province", ASCENDING), ("regency_city", ASCENDING)])
        await db_manager.db.facility_directory.create_index([("hospital_class", ASCENDING)])
        await db_manager.db.facility_directory.create_index([("bpjs_contract_status", ASCENDING)])
        await db_manager.db.facility_services.create_index([("facility_id", ASCENDING), ("service_code", ASCENDING)])
        await db_manager.db.capacity_snapshots.create_index([("facility_id", ASCENDING)])
        await db_manager.db.capacity_snapshots.create_index([("data_mode", ASCENDING)])
        
        logger.info("MongoDB connected and indexes verified.")
    except Exception as e:
        logger.warning(f"Index creation warning: {e}")

async def close_mongo_connection():
    if db_manager.client:
        logger.info("Closing MongoDB connection...")
        db_manager.client.close()

def get_database() -> AsyncIOMotorDatabase:
    return db_manager.db

def get_sync_db():
    client = MongoClient(settings.MONGODB_URI)
    return client[settings.MONGODB_DB_NAME]
