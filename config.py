import os
from pathlib import Path

from sqlalchemy.engine import make_url


BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)


def _load_env_file():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-me")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_DIR / 'travel.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FLIGHT_API_PROVIDER = os.environ.get("FLIGHT_API_PROVIDER", "duffel").lower()
    FLIGHT_API_KEY = os.environ.get("FLIGHT_API_KEY", "")
    FLIGHT_API_SECRET = os.environ.get("FLIGHT_API_SECRET", "")
    FLIGHT_API_BASE_URL = os.environ.get("FLIGHT_API_BASE_URL", "https://api.duffel.com").rstrip("/")
    FLIGHT_API_TIMEOUT_SECONDS = int(os.environ.get("FLIGHT_API_TIMEOUT_SECONDS", "10"))
    BUS_API_PROVIDER = os.environ.get("BUS_API_PROVIDER", "")
    BUS_API_KEY = os.environ.get("BUS_API_KEY", "")
    BUS_API_BASE_URL = os.environ.get("BUS_API_BASE_URL", "").rstrip("/")
    BUS_API_TIMEOUT_SECONDS = int(os.environ.get("BUS_API_TIMEOUT_SECONDS", "10"))
    GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")
class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


def is_formal_database_uri(uri):
    """Return whether a SQLAlchemy URI resolves to the production SQLite DB."""
    try:
        url = make_url(uri)
    except (TypeError, ValueError):
        return False
    if not url.drivername.startswith("sqlite") or not url.database:
        return False
    database_path = Path(url.database).expanduser()
    if not database_path.is_absolute():
        database_path = BASE_DIR / database_path
    return database_path.resolve() == (BASE_DIR / "database" / "travel.db").resolve()


def assert_safe_test_database(config):
    """Fail closed before a testing app can create or write a production DB."""
    testing = config.get("TESTING", False) if hasattr(config, "get") else getattr(config, "TESTING", False)
    uri = config.get("SQLALCHEMY_DATABASE_URI") if hasattr(config, "get") else getattr(config, "SQLALCHEMY_DATABASE_URI", None)
    if testing and is_formal_database_uri(
        uri
    ):
        raise RuntimeError(
            "Refusing to run tests against the production database/travel.db. "
            "Use TestingConfig or a temporary SQLite path."
        )
