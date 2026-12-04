"""Build playlist-pilot.zip from an allow-list, after a clean secret scan."""

import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = [
    "backend",
    "frontend",
    "data",
    "tests",
    "scripts",
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "render.yaml",
    ".env.example",
    ".gitignore",
    ".python-version",
    "README.md",
    "HANDOFF.md",
    "PLAN.md",
]
SKIP = {"__pycache__"}
SUFFIXES = {".db", ".db-wal", ".db-shm", ".pyc"}

if __name__ == "__main__":
    if subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_secrets.py")]).returncode:
        sys.exit("Not packaged: fix the secret scan first.")
    target = ROOT / "dist" / "playlist-pilot.zip"
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in INCLUDE:
            entry = ROOT / name
            for path in [entry] if entry.is_file() else sorted(entry.rglob("*")):
                if (
                    path.is_file()
                    and not SKIP & set(path.parts)
                    and path.suffix not in SUFFIXES
                    and path.name != ".env"
                ):
                    archive.write(path, Path("playlist-pilot") / path.relative_to(ROOT))
    print(target)
