"""Dry-run the fleet migration against a local demonstration database in memory.

Open the original read-only, never print private row contents and never attach
the real volume to the new server during a compatibility check.
"""

from contextlib import closing
from pathlib import Path
import sqlite3
import sys

MIGRATIONS = Path(__file__).resolve().parents[2] / "projects/shore/backend/migrations"


def inventory(db):
    """Return counts and existing publication flags without reading credentials."""
    records = {}
    for table in (
        "users",
        "sessions",
        "vessels",
        "devices",
        "events",
        "tasks",
        "credits",
    ):
        records[table] = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    records["tracks"], records["science"] = db.execute(
        "SELECT coalesce(sum(track_published),0), coalesce(sum(published),0) FROM events"
    ).fetchone()
    return records


def check(directory):
    """Verify the v3-to-v4 SQL upgrade preserves existing data and private rows."""
    path = (directory / "station.sqlite3").resolve(strict=True)
    with closing(sqlite3.connect(":memory:")) as db:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(db)
        if db.execute("SELECT demo FROM station WHERE id=1").fetchone() != (1,):
            raise ValueError("Expected a local demonstration volume")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (3, 4):
            raise ValueError("Expected current demonstration schema")
        before = inventory(db)
        db.execute("PRAGMA foreign_keys=ON")
        if version == 3:
            db.executescript((MIGRATIONS / "004.sql").read_text(encoding="utf8"))
            if db.execute(
                "SELECT count(*) FROM events WHERE received IS NOT NULL"
            ).fetchone()[0]:
                raise ValueError("Unexpected arrival times for previous records")
        if (
            db.execute("PRAGMA user_version").fetchone() != (4,)
            or inventory(db) != before
        ):
            raise ValueError("Station or publication inventory changed")
        if (
            db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("Inconsistent local demonstration")
        utc = db.execute(
            "SELECT unixepoch('now') + utc_offset FROM station WHERE id=1"
        ).fetchone()[0]
        eligible, expired = db.execute(
            "SELECT count(*) FILTER(WHERE expires > ?),count(*) FILTER(WHERE expires <= ?)"
            " FROM tasks WHERE state IN ('queued','received') AND kind IN ('command','activate')",
            (utc, utc),
        ).fetchone()
        print(
            f"Demonstration upgrade v{version} to v4 in memory passed. Existing publication flags and rows retained."
        )
        print(
            f"Events {before['events']} tasks {before['tasks']} UTC {utc} outstanding grants {eligible} expired {expired}"
        )
        if eligible:
            raise ValueError(
                "A short-lived command or activation is outstanding. Recheck after settlement."
            )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "usage: python3 tools/shore/check_upgrade.py LOCAL_DEMO_DIRECTORY"
        )
    check(Path(sys.argv[1]))
