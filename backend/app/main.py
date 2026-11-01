import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection
from app.routers import faskes, referrals, tickets, audit, directory, assistant, siranap, risk_dashboard

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("peta_jkn.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"Starting {settings.APP_NAME} on port {settings.PORT}...")
    await connect_to_mongo()
    yield
    # Shutdown
    logger.info(f"Shutting down {settings.APP_NAME}...")
    await close_mongo_connection()

app = FastAPI(
    title=settings.APP_NAME,
    description="Precision & Automated Lock Referral System (PETA-JKN) Backend Decision Support API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware (allows React frontend on port 5175 & 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(faskes.router)
app.include_router(referrals.router)
app.include_router(tickets.router)
app.include_router(audit.router)
app.include_router(directory.router)
app.include_router(assistant.router)
app.include_router(siranap.router)
app.include_router(risk_dashboard.router)

@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "status": "RUNNING",
        "port": settings.PORT,
        "database": settings.MONGODB_DB_NAME,
        "docs_url": "/docs",
        "safeguard_bor_threshold": f"{settings.SAFEGUARD_BOR_THRESHOLD}%",
        "reservation_ttl_minutes": settings.RESERVATION_TTL_MINUTES
    }

@app.get("/api/health")
async def health_check():
    from app.database import get_database
    from app.services.routing import check_google_maps_health
    import time
    
    db = get_database()
    db_status = "DISCONNECTED"
    ping_ms = None
    collection_stats = {}
    
    if db is not None:
        try:
            t0 = time.time()
            # Command ping to verify live connection
            await db.command("ping")
            ping_ms = round((time.time() - t0) * 1000, 2)
            db_status = "CONNECTED"
            
            # Fetch document counts
            fktp_count = await db.fktps.count_documents({})
            hosp_count = await db.hospitals.count_documents({})
            ref_count = await db.referrals.count_documents({})
            tick_count = await db.tickets.count_documents({})
            audit_count = await db.audit_logs.count_documents({})
            
            collection_stats = {
                "fktps": fktp_count,
                "hospitals": hosp_count,
                "referrals": ref_count,
                "tickets": tick_count,
                "audit_logs": audit_count
            }
        except Exception as e:
            db_status = f"ERROR: {str(e)}"
    
    gmaps_health = await check_google_maps_health()

    return {
        "status": "ok",
        "database": "connected" if db_status == "CONNECTED" else "disconnected",
        "health": "HEALTHY" if db_status == "CONNECTED" else "DEGRADED",
        "app": settings.APP_NAME,
        "environment": "PROTOTYPE / DEMO HEALTHKATHON 2026",
        "port": settings.PORT,
        "database_details": {
            "name": settings.MONGODB_DB_NAME,
            "status": db_status,
            "ping_ms": ping_ms,
            "collections": collection_stats
        },
        "google_maps": gmaps_health,
        "safeguards": {
            "bor_threshold": f"{settings.SAFEGUARD_BOR_THRESHOLD}%",
            "reservation_ttl_minutes": settings.RESERVATION_TTL_MINUTES,
            "single_use_qr": True,
            "zero_pii_token": True
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
