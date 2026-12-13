import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", str(ROOT / "data"))).resolve()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://nudi:nudi_local_dev@localhost:5432/nudi",
)
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
MIN_RELEVANCE_SCORE = 0.38


def tenant_dir(tenant_id: str) -> Path:
    """Return a tenant-scoped local directory using a safe path component."""
    safe_id = "".join(c for c in tenant_id if c.isalnum() or c in "-_" )[:64]
    if not safe_id or safe_id != tenant_id:
        raise ValueError("tenant_id may contain only letters, numbers, '-' and '_'")
    path = DATA_DIR / safe_id
    path.mkdir(parents=True, exist_ok=True)
    return path
