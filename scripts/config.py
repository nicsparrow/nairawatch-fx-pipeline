"""Shared paths, pipeline thresholds, and database connection settings."""

# Import path and environment utilities used by the shared configuration.
from pathlib import Path
import os

# Resolve storage locations and pipeline constants from the environment and module defaults.
BASE_DIR = Path(os.getenv("NAIRAWATCH_BASE_DIR", "/opt/airflow"))
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CURRENCIES = ("USD", "GBP", "EUR", "CNY")
LOOKBACK_DAYS = 60
REQUEST_TIMEOUT = 20
MAX_RETRIES = 3
JUMP_THRESHOLD_PCT = 10.0

def db_url():
    """Build the PostgreSQL SQLAlchemy URL from the required environment values."""
    # Compose the SQLAlchemy PostgreSQL URL from required credentials and optional host settings.
    return (
        f"postgresql+psycopg2://{os.environ['NAIRAWATCH_USER']}:"
        f"{os.environ['NAIRAWATCH_PASSWORD']}@{os.getenv('NAIRAWATCH_HOST','postgres_nairawatch')}:"
        f"{os.getenv('NAIRAWATCH_PORT','5432')}/{os.environ['NAIRAWATCH_DB']}"
    )
