"""CLI entry point for the retention sweep.

Usage:
    python -m scripts.retention_sweep          # run sweep
    python -m scripts.retention_sweep --dry-run # preview what would be deleted
    python -m scripts.retention_sweep --retention-days 7 --dry-run  # custom retention
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Ensure the backend package is importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.models  # noqa: E402,F401  (register all models before queries)
from app.services.retention_service import run_retention_sweep  # noqa: E402
from app.config import settings  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("clauseclear.retention_sweep")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ClauseClear retention sweep — delete documents past retention date."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be deleted without deleting anything.",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=None,
        help="Override retention days (default: DOCUMENT_RETENTION_DAYS from .env).",
    )
    args = parser.parse_args()

    try:
        result = run_retention_sweep(
            retention_days=args.retention_days,
            dry_run=args.dry_run,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Retention sweep failed: %s", exc)
        return 1

    if result.get("dry_run"):
        logger.info(
            "DRY RUN: would delete %d document(s) and %d analysis(es).",
            result.get("documents_would_delete", 0),
            result.get("analyses_would_delete", 0),
        )
        for doc in result.get("documents", []):
            logger.info(
                "  - doc id=%s filename=%s retention_delete_at=%s",
                doc["id"],
                doc["filename"],
                doc["retention_delete_at"],
            )
    else:
        logger.info(
            "Sweep complete: deleted %d document(s) and %d analysis(es).",
            result.get("documents_deleted", 0),
            result.get("analyses_deleted", 0),
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
