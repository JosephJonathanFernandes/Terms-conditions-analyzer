"""Saved report preference service.

Inputs are the current user's id plus the requested export format, rights
framework, and priority-lens selection. Outputs a deterministic dict of the
stored preference (or documented defaults when the user has not saved one).
No randomness, clock-dependent scoring, or LLM calls are involved; the only
timestamp is ``updated_at``, which records when the user last saved.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.models.preference import ReportPreference

REPORT_FORMATS = ("pdf", "txt", "json")
RIGHTS_FRAMEWORKS = ("gdpr", "ccpa", "lgpd", "pipeda")
LENS_PRIORITIES = ("privacy", "money", "disputes", "ownership", "exit")

DEFAULT_FORMAT = "pdf"
DEFAULT_LENS_PRIORITIES = list(LENS_PRIORITIES)


def normalize_lens_priorities(priorities: Iterable[str]) -> list[str]:
    """Return known lens priorities in canonical order, dropping duplicates."""
    requested = set(priorities)
    return [priority for priority in LENS_PRIORITIES if priority in requested]


def default_preferences() -> dict:
    """Return the defaults used when a user has saved nothing yet."""
    return {
        "default_format": DEFAULT_FORMAT,
        "rights_framework": None,
        "lens_priorities": list(DEFAULT_LENS_PRIORITIES),
        "updated_at": None,
    }


def serialize_preferences(preference: Optional[ReportPreference]) -> dict:
    if preference is None:
        return default_preferences()
    stored_priorities = [
        part for part in (preference.lens_priorities or "").split(",") if part
    ]
    priorities = normalize_lens_priorities(stored_priorities) or list(
        DEFAULT_LENS_PRIORITIES
    )
    return {
        "default_format": (
            preference.default_format
            if preference.default_format in REPORT_FORMATS
            else DEFAULT_FORMAT
        ),
        "rights_framework": (
            preference.rights_framework
            if preference.rights_framework in RIGHTS_FRAMEWORKS
            else None
        ),
        "lens_priorities": priorities,
        "updated_at": (
            preference.updated_at.isoformat() if preference.updated_at else None
        ),
    }


def get_report_preferences(db: Session, owner_id: int) -> dict:
    """Return one user's saved report defaults, or the documented defaults."""
    preference = (
        db.query(ReportPreference)
        .filter(ReportPreference.user_id == owner_id)
        .first()
    )
    return serialize_preferences(preference)


def set_report_preferences(
    db: Session,
    owner_id: int,
    *,
    default_format: str,
    rights_framework: Optional[str],
    lens_priorities: list[str],
) -> dict:
    """Validate and upsert one user's report defaults.

    Raises ``ValueError`` for an unknown format/framework or an empty/unknown
    priority selection; the API maps that to 422.
    """
    if default_format not in REPORT_FORMATS:
        raise ValueError("Unknown report format")
    if rights_framework is not None and rights_framework not in RIGHTS_FRAMEWORKS:
        raise ValueError("Unknown rights framework")
    unknown = [item for item in lens_priorities if item not in LENS_PRIORITIES]
    if unknown:
        raise ValueError(f"Unknown lens priority: {unknown[0]}")
    normalized = normalize_lens_priorities(lens_priorities)
    if not normalized:
        raise ValueError("Select at least one lens priority")

    preference = (
        db.query(ReportPreference)
        .filter(ReportPreference.user_id == owner_id)
        .first()
    )
    if preference is None:
        preference = ReportPreference(user_id=owner_id)
        db.add(preference)
    preference.default_format = default_format
    preference.rights_framework = rights_framework
    preference.lens_priorities = ",".join(normalized)
    preference.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(preference)
    return serialize_preferences(preference)
