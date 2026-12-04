"""Delete the database and create it again. Asks first unless --yes is given."""

import sys
from pathlib import Path

import _common  # noqa: F401

from backend import db
from backend.config import get_settings

if __name__ == "__main__":
    path = get_settings().database_path
    if "--yes" not in sys.argv and input(f"Delete all data in {path}? [y/N] ").lower() != "y":
        sys.exit("Cancelled.")
    for suffix in ("", "-wal", "-shm"):
        Path(path + suffix).unlink(missing_ok=True)
    db.initialise(path)
    print("Database recreated.")
