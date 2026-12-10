-- Schema version 4: song_index (fast name/singer/composer matching) and MusicBrainz cache.
CREATE TABLE IF NOT EXISTS song_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    artist_or_singers TEXT NOT NULL,
    language TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'seed',
    UNIQUE (song_id, title, artist_or_singers)
);
CREATE INDEX IF NOT EXISTS idx_song_index_lang ON song_index (language);
CREATE INDEX IF NOT EXISTS idx_song_index_song ON song_index (song_id);

CREATE TABLE IF NOT EXISTS musicbrainz_cache (
    cache_key TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
