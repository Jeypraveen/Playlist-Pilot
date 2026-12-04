"""Shared fixtures. No test needs a key or the network."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app

ROOT_DIR = Path(__file__).resolve().parent.parent


class FakeLLM:
    """Returns scripted replies in order and records what it was asked."""

    def __init__(self):
        self.replies: list = []
        self.prompts: list[tuple[str, str]] = []

    def script(self, *replies):
        self.replies.extend(replies)

    def generate(self, system: str, user: str) -> dict:
        self.prompts.append((system, user))
        assert self.replies, "the fake LLM was called more often than scripted"
        reply = self.replies.pop(0)
        if callable(reply):
            reply = reply(json.loads(user)["data"])
        if isinstance(reply, Exception):
            raise reply
        return reply


def call(tool, /, **args):
    return {"tool": tool, "args": args}


def calls(*items, **extra):
    return {"calls": list(items), **extra}


def delegate(worker):
    return calls(call(worker, task="do it"))


def found_ids(data) -> list[int]:
    return [
        s["id"]
        for o in data["observations"]
        if o["tool"] == "search_catalog"
        for s in o["result"]["songs"]
    ]


def propose_found(count=5, name="Mix", new=True, languages=(), extra_ops=(), **choice):
    """An Editor reply that adds songs the Curator actually found."""

    def build(data):
        ops = [{"op": "rename", "name": name}] if new else []
        ops.append(
            {
                "op": "add_songs",
                "songs": [{"song_id": i, **choice} for i in found_ids(data)[:count]],
            }
        )
        ops.append({"op": "set_length", "count": count})
        brief = {"languages": list(languages), "moods": [], "description": ""}
        return calls(
            call("propose_changes", ops=ops + list(extra_ops), new_playlist=new, brief=brief)
        )

    return build


def propose(*ops):
    return calls(call("propose_changes", ops=list(ops)))


def make_settings(tmp_path, **overrides) -> Settings:
    values = {
        "database_path": str(tmp_path / "test.db"),
        "gemini_api_key": None,
        "groq_api_key": None,
        "admin_api_key": None,
        "requests_per_minute_per_ip": 10_000,
        "chats_per_day_per_ip": 10_000,
    }
    return Settings(_env_file=None, **{**values, **overrides})


class Client:
    """A browser stand-in holding one session token."""

    def __init__(self, http: TestClient, llm: FakeLLM):
        self.http, self.llm = http, llm
        self.headers = {"X-Session-Token": http.post("/api/session").json()["token"]}

    def get(self, path):
        return self.http.get(f"/api{path}", headers=self.headers)

    def post(self, path, body=None):
        return self.http.post(f"/api{path}", json=body, headers=self.headers)

    def put(self, path, body):
        return self.http.put(f"/api{path}", json=body, headers=self.headers)

    def patch(self, path, body):
        return self.http.patch(f"/api{path}", json=body, headers=self.headers)

    def delete(self, path):
        return self.http.delete(f"/api{path}", headers=self.headers)

    def chat(self, message, playlist_id=None):
        return self.post("/chat", {"message": message, "playlist_id": playlist_id}).json()

    def approve(self, confirm=False):
        return self.post("/draft/approve", {"confirm_destructive": confirm})

    def make_playlist(self, count=5, language="english", message="make an upbeat mix"):
        self.llm.script(
            delegate("curator"),
            calls(call("search_catalog", languages=[language], limit=count)),
            propose_found(count, languages=[language]),
        )
        assert self.chat(message)["type"] == "create"
        return self.approve().json()

    def edit(self, playlist_id, message, *ops):
        self.llm.script(delegate("editor"), propose(*ops))
        return self.chat(message, playlist_id)


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def app(tmp_path, llm):
    return create_app(make_settings(tmp_path), llm=llm, use_real_ai=False)


@pytest.fixture
def http(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client(http, llm):
    return Client(http, llm)
