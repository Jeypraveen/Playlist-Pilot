-- Schema version 2: scope pending_questions to the open playlist_id.
ALTER TABLE pending_questions
    ADD COLUMN playlist_id INTEGER REFERENCES playlists(id) ON DELETE CASCADE;
