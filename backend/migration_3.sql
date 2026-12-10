-- Schema version 3: add singers, composer, film, year, era, source, estimated,
-- and Latin transliteration columns; widen language constraint beyond 3 languages.
CREATE TABLE songs_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    artist TEXT NOT NULL CHECK (length(artist) BETWEEN 1 AND 200),
    singers TEXT,
    composer TEXT,
    film TEXT,
    year INTEGER CHECK (year IS NULL OR year BETWEEN 1900 AND 2100),
    era TEXT CHECK (era IS NULL OR era IN ('old','mid','new')),
    title_latin TEXT,
    artist_latin TEXT,
    language TEXT NOT NULL CHECK (length(language) BETWEEN 2 AND 40),
    duration_sec INTEGER NOT NULL CHECK (duration_sec BETWEEN 30 AND 1200),
    mood TEXT NOT NULL,
    tempo TEXT NOT NULL CHECK (tempo IN ('slow','medium','fast')),
    bass TEXT NOT NULL CHECK (bass IN ('low','medium','high')),
    vocals TEXT NOT NULL CHECK (vocals IN ('male','female','duet','group','instrumental')),
    description TEXT NOT NULL DEFAULT '',
    added_source TEXT NOT NULL DEFAULT 'seed',
    source TEXT NOT NULL DEFAULT 'seed',
    verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0,1)),
    estimated INTEGER NOT NULL DEFAULT 0 CHECK (estimated IN (0,1)),
    embedding BLOB,
    embedding_key TEXT,
    UNIQUE (title, artist)
);

INSERT INTO songs_new (
    id, title, artist, language, duration_sec, mood, tempo, bass, vocals,
    description, added_source, source, verified, estimated, embedding, embedding_key
)
SELECT
    id, title, artist, language, duration_sec, mood, tempo, bass, vocals,
    description, added_source, COALESCE(NULLIF(added_source, ''), 'seed'),
    verified, 0, embedding, embedding_key
FROM songs;

DROP TABLE songs;
ALTER TABLE songs_new RENAME TO songs;
CREATE INDEX idx_songs_filters ON songs (language, tempo, bass);
CREATE INDEX idx_songs_era ON songs (language, era);
