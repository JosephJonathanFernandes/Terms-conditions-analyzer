"""Retention sweep service tests."""

from datetime import datetime, timedelta, timezone
import uuid
import os
import shutil

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models.document import Document
from app.models.analysis import Analysis
from app.models.clause import Clause  # noqa: F401
from app.models.user import User  # noqa: F401
from app.services.retention_service import run_retention_sweep


def _utc(days_offset: int = 0) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days_offset)


@pytest.fixture
def db_session():
    """Unique file-based SQLite database per test."""
    path = f"test_retention_{uuid.uuid4().hex}.db"
    test_engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(bind=test_engine)
    TestSessionLocal = sessionmaker(bind=test_engine)
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Dispose the pool before unlinking; on Windows an open SQLite handle
        # keeps the file locked and leaves test artifacts behind.
        test_engine.dispose()
        try:
            os.unlink(path)
        except OSError:
            pass


def test_retention_disabled_when_zero(db_session):
    result = run_retention_sweep(db=db_session, retention_days=0)
    assert result["document_count"] == 0
    assert result["message"] == "Retention is disabled (DOCUMENT_RETENTION_DAYS <= 0)."


def test_retention_sweep_deletes_expired(db_session):
    old_doc = Document(
        filename="old_terms.txt",
        source_type="text",
        source_url=None,
        content_hash="old_hash_1",
        file_size=100,
        mime_type="text/plain",
        extracted_text="old content",
        status="extracted",
        retention_delete_at=_utc(-10),
    )
    db_session.add(old_doc)
    db_session.flush()

    old_analysis = Analysis(
        document_id=old_doc.id,
        status="completed",
        explanation_level="standard",
        llm_mode="rule-based",
        summary="old summary",
        risk_distribution_json='{"LOW": 1}',
    )
    db_session.add(old_analysis)

    new_doc = Document(
        filename="new_terms.txt",
        source_type="text",
        source_url=None,
        content_hash="new_hash_2",
        file_size=200,
        mime_type="text/plain",
        extracted_text="new content",
        status="extracted",
        retention_delete_at=_utc(10),
    )
    db_session.add(new_doc)
    db_session.commit()

    result = run_retention_sweep(db=db_session, retention_days=30)

    assert result["document_count"] == 1
    assert result["analysis_count"] == 1
    assert result["dry_run"] is False

    assert db_session.query(Document).filter(Document.id == old_doc.id).first() is None
    assert (
        db_session.query(Analysis).filter(Analysis.id == old_analysis.id).first()
        is None
    )
    assert (
        db_session.query(Document).filter(Document.id == new_doc.id).first()
        is not None
    )


def test_retention_sweep_dry_run(db_session):
    old_doc = Document(
        filename="old.txt",
        source_type="text",
        source_url=None,
        content_hash="old_hash",
        file_size=50,
        mime_type="text/plain",
        extracted_text="old",
        status="extracted",
        retention_delete_at=_utc(-5),
    )
    db_session.add(old_doc)
    db_session.commit()

    result = run_retention_sweep(db=db_session, retention_days=30, dry_run=True)

    assert result["dry_run"] is True
    assert result["document_count"] == 1
    assert (
        db_session.query(Document).filter(Document.id == old_doc.id).first()
        is not None
    )


def test_retention_sweep_no_expired(db_session):
    new_doc = Document(
        filename="new.txt",
        source_type="text",
        source_url=None,
        content_hash="new_hash",
        file_size=50,
        mime_type="text/plain",
        extracted_text="new",
        status="extracted",
        retention_delete_at=_utc(30),
    )
    db_session.add(new_doc)
    db_session.commit()

    result = run_retention_sweep(db=db_session, retention_days=30)

    assert result["document_count"] == 0
    assert result["analysis_count"] == 0


def test_retention_sweep_no_retention_date(db_session):
    """Document without retention_delete_at should not be deleted."""
    doc = Document(
        filename="no_retention.txt",
        source_type="text",
        source_url=None,
        content_hash="no_ret_hash",
        file_size=50,
        mime_type="text/plain",
        extracted_text="content",
        status="extracted",
        retention_delete_at=None,
    )
    db_session.add(doc)
    db_session.commit()

    result = run_retention_sweep(db=db_session, retention_days=30)

    assert result["document_count"] == 0
    assert db_session.query(Document).filter(Document.id == doc.id).first() is not None
