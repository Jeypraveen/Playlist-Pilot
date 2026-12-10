"""SQLite connection, transactions, migrations and seeding."""

import base64
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import ROOT

SCHEMA_VERSION = 3
MIGRATIONS: dict[int, Path] = {
    1: Path(__file__).with_name("schema.sql"),
    2: Path(__file__).with_name("migration_2.sql"),
    3: Path(__file__).with_name("migration_3.sql"),
}
SEED_FILE = ROOT / "data" / "seed.sql"
EMBEDDINGS_FILE = ROOT / "data" / "embeddings.sql"


def connect(path: str) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.create_function("unb64", 1, lambda s: base64.b64decode(s) if s else None)
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE ... COMMIT, rolling back on any error. Nested calls join."""
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def migrate(conn: sqlite3.Connection) -> None:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    if current > SCHEMA_VERSION:
        raise RuntimeError("Database was created by a newer version of the app.")
    for version in range(current + 1, SCHEMA_VERSION + 1):
        script = MIGRATIONS[version].read_text(encoding="utf-8")
        # executescript manages its own transaction; disable FK enforcement around
        # table-rebuild migrations, then re-enable and verify FK integrity.
        conn.executescript(
            f"PRAGMA foreign_keys = OFF;\nBEGIN;\n{script}\n"
            f"PRAGMA user_version = {version};\nCOMMIT;\nPRAGMA foreign_keys = ON;"
        )
        violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(f"Foreign key violation after migration {version}")


def seed(conn: sqlite3.Connection) -> None:
    """Safe to rerun: seed.sql uses INSERT OR IGNORE."""
    for path in (SEED_FILE, EMBEDDINGS_FILE):
        if path.exists():
            conn.executescript(f"BEGIN;\n{path.read_text(encoding='utf-8')}\nCOMMIT;")


def initialise(path: str) -> None:
    conn = connect(path)
    try:
        migrate(conn)
        seed(conn)
    finally:
        conn.close()
