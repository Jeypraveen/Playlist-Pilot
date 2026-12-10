"""The only module that contains SQL queries. All values are bound parameters."""

import hashlib
import json
import sqlite3
from typing import Any

from .db import sync_song_index, transaction
from .languages import era_for_year, has_non_ascii_letters, to_latin

SONG_COLUMNS = (
    "id, title, artist, singers, composer, film, year, era, title_latin, artist_latin, "
    "language, duration_sec, mood, tempo, bass, vocals, description, added_source, source, "
    "verified, estimated"
)
SONG_FIELDS = (
    "title",
    "artist",
    "singers",
    "composer",
    "film",
    "year",
    "era",
    "title_latin",
    "artist_latin",
    "language",
    "duration_sec",
    "mood",
    "tempo",
    "bass",
    "vocals",
    "description",
    "added_source",
    "source",
    "verified",
    "estimated",
)


def _normalise_song_data(data: dict) -> dict:
    year = data.get("year")
    source = data.get("source") or data.get("added_source") or "seed"
    added_source = data.get("added_source") or source
    title = data["title"]
    artist = data["artist"]
    return {
        "title": title,
        "artist": artist,
        "singers": data.get("singers"),
        "composer": data.get("composer"),
        "film": data.get("film"),
        "year": year,
        "era": data.get("era") or era_for_year(year),
        "title_latin": data.get("title_latin")
        or (to_latin(title) if has_non_ascii_letters(title) else None),
        "artist_latin": data.get("artist_latin")
        or (to_latin(artist) if has_non_ascii_letters(artist) else None),
        "language": data["language"],
        "duration_sec": data["duration_sec"],
        "mood": data["mood"],
        "tempo": data["tempo"],
        "bass": data["bass"],
        "vocals": data["vocals"],
        "description": data.get("description", ""),
        "added_source": added_source,
        "source": source,
        "verified": int(bool(data.get("verified", 0))),
        "estimated": int(bool(data.get("estimated", 0))),
    }


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def transaction(self):
        return transaction(self.conn)

    def _one(self, sql: str, params: tuple = ()) -> dict | None:
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _all(self, sql: str, params: tuple = ()) -> list[dict]:
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    # --- sessions ---------------------------------------------------------
    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def create_session(self, token: str) -> int:
        with self.transaction():
            sid = self.conn.execute(
                "INSERT INTO sessions (token_hash) VALUES (?)", (self._hash(token),)
            ).lastrowid
            self.conn.execute("INSERT INTO profiles (session_id) VALUES (?)", (sid,))
        return sid

    def session_id(self, token: str) -> int | None:
        row = self._one("SELECT id FROM sessions WHERE token_hash = ?", (self._hash(token),))
        return row["id"] if row else None

    # --- songs ------------------------------------------------------------
    def song_count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0])

    def all_songs(self) -> list[dict]:
        return self._all(f"SELECT {SONG_COLUMNS} FROM songs ORDER BY id")

    def songs_by_ids(self, ids: list[int]) -> dict[int, dict]:
        if not ids:
            return {}
        marks = ",".join("?" * len(ids))
        rows = self._all(f"SELECT {SONG_COLUMNS} FROM songs WHERE id IN ({marks})", tuple(ids))
        return {r["id"]: r for r in rows}

    def song(self, song_id: int) -> dict | None:
        return self.songs_by_ids([song_id]).get(song_id)

    def filter_songs(
        self,
        languages: list[str] | None = None,
        tempo: str | None = None,
        bass: str | None = None,
        vocals: str | None = None,
    ) -> list[dict]:
        clauses, params = [], []
        if languages:
            clauses.append(f"language IN ({','.join('?' * len(languages))})")
            params += languages
        for column, value in (("tempo", tempo), ("bass", bass), ("vocals", vocals)):
            if value:
                clauses.append(f"{column} = ?")
                params.append(value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        return self._all(f"SELECT {SONG_COLUMNS} FROM songs{where} ORDER BY id", tuple(params))

    def search_songs_text(self, text: str, limit: int = 50) -> list[dict]:
        terms = [text]
        latin = to_latin(text) if has_non_ascii_letters(text) else None
        if latin and latin != text:
            terms.append(latin)
        cols = ("title", "title_latin", "artist", "artist_latin", "singers", "composer", "film")
        clauses, params = [], []
        for term in terms:
            escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            like = f"%{escaped}%"
            for col in cols:
                clauses.append(f"COALESCE({col}, '') LIKE ? ESCAPE '\\'")
                params.append(like)
        where = " OR ".join(clauses)
        return self._all(
            f"SELECT {SONG_COLUMNS} FROM songs WHERE {where} ORDER BY title LIMIT ?",
            (*params, limit),
        )

    def insert_song(self, data: dict) -> int:
        row = _normalise_song_data(data)
        marks = ",".join("?" * len(SONG_FIELDS))
        song_id = self.conn.execute(
            f"INSERT INTO songs ({','.join(SONG_FIELDS)}) VALUES ({marks})",
            tuple(row[f] for f in SONG_FIELDS),
        ).lastrowid
        if self._has_table("song_index"):
            self._index_song(song_id, row)
        return song_id

    def update_song(self, song_id: int, data: dict) -> bool:
        row = _normalise_song_data(data)
        assignments = ", ".join(f"{f} = ?" for f in SONG_FIELDS)
        cur = self.conn.execute(
            f"UPDATE songs SET {assignments} WHERE id = ?",
            (*(row[f] for f in SONG_FIELDS), song_id),
        )
        if cur.rowcount > 0 and self._has_table("song_index"):
            self.conn.execute("DELETE FROM song_index WHERE song_id = ?", (song_id,))
            self._index_song(song_id, row)
        return cur.rowcount > 0

    def _has_table(self, name: str) -> bool:
        return bool(self._one("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)))

    def _index_song(self, song_id: int, row: dict) -> None:
        titles = [t for t in dict.fromkeys([row["title"], row["title_latin"]]) if t]
        people = [
            p
            for p in dict.fromkeys(
                [row["artist"], row["artist_latin"], row["singers"], row["composer"]]
            )
            if p
        ]
        for t in titles:
            for p in people:
                self.conn.execute(
                    "INSERT OR IGNORE INTO song_index "
                    "(song_id, title, artist_or_singers, language, source) VALUES (?,?,?,?,?)",
                    (song_id, t, p, row["language"], row["source"]),
                )

    def song_index_rows(self, languages: list[str] | None = None) -> list[dict]:
        if not self._has_table("song_index"):
            return []
        if not languages:
            return self._all(
                "SELECT song_id, title, artist_or_singers, language, source FROM song_index"
            )
        marks = ",".join("?" * len(languages))
        return self._all(
            f"SELECT song_id, title, artist_or_singers, language, source FROM song_index "
            f"WHERE language IN ({marks})",
            tuple(languages),
        )

    def rebuild_song_index(self) -> None:
        if self._has_table("song_index"):
            with self.transaction():
                sync_song_index(self.conn)

    def cached_mb_lookup(self, key: str) -> dict | None:
        if not self._has_table("musicbrainz_cache"):
            return None
        row = self._one("SELECT payload_json FROM musicbrainz_cache WHERE cache_key = ?", (key,))
        return json.loads(row["payload_json"]) if row else None

    def cache_mb_lookup(self, key: str, payload: dict) -> None:
        if not self._has_table("musicbrainz_cache"):
            return
        with self.transaction():
            self.conn.execute(
                "INSERT OR REPLACE INTO musicbrainz_cache (cache_key, payload_json) VALUES (?, ?)",
                (key, json.dumps(payload, ensure_ascii=False)),
            )
            self.conn.execute(
                "DELETE FROM musicbrainz_cache WHERE rowid NOT IN "
                "(SELECT rowid FROM musicbrainz_cache ORDER BY rowid DESC LIMIT 5000)"
            )

    def delete_song(self, song_id: int) -> bool:
        return self.conn.execute("DELETE FROM songs WHERE id = ?", (song_id,)).rowcount > 0

    # --- embeddings -------------------------------------------------------
    def song_embeddings(self) -> list[tuple[int, bytes, str]]:
        return [
            (r["id"], r["embedding"], r["embedding_key"])
            for r in self.conn.execute(
                "SELECT id, embedding, embedding_key FROM songs WHERE embedding IS NOT NULL"
            )
        ]

    def embedding_keys(self) -> dict[int, str | None]:
        return {
            r["id"]: r["embedding_key"]
            for r in self.conn.execute("SELECT id, embedding_key FROM songs")
        }

    def set_embedding(self, song_id: int, blob: bytes | None, key: str | None) -> None:
        self.conn.execute(
            "UPDATE songs SET embedding = ?, embedding_key = ? WHERE id = ?",
            (blob, key, song_id),
        )

    def cached_query_embedding(self, key: str) -> bytes | None:
        row = self._one("SELECT embedding FROM query_embeddings WHERE cache_key = ?", (key,))
        return row["embedding"] if row else None

    def cache_query_embedding(self, key: str, blob: bytes) -> None:
        with self.transaction():
            self.conn.execute("INSERT OR REPLACE INTO query_embeddings VALUES (?, ?)", (key, blob))
            self.conn.execute(
                "DELETE FROM query_embeddings WHERE rowid NOT IN "
                "(SELECT rowid FROM query_embeddings ORDER BY rowid DESC LIMIT 2000)"
            )

    # --- playlists --------------------------------------------------------
    def list_playlists(self, sid: int) -> list[dict]:
        return self._all(
            "SELECT p.id, p.name, p.current_version, p.updated_at, COUNT(i.id) AS song_count "
            "FROM playlists p LEFT JOIN playlist_items i ON i.playlist_id = p.id "
            "WHERE p.session_id = ? GROUP BY p.id ORDER BY p.updated_at DESC, p.id DESC",
            (sid,),
        )

    def playlist(self, sid: int, playlist_id: int) -> dict | None:
        row = self._one(
            "SELECT id, name, brief_json, current_version FROM playlists "
            "WHERE id = ? AND session_id = ?",
            (playlist_id, sid),
        )
        if row:
            row["brief"] = json.loads(row.pop("brief_json"))
        return row

    def items(self, playlist_id: int) -> list[dict]:
        return self._all(
            "SELECT id AS item_id, song_id, position, added_by, reason FROM playlist_items "
            "WHERE playlist_id = ? ORDER BY position, id",
            (playlist_id,),
        )

    def create_playlist(self, sid: int, name: str, brief: dict) -> int:
        return self.conn.execute(
            "INSERT INTO playlists (session_id, name, brief_json) VALUES (?, ?, ?)",
            (sid, name, json.dumps(brief)),
        ).lastrowid

    def delete_playlist(self, sid: int, playlist_id: int) -> bool:
        return (
            self.conn.execute(
                "DELETE FROM playlists WHERE id = ? AND session_id = ?", (playlist_id, sid)
            ).rowcount
            > 0
        )

    def write_state(self, playlist_id: int, state: dict, version_no: int) -> None:
        """Replace the playlist contents. Item ids of unchanged entries are preserved."""
        with self.transaction():
            self.conn.execute(
                "UPDATE playlists SET name = ?, brief_json = ?, current_version = ?, "
                "updated_at = datetime('now') WHERE id = ?",
                (state["name"], json.dumps(state["brief"]), version_no, playlist_id),
            )
            reusable: dict[int, list[int]] = {}
            for item in self.items(playlist_id):
                reusable.setdefault(item["song_id"], []).append(item["item_id"])
            for position, item in enumerate(state["items"]):
                values = (position, item["added_by"], item["reason"])
                if reusable.get(item["song_id"]):
                    self.conn.execute(
                        "UPDATE playlist_items SET position = ?, added_by = ?, reason = ? "
                        "WHERE id = ?",
                        (*values, reusable[item["song_id"]].pop(0)),
                    )
                else:
                    self.conn.execute(
                        "INSERT INTO playlist_items "
                        "(playlist_id, song_id, position, added_by, reason) VALUES (?,?,?,?,?)",
                        (playlist_id, item["song_id"], *values),
                    )
            for leftover in (i for ids in reusable.values() for i in ids):
                self.conn.execute("DELETE FROM playlist_items WHERE id = ?", (leftover,))

    # --- versions ---------------------------------------------------------
    def add_version(
        self, playlist_id: int, parent_no: int | None, summary: str, state: dict, keep: int
    ) -> int:
        row = self._one(
            "SELECT COALESCE(MAX(version_no), 0) + 1 AS n FROM versions WHERE playlist_id = ?",
            (playlist_id,),
        )
        number = row["n"]
        self.conn.execute(
            "INSERT INTO versions (playlist_id, version_no, parent_no, summary, state_json) "
            "VALUES (?,?,?,?,?)",
            (playlist_id, number, parent_no, summary, json.dumps(state)),
        )
        self.conn.execute(
            "DELETE FROM versions WHERE playlist_id = ? AND version_no <= ?",
            (playlist_id, number - keep),
        )
        return number

    def version(self, playlist_id: int, version_no: int) -> dict | None:
        row = self._one(
            "SELECT version_no, parent_no, summary, state_json, created_at FROM versions "
            "WHERE playlist_id = ? AND version_no = ?",
            (playlist_id, version_no),
        )
        if row:
            row["state"] = json.loads(row.pop("state_json"))
        return row

    def versions(self, playlist_id: int) -> list[dict]:
        return self._all(
            "SELECT version_no, parent_no, summary, created_at FROM versions "
            "WHERE playlist_id = ? ORDER BY version_no DESC",
            (playlist_id,),
        )

    # --- drafts -----------------------------------------------------------
    def draft(self, sid: int) -> dict | None:
        row = self._one("SELECT * FROM drafts WHERE session_id = ?", (sid,))
        if row:
            row["state"] = json.loads(row.pop("state_json"))
            row["notes"] = json.loads(row.pop("notes_json"))
        return row

    def save_draft(
        self,
        sid: int,
        playlist_id: int | None,
        base_version: int | None,
        kind: str,
        state: dict,
        notes: list[str],
    ) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO drafts "
            "(session_id, playlist_id, base_version, kind, state_json, notes_json) "
            "VALUES (?,?,?,?,?,?)",
            (sid, playlist_id, base_version, kind, json.dumps(state), json.dumps(notes)),
        )

    def delete_draft(self, sid: int) -> bool:
        return self.conn.execute("DELETE FROM drafts WHERE session_id = ?", (sid,)).rowcount > 0

    # --- profile and feedback ---------------------------------------------
    def preferred_languages(self, sid: int) -> list[str]:
        row = self._one("SELECT preferred_languages FROM profiles WHERE session_id = ?", (sid,))
        return json.loads(row["preferred_languages"]) if row else []

    def set_preferred_languages(self, sid: int, languages: list[str]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO profiles (session_id, preferred_languages) VALUES (?, ?)",
            (sid, json.dumps(languages)),
        )

    def feedback(self, sid: int) -> list[dict]:
        return self._all(
            "SELECT f.id, f.kind, f.song_id, f.artist, s.title, f.created_at FROM feedback f "
            "LEFT JOIN songs s ON s.id = f.song_id WHERE f.session_id = ? ORDER BY f.id DESC",
            (sid,),
        )

    def add_feedback(self, sid: int, kind: str, song_id: int, artist: str) -> None:
        with self.transaction():
            opposite = {"like": "skip", "skip": "like"}.get(kind)
            if opposite:
                self.conn.execute(
                    "DELETE FROM feedback WHERE session_id = ? AND kind = ? AND song_id = ?",
                    (sid, opposite, song_id),
                )
            self.conn.execute(
                "INSERT OR IGNORE INTO feedback (session_id, kind, song_id, artist) "
                "VALUES (?,?,?,?)",
                (sid, kind, song_id, artist),
            )

    def delete_feedback(self, sid: int, feedback_id: int) -> bool:
        return (
            self.conn.execute(
                "DELETE FROM feedback WHERE id = ? AND session_id = ?", (feedback_id, sid)
            ).rowcount
            > 0
        )

    def reset_profile(self, sid: int) -> None:
        with self.transaction():
            self.conn.execute("DELETE FROM feedback WHERE session_id = ?", (sid,))
            self.set_preferred_languages(sid, [])

    # --- chat memory, pending question, logs ------------------------------
    def add_message(self, sid: int, role: str, content: str) -> None:
        with self.transaction():
            self.conn.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES (?,?,?)",
                (sid, role, content),
            )
            self.conn.execute(
                "DELETE FROM chat_messages WHERE session_id = ? AND id NOT IN "
                "(SELECT id FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 30)",
                (sid, sid),
            )

    def recent_messages(self, sid: int, limit: int = 6) -> list[dict]:
        rows = self._all(
            "SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (sid, limit),
        )
        return rows[::-1]

    def pending_question(self, sid: int) -> dict | None:
        return self._one("SELECT * FROM pending_questions WHERE session_id = ?", (sid,))

    def set_pending_question(
        self, sid: int, original: str, question: str, playlist_id: int | None = None
    ) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO pending_questions "
            "(session_id, original_message, question, playlist_id) VALUES (?,?,?,?)",
            (sid, original, question, playlist_id),
        )

    def clear_pending_question(self, sid: int) -> None:
        self.conn.execute("DELETE FROM pending_questions WHERE session_id = ?", (sid,))

    def add_log(self, sid: int, entries: list[dict[str, Any]]) -> None:
        with self.transaction():
            self.conn.execute(
                "INSERT INTO agent_logs (session_id, entries_json) VALUES (?,?)",
                (sid, json.dumps(entries)),
            )
            self.conn.execute(
                "DELETE FROM agent_logs WHERE session_id = ? AND id NOT IN "
                "(SELECT id FROM agent_logs WHERE session_id = ? ORDER BY id DESC LIMIT 20)",
                (sid, sid),
            )

    def logs(self, sid: int) -> list[dict]:
        rows = self._all(
            "SELECT entries_json, created_at FROM agent_logs WHERE session_id = ? ORDER BY id DESC",
            (sid,),
        )
        return [
            {"created_at": r["created_at"], "entries": json.loads(r["entries_json"])} for r in rows
        ]

    # --- rate limit counters ----------------------------------------------
    def prune_counters(self) -> None:
        self.conn.execute("DELETE FROM usage_counters WHERE substr(period, 1, 10) < date('now')")

    def hit(self, bucket: str, period: str, limit: int) -> bool:
        """Count one use. Returns False (without counting) when the limit is reached."""
        with self.transaction():
            row = self._one(
                "SELECT count FROM usage_counters WHERE bucket = ? AND period = ?",
                (bucket, period),
            )
            if row and row["count"] >= limit:
                return False
            self.conn.execute(
                "INSERT INTO usage_counters VALUES (?,?,1) "
                "ON CONFLICT (bucket, period) DO UPDATE SET count = count + 1",
                (bucket, period),
            )
        return True
