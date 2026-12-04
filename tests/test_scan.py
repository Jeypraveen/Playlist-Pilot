"""The secret scanner catches keys and ignores empty placeholders."""

import sys

from .conftest import ROOT_DIR

sys.path.insert(0, str(ROOT_DIR / "scripts"))
import scan_secrets  # noqa: E402


def test_placeholders_pass_and_keys_are_reported_without_values():
    assert scan_secrets.scan("GEMINI_API_KEY=\nGROQ_API_KEY=\nGEMINI_MODEL=x\n", "f") == []
    # Assembled at run time so this file does not trip the scanner itself.
    fake = "gsk_" + "a1" * 16
    findings = scan_secrets.scan(f"GROQ_API_KEY={fake}\n", "f")
    assert findings and all(fake not in f for f in findings)
