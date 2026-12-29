"""Hosted in-process scheduler for due watch checks.

The scheduler reuses the same sweep as the ``watch_sweep`` CLI
(:func:`app.services.watch_service.check_all_watches` plus optional email
digests) so a single-server deployment does not need cron to keep watches
fresh. It is disabled by default; enable it with
``WATCH_SCHEDULER_ENABLED=true``. Run only one process with it enabled:
with multiple workers each worker would schedule its own sweep.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from app.services.email_service import send_watch_digests
from app.services.watch_service import check_all_watches

logger = logging.getLogger("clauseclear.watch_scheduler")


async def run_watch_sweep_once(*, email_enabled: bool = False, limit: int = 50) -> dict:
    """Run one due-watch sweep. Returns a small summary dict."""
    results = await asyncio.to_thread(check_all_watches, None, True, max(1, limit))
    emailed = 0
    if email_enabled and results:
        emailed = await asyncio.to_thread(send_watch_digests, results)
    changed = sum(1 for item in results if item.get("changed"))
    errors = sum(
        1
        for item in results
        if item.get("error") or (item.get("event") or {}).get("change_type") == "error"
    )
    if results:
        logger.info(
            "Watch sweep checked %d watch(es): %d changed, %d error(s), %d digest(s) emailed.",
            len(results),
            changed,
            errors,
            emailed,
        )
    return {"checked": len(results), "changed": changed, "errors": errors, "emailed": emailed}


async def run_watch_scheduler(
    *,
    interval_seconds: float,
    email_enabled: bool = False,
    limit: int = 50,
    sweep_once: Callable[[], Awaitable[dict]] | None = None,
) -> None:
    """Run sweeps forever: one immediately, then one per interval.

    A failed sweep is logged and never stops the loop. Cancelling the
    surrounding task (app shutdown) ends the loop promptly.
    """
    interval = max(0.01, float(interval_seconds))
    sweep = sweep_once or (lambda: run_watch_sweep_once(email_enabled=email_enabled, limit=limit))
    while True:
        try:
            await sweep()
        except Exception:  # noqa: BLE001 - a bad sweep must not kill the scheduler
            logger.exception("Watch scheduler sweep failed; continuing.")
        await asyncio.sleep(interval)
