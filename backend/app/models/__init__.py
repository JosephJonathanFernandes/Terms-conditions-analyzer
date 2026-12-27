"""SQLAlchemy models package.

Importing this package registers every model with ``Base.metadata`` and
resolves string-based relationships. Scripts and CLIs that use the services
without importing the FastAPI app should import ``app.models`` first.
"""

from app.models.user import User  # noqa: F401
from app.models.document import Document  # noqa: F401
from app.models.analysis import Analysis  # noqa: F401
from app.models.clause import Clause  # noqa: F401
from app.models.share import AnalysisShare  # noqa: F401
from app.models.watch import WatchedDocument, WatchEvent  # noqa: F401
from app.models.preference import ReportPreference  # noqa: F401

__all__ = [
    "User",
    "Document",
    "Analysis",
    "Clause",
    "AnalysisShare",
    "WatchedDocument",
    "WatchEvent",
    "ReportPreference",
]
