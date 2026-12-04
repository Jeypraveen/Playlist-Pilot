"""Fail if anything looking like a key is in the project files or Git history.

Prints locations only, never the matched value.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
}
PATTERNS = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}|\bAQ\.[0-9A-Za-z_\-]{30,}"),
    "Groq API key": re.compile(r"gsk_[0-9A-Za-z]{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "filled key setting": re.compile(
        r"^\+?[ \t]*(?:GEMINI|GROQ|ADMIN)_API_KEY[ \t]*[=:][ \t]*[\"']?[0-9A-Za-z_\-.]{12,}", re.M
    ),
}


def scan(text: str, where: str) -> list[str]:
    return [
        f"{where}:{text.count(chr(10), 0, match.start()) + 1}: possible {label}"
        for label, pattern in PATTERNS.items()
        for match in pattern.finditer(text)
    ]


def main() -> int:
    findings = []
    for path in ROOT.rglob("*"):
        parts = path.relative_to(ROOT).parts
        if not path.is_file() or SKIP_DIRS & set(parts) or path.name == ".env":
            continue
        findings += scan(path.read_text(encoding="utf-8", errors="ignore"), "/".join(parts))
    if (ROOT / ".git").exists():
        history = subprocess.run(
            ["git", "-C", str(ROOT), "log", "-p", "--all"],
            capture_output=True,
            text=True,
            errors="ignore",
            check=True,
        ).stdout
        findings += scan(history, "git-history")
        tracked = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", ".env"], capture_output=True, text=True, check=True
        ).stdout.strip()
        if tracked:
            findings.append(".env is tracked by Git")
    for finding in findings:
        print(finding)
    if findings:
        print("\nIf a real key was committed or shared: REVOKE it now and create a new one.")
        return 1
    print("No secrets found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
