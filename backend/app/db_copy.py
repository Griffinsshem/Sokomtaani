"""One-time database copy, used to move production data to a new Postgres host.

How it works:
  * Set MIGRATE_TO_DATABASE_URL to the new database (e.g. Neon) while
    DATABASE_URL still points at the old one.
  * On start-up the app creates the schema in the target and copies every row,
    in foreign-key order, inside ONE transaction, then resets the id sequences
    and verifies the row counts match.
  * It only runs when the target is empty, so restarts never duplicate or
    overwrite data. Any failure is logged and the app keeps serving from the
    old database.
  * Afterwards: point DATABASE_URL at the new database and delete
    MIGRATE_TO_DATABASE_URL.
"""
import os

from sqlalchemy import create_engine, func, select, text

from app.extensions import db

# Parent tables first so foreign keys are satisfied.
COPY_ORDER = ["categories", "users", "listings", "favorites", "token_blocklist"]
ADVISORY_LOCK_ID = 727_001  # arbitrary, constant


def _normalise(url):
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def _redact(url):
    """host/db only, never credentials, for logs."""
    try:
        from sqlalchemy.engine import make_url

        u = make_url(url)
        return f"{u.get_backend_name()}://{u.host}/{u.database}"
    except Exception:
        return "<unparseable url>"


def copy_database_if_requested(app):
    target_url = os.environ.get("MIGRATE_TO_DATABASE_URL", "").strip()
    if not target_url:
        return

    target_url = _normalise(target_url)
    source_engine = db.engine
    if target_url == str(source_engine.url.render_as_string(hide_password=False)):
        app.logger.warning("db_copy.skipped reason=target_is_source")
        return

    log = app.logger
    target = create_engine(target_url, pool_pre_ping=True)
    tables = [db.metadata.tables[name] for name in COPY_ORDER]
    try:
        db.metadata.create_all(target)

        with target.begin() as dst:
            if target.dialect.name == "postgresql":
                # Only one worker/instance copies at a time.
                dst.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": ADVISORY_LOCK_ID})

            existing = {t.name: dst.execute(select(func.count()).select_from(t)).scalar() for t in tables}
            if any(existing[n] for n in ("users", "listings", "categories")):
                log.warning("db_copy.skipped reason=target_not_empty target=%s counts=%s", _redact(target_url), existing)
                return

            copied = {}
            with source_engine.connect() as src:
                for table in tables:
                    rows = [dict(r._mapping) for r in src.execute(select(table))]
                    if rows:
                        dst.execute(table.insert(), rows)
                    copied[table.name] = len(rows)

            if target.dialect.name == "postgresql":
                for table in tables:
                    dst.execute(text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table.name}), 0) + 1, false)"
                    ))

            verify = {t.name: dst.execute(select(func.count()).select_from(t)).scalar() for t in tables}
            if verify != copied:
                raise RuntimeError(f"row counts differ after copy: copied={copied} target={verify}")

        log.warning("db_copy.done target=%s rows=%s", _redact(target_url), copied)
    except Exception:
        log.exception("db_copy.failed target=%s (app keeps using DATABASE_URL)", _redact(target_url))
    finally:
        target.dispose()
