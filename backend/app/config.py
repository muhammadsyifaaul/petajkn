import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "PETA-JKN Backend API"
    ENVIRONMENT: str = "development"
    PORT: int = 8009
    HOST: str = "0.0.0.0"
    
    # Database
    MONGODB_URI: str = "mongodb://127.0.0.1:27017"
    MONGODB_DB_NAME: str = "peta_jkn_db"
    
    # Google Maps & Routing
    GOOGLE_ROUTES_SERVER_KEY: str = ""
    GOOGLE_MAPS_API_KEY: str = ""  # Backwards compatibility fallback

    # Gemini Assistant (server-side only; never expose through VITE_ variables)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GEMINI_API_TIMEOUT_SECONDS: float = 20.0

    @property
    def effective_routes_server_key(self) -> str:
        """Prefers dedicated server key, falls back to generic key if provided."""
        return self.GOOGLE_ROUTES_SERVER_KEY.strip() or self.GOOGLE_MAPS_API_KEY.strip()

    @property
    def effective_gemini_key(self) -> str:
        """Prefers dedicated GEMINI_API_KEY, falls back to generic key if provided."""
        return self.GEMINI_API_KEY.strip() or self.GOOGLE_MAPS_API_KEY.strip()
    
    # Business Logic & Safeguards
    RESERVATION_TTL_MINUTES: int = 120
    SAFEGUARD_BOR_THRESHOLD: float = 85.0  # Cap at 85%
    SAFEGUARD_BOR_TARGET: float = 50.0     # Target for alternative
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:5175,http://127.0.0.1:5175,http://localhost:3000"
    
    # Security
    JWT_SECRET: str = "demo_peta_jkn_secret_key_change_in_production_2026"

    # SIRANAP Integration (Dual-Mode: Simulation by default, Official pluggable)
    SIRANAP_MODE: str = "simulation"  # "simulation" or "official"
    SIRANAP_ENABLED: bool = False      # Default False: official integration remains on standby
    SIRANAP_BASE_URL: str = "https://keslan.kemkes.go.id/app/siranap/"
    SIRANAP_CACHE_TTL_SECONDS: int = 900  # 15 minutes server-side cache
    SIRANAP_TIMEOUT_SECONDS: float = 5.0
    SIRANAP_RATE_LIMIT_DELAY_SECONDS: float = 2.0
    SIRANAP_STALE_THRESHOLD_HOURS: int = 24  # Mark data STALE if reported > 24 hours ago
    
    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()
