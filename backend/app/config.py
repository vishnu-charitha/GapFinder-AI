import os
from dotenv import load_dotenv

# Base directory for the backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load environment variables from .env file in backend/ or root
env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
else:
    load_dotenv()

class Settings:
    PROJECT_NAME: str = "GapFinder AI"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    ENV: str = os.getenv("ENV", "development").lower()
    
    # Secret Key for JWT (must be explicitly set in production)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    if not SECRET_KEY:
        if ENV == "production":
            raise RuntimeError("SECRET_KEY environment variable must be set in production.")
        SECRET_KEY = "dev-only-insecure-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]
    
    # Storage Paths (defaults to local ./data; set DATA_DIR=/var/data on Render)
    BASE_DIR: str = BASE_DIR
    DATA_DIR: str = os.getenv("DATA_DIR", os.path.join(BASE_DIR, "data"))
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", os.path.join(DATA_DIR, "uploads"))
    CHROMA_DIR: str = os.getenv("CHROMA_DIR", os.path.join(DATA_DIR, "chromadb"))
    SQLITE_URL: str = os.getenv("SQLITE_URL", f"sqlite:///{os.path.join(DATA_DIR, 'gapfinder.db')}")
    
    # LLM & Embeddings
    # Accepts GEMINI_API_KEY or GOOGLE_API_KEY
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    DEFAULT_LLM_PROVIDER: str = "gemini"  # gemini, openrouter, or deterministic

    @property
    def is_ai_live(self) -> bool:
        """Returns True if a valid API key is present for live LLM operations."""
        return bool(self.GEMINI_API_KEY.strip() or self.OPENROUTER_API_KEY.strip())

settings = Settings()

# Ensure folders exist
os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_DIR, exist_ok=True)
