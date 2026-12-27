"""Pytest configuration: test database + TestClient fixtures."""

import os
import tempfile
import sqlite3

import pytest
from fastapi.testclient import TestClient

_TEST_DB_PATH = None


def pytest_configure(config):
    global _TEST_DB_PATH
    _TEST_DB_PATH = tempfile.mktemp(suffix=".db")
    os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
    os.environ["APP_ENV"] = "testing"
    os.environ["DEBUG"] = "true"
    os.environ["RATE_LIMIT_INGEST"] = "10000"
    os.environ["RATE_LIMIT_ANALYZE"] = "10000"
    os.environ["RATE_LIMIT_CHAT"] = "10000"
    os.environ["RATE_LIMIT_DEFAULT"] = "10000"
    os.environ["RATE_LIMIT_HEALTH"] = "10000"

    import app.config as config_module

    config_module.get_settings.cache_clear()

    # Import all models so they're registered with Base.metadata
    from app.database.base import Base, engine
    from app.models.document import Document  # noqa: F401
    from app.models.analysis import Analysis  # noqa: F401
    from app.models.clause import Clause  # noqa: F401
    from app.models.user import User  # noqa: F401
    from app.models.share import AnalysisShare  # noqa: F401
    from app.models.watch import WatchedDocument, WatchEvent  # noqa: F401
    from app.models.preference import ReportPreference  # noqa: F401

    Base.metadata.create_all(bind=engine)


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def clean_db(client):
    """Remove all rows before a test so each test starts from a known state.

    Depends on ``client`` so the app startup has already created the tables.
    """
    from app.database.base import SessionLocal
    from app.models.clause import Clause
    from app.models.analysis import Analysis
    from app.models.document import Document
    from app.models.user import User
    from app.models.share import AnalysisShare
    from app.models.watch import WatchedDocument, WatchEvent
    from app.models.preference import ReportPreference

    db = SessionLocal()
    try:
        # Child rows first to satisfy foreign keys.
        db.query(ReportPreference).delete()
        db.query(WatchEvent).delete()
        db.query(WatchedDocument).delete()
        db.query(AnalysisShare).delete()
        db.query(Clause).delete()
        db.query(Analysis).delete()
        db.query(Document).delete()
        db.query(User).delete()
        db.commit()
    finally:
        db.close()
    yield


@pytest.fixture
def db_session(client):
    """Provide a clean session for each test (tables created by client fixture)."""
    from app.database.base import SessionLocal
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_database():
    yield
    try:
        os.remove(_TEST_DB_PATH)
    except OSError:
        pass
