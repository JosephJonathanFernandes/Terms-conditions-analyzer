"""CLI entry point for the watchlist sweep.

Re-fetches watched terms pages that are due, records change events, and
prints a summary. Intended for cron or Windows Task Scheduler.

Usage:
    python -m scripts.watch_sweep                 # check watches that are due
    python -m scripts.watch_sweep --force         # check every active watch
    python -m scripts.watch_sweep --owner-id 3    # limit to one account
    python -m scripts.watch_sweep --limit 100     # cap work per run
    python -m scripts.watch_sweep --email         # send opted-in digests
    python -m scripts.watch_sweep --json          # machine-readable output
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

# Ensure the backend package is importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.models  # noqa: E402,F401  (register all models before queries)
from app.services.email_service import send_watch_digests  # noqa: E402
from app.services.watch_service import check_all_watches  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("clauseclear.watch_sweep")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ClauseClear watch sweep: re-check watched terms pages."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Check every active watch, even if its interval has not elapsed.",
    )
    parser.add_argument(
        "--owner-id",
        type=int,
        default=None,
        help="Only check watches belonging to this user id.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of watches to check in this run (default: 50).",
    )
    parser.add_argument(
        "--email",
        action="store_true",
        help="Send digests to users who opted in to watch email alerts.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full result as JSON instead of a log summary.",
    )
    args = parser.parse_args()

    try:
        results = check_all_watches(
            owner_id=args.owner_id,
            due_only=not args.force,
            limit=max(1, args.limit),
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Watch sweep failed: %s", exc)
        return 1

    changed = sum(1 for item in results if item.get("changed"))
    first = sum(
        1
        for item in results
        if (item.get("event") or {}).get("change_type") == "first_check"
    )
    errors = sum(
        1
        for item in results
        if (item.get("event") or {}).get("change_type") == "error"
    )

    emailed = 0
    if args.email:
        try:
            emailed = send_watch_digests(results)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Watch email digests failed: %s", exc)

    if args.json:
        print(json.dumps(results, indent=2, default=str))
    else:
        logger.info(
            "Checked %d watch(es): %d changed, %d first snapshot(s), %d error(s).",
            len(results),
            changed,
            first,
            errors,
        )
        if args.email:
            logger.info("Sent %d watch digest email(s).", emailed)
        for item in results:
            watch = item.get("watch") or {}
            event = item.get("event") or {}
            if event.get("change_type") == "changed":
                logger.info("  changed: %s — %s", watch.get("url"), event.get("summary"))
            elif event.get("change_type") == "error":
                logger.warning("  error: %s — %s", watch.get("url"), event.get("summary"))
            elif event.get("change_type") == "first_check":
                logger.info("  baseline: %s", watch.get("url"))

    # A per-watch fetch failure is recorded as an event rather than raised, so
    # return success unless the sweep itself failed.
    return 0


if __name__ == "__main__":
    sys.exit(main())
