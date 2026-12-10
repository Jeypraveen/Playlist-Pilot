"""Precompute song embeddings and save them to data/embeddings.sql (needs GEMINI_API_KEY).

Commit that file so a wiped free host does not re-embed the catalog on every start.
"""

import base64
import sys

import _common  # noqa: F401

from backend import db
from backend.config import get_settings
from backend.llm import build_embedder
from backend.repository import Repository
from backend.search import sync_embeddings

if __name__ == "__main__":
    settings = get_settings()
    embedder = build_embedder(settings)
    if not embedder:
        sys.exit("Set GEMINI_API_KEY in .env first.")
    db.initialise(settings.database_path)
    conn = db.connect(settings.database_path)
    repo = Repository(conn)
    try:
        print(f"embedded {sync_embeddings(repo, embedder)} song(s)")
    except Exception as exc:
        sys.exit(f"Embedding failed: {type(exc).__name__}")
    lines = [
        f"UPDATE songs SET embedding = unb64('{base64.b64encode(blob).decode('ascii')}'), "
        f"embedding_key = '{key}' WHERE id = {song_id} AND embedding IS NULL;"
        for song_id, blob, key in repo.song_embeddings()
    ]
    db.EMBEDDINGS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {db.EMBEDDINGS_FILE.name} ({len(lines)} rows)")
    conn.close()
