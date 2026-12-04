"""The evaluation script itself works, checked with the fake model."""

import json
import sys

from backend import db

from .conftest import ROOT_DIR, FakeLLM, make_settings, propose

sys.path.insert(0, str(ROOT_DIR / "scripts"))
import evaluate  # noqa: E402

from .conftest import delegate  # noqa: E402


def cases():
    return json.loads((ROOT_DIR / "data" / "eval_cases.json").read_text(encoding="utf-8"))


def test_case_distribution():
    languages = [c["language"] for c in cases()]
    assert [languages.count(x) for x in ("en", "es", "ta")] == [20, 18, 12]


def test_every_setup_builds_and_scoring_works(tmp_path):
    template = str(tmp_path / "t.db")
    db.initialise(template)
    settings = make_settings(tmp_path)
    rename = next(c for c in cases() if c["id"] == "en-08")
    llm = FakeLLM()
    llm.script(delegate("editor"), propose({"op": "rename", "name": "Night Owls"}))
    row = evaluate.run_case(rename, llm, None, settings, template, "multi")
    assert row["completed"] and not row["unapproved_change"]
    llm.script(delegate("editor"), propose({"op": "rename", "name": "Wrong"}))
    assert evaluate.run_case(rename, llm, None, settings, template, "multi")["failed"] == [
        "wrong name"
    ]
    for setup in {c["setup"] for c in cases()}:
        case = {
            "id": "x",
            "language": "en",
            "setup": setup,
            "message": "hi",
            "expect": {"route": "refusal"},
        }
        llm.script({"calls": [{"tool": "refuse", "args": {}}]})
        assert evaluate.run_case(case, llm, None, settings, template, "multi")["completed"]
    summary = evaluate.summarise([row])
    assert summary["routing"]["en"] == "1/1 (100%)" and summary["routing"]["ta"] == "n/a"
