---
name: db-migration
description: Create and verify an Alembic migration in ClauseClear after a SQLAlchemy model change, including model registration, upgrade/downgrade symmetry, and SQLite-safe operations. Use when adding a table, column, index, or constraint.
---

# Database migration

Alembic runs from `backend/`, reads `DATABASE_URL` through `app.config.settings`, and autogenerates against `Base.metadata`.

## Checklist

1. Change the model in `backend/app/models/<name>.py`.
2. Register it in all three places:
   - `backend/app/models/__init__.py` (import and `__all__`)
   - `backend/alembic/env.py` (so autogenerate sees it)
   - `backend/tests/conftest.py` (so the test schema creates it)
3. Generate from `backend/`:

   ```powershell
   python -m alembic revision --autogenerate -m "add watch email notifications"
   ```

4. Open the generated file in `backend/alembic/versions/` and check:
   - revision id and `down_revision` chain to the current head
   - `upgrade()` creates exactly the intended objects
   - `downgrade()` actually reverses them (drop index/table or drop column)
   - server defaults are explicit; a new non-nullable column needs a default or a backfill
5. Apply and verify from `backend/`:

   ```powershell
   python -m alembic upgrade head
   python -m alembic downgrade -1
   python -m alembic upgrade head
   ```

6. Run `python -m pytest tests/ -q`.
7. CI runs pytest only (tests build the schema from `Base.metadata`), not Alembic, so the local upgrade/downgrade round-trip is the real migration check.

## SQLite rules

- SQLite has limited `ALTER TABLE`. Prefer nullable columns; for renames or constraint changes, create a new table, copy rows, drop the old one, and rename inside the migration.
- `env.py` configures `compare_type=True` and `compare_server_default=True`, so autogenerate can surface unrelated diffs. Do not "clean up" diffs you did not intend.
- `backend/clauseclear.db` is local data, not source. Never commit it.

## Do not

- Edit an already-applied migration on `main`; add a new revision.
- Use `Base.metadata.create_all()` as a substitute for a migration in app code.
- Break the `<hash>_<slug>` revision naming used by existing files.
