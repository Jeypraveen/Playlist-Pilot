"""Create the database and seed the catalog. Safe to rerun."""

import _common  # noqa: F401

from backend import db
from backend.config import get_settings

if __name__ == "__main__":
    path = get_settings().database_path
    db.initialise(path)
    conn = db.connect(path)
    print(f"{path}: {conn.execute('SELECT COUNT(*) FROM songs').fetchone()[0]} songs")
    conn.close()
