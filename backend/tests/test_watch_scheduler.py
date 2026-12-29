"""Hosted watch scheduler: sweep behavior, loop resilience, and config."""

import asyncio

from app.config import Settings, validate_production_settings
from app.services import watch_scheduler


def _results():
    return [
        {"changed": True, "error": None, "event": {"change_type": "changed"}},
        {"changed": False, "error": None, "event": {"change_type": "first_check"}},
        {"changed": False, "error": "boom", "event": None},
    ]


def test_sweep_once_checks_due_watches_without_email_by_default(monkeypatch):
    calls = {}

    def fake_check_all(owner_id, due_only, limit):
        calls["args"] = (owner_id, due_only, limit)
        return _results()

    def fail_digest(results):  # pragma: no cover - must not be called
        raise AssertionError("digest must not run when email is disabled")

    monkeypatch.setattr(watch_scheduler, "check_all_watches", fake_check_all)
    monkeypatch.setattr(watch_scheduler, "send_watch_digests", fail_digest)

    summary = asyncio.run(watch_scheduler.run_watch_sweep_once(limit=7))

    assert calls["args"] == (None, True, 7)
    assert summary == {"checked": 3, "changed": 1, "errors": 1, "emailed": 0}


def test_sweep_once_sends_digests_when_email_enabled(monkeypatch):
    sent = {}

    monkeypatch.setattr(watch_scheduler, "check_all_watches", lambda *args: _results())

    def fake_digest(results):
        sent["results"] = results
        return 2

    monkeypatch.setattr(watch_scheduler, "send_watch_digests", fake_digest)

    summary = asyncio.run(watch_scheduler.run_watch_sweep_once(email_enabled=True))

    assert summary["emailed"] == 2
    assert len(sent["results"]) == 3


def test_scheduler_disabled_by_default():
    settings = Settings(_env_file=None)

    assert settings.watch_scheduler_enabled is False
    assert settings.watch_scheduler_email is False
    assert settings.watch_scheduler_interval_seconds >= 60


def test_production_warns_about_scheduler_with_multiple_workers():
    settings = Settings(
        _env_file=None,
        app_env="production",
        watch_scheduler_enabled=True,
        workers=4,
        ocr_enabled=False,
        llm_provider="ollama",
    )

    warnings = validate_production_settings(settings)

    assert any("Watch scheduler" in warning for warning in warnings)


def test_scheduler_loop_repeats_and_survives_failures():
    async def scenario():
        calls = {"count": 0}

        async def flaky_sweep():
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("first sweep fails")
            return {"checked": 0, "changed": 0, "errors": 0, "emailed": 0}

        task = asyncio.create_task(
            watch_scheduler.run_watch_scheduler(interval_seconds=0.01, sweep_once=flaky_sweep)
        )
        try:
            for _ in range(100):
                if calls["count"] >= 2:
                    break
                await asyncio.sleep(0.05)
            assert calls["count"] >= 2
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    asyncio.run(scenario())
