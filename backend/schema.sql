-- Schema version 1. Add later changes as new entries in db.MIGRATIONS.
CREATE TABLE songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    artist TEXT NOT NULL CHECK (length(artist) BETWEEN 1 AND 200),
    language TEXT NOT NULL CHECK (language IN ('english','spanish','tamil')),
    duration_sec INTEGER NOT NULL CHECK (duration_sec BETWEEN 30 AND 1200),
    mood TEXT NOT NULL,
    tempo TEXT NOT NULL CHECK (tempo IN ('slow','medium','fast')),
    bass TEXT NOT NULL CHECK (bass IN ('low','medium','high')),
    vocals TEXT NOT NULL CHECK (vocals IN ('male','female','duet','group','instrumental')),
    description TEXT NOT NULL DEFAULT '',
    added_source TEXT NOT NULL DEFAULT 'seed',
    verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0,1)),
    embedding BLOB,
    embedding_key TEXT,
    UNIQUE (title, artist)
);
CREATE INDEX idx_songs_filters ON songs (language, tempo, bass);

CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE playlists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 80),
    brief_json TEXT NOT NULL DEFAULT '{}',
    current_version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_playlists_session ON playlists (session_id);

CREATE TABLE playlist_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
    song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK (position >= 0),
    added_by TEXT NOT NULL CHECK (added_by IN ('user','mood')),
    reason TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_items_playlist ON playlist_items (playlist_id, position);

CREATE TABLE versions (
    id INTEGER PRIMARY KEY,
    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
    version_no INTEGER NOT NULL,
    parent_no INTEGER,
    summary TEXT NOT NULL,
    state_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (playlist_id, version_no)
);

CREATE TABLE drafts (
    session_id INTEGER PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
    playlist_id INTEGER REFERENCES playlists(id) ON DELETE CASCADE,
    base_version INTEGER,
    kind TEXT NOT NULL CHECK (kind IN ('change','undo')),
    state_json TEXT NOT NULL,
    notes_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE profiles (
    session_id INTEGER PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
    preferred_languages TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE feedback (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('like','skip','wrong_song','block_artist')),
    song_id INTEGER REFERENCES songs(id) ON DELETE CASCADE,
    artist TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (session_id, kind, song_id)
);
CREATE INDEX idx_feedback_session ON feedback (session_id);

CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user','mood')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_chat_session ON chat_messages (session_id, id);

CREATE TABLE pending_questions (
    session_id INTEGER PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
    original_message TEXT NOT NULL,
    question TEXT NOT NULL
);

CREATE TABLE agent_logs (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    entries_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_logs_session ON agent_logs (session_id, id);

CREATE TABLE query_embeddings (
    cache_key TEXT PRIMARY KEY,
    embedding BLOB NOT NULL
);

CREATE TABLE usage_counters (
    bucket TEXT NOT NULL,
    period TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (bucket, period)
);
