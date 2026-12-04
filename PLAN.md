# Plan and API contract

## Stages
1. Database: schema, repository, catalog seed.
2. Core: search, typed operations, preview/approve/undo.
3. Agents: LangGraph Supervisor -> Curator -> Editor, Gemini with Groq fallback.
4. API, limits, minimal UI.
5. Tests with a fake LLM, 50-message evaluation script, docs, zip.

## Key decisions
- Agents return JSON tool calls (no provider-specific function calling).
- One shared budget of 6 LLM decisions per message.
- The LLM only proposes. Python validates; only approve/undo/manual clicks write playlists.
- Protected-song check runs on the final diff, so no operation can bypass it.
- Chat replies are server templates (en/es/ta); free LLM text is limited to short reasons,
  one question and playlist names.

## API (all JSON; session routes need header X-Session-Token)
GET    /api/health
GET    /api/config
POST   /api/session
POST   /api/chat                          {message, playlist_id?}
GET    /api/draft
POST   /api/draft/approve                 {confirm_destructive}
DELETE /api/draft
GET    /api/playlists
POST   /api/playlists                     {name}
GET    /api/playlists/{id}
PATCH  /api/playlists/{id}                {name}
DELETE /api/playlists/{id}?confirm=true
POST   /api/playlists/{id}/items          {song_id, position?}
PATCH  /api/playlists/{id}/items/{item}   {position}
DELETE /api/playlists/{id}/items/{item}?confirm=true
GET    /api/playlists/{id}/versions
POST   /api/playlists/{id}/undo
GET    /api/songs?q=
GET    /api/profile
PUT    /api/profile                       {preferred_languages}
DELETE /api/profile?confirm=true
POST   /api/feedback                      {kind, song_id, playlist_id?}
DELETE /api/feedback/{id}
GET    /api/logs
Admin (X-Admin-Key; 404 when ADMIN_API_KEY unset)
GET/POST /api/admin/songs ; PUT/DELETE /api/admin/songs/{id}
