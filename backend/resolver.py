"""Hybrid candidate resolution: local DB/song_index -> MusicBrainz -> catalog substitution.

The LLM proposes candidate songs by title/artist, but ONLY real SQLite row IDs ever reach the
Editor. MusicBrainz lookups are rate-limited to <= 1 req/s, cached in SQLite, capped per chat,
and skipped/mocked in tests & CI.
"""

from __future__ import annotations

import hashlib
import logging
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .languages import (
    ISO_TO_CATALOG,
    CatalogLanguage,
    era_for_year,
    has_non_ascii_letters,
    to_latin,
)
from .repository import Repository
from .search import (
    Profile,
    Searcher,
    artist_names,
    artist_score,
    song_artist_score,
    title_score,
)

log = logging.getLogger("pilot.resolver")

MB_BASE_URL = "https://musicbrainz.org/ws/2/recording/"
_MB_LOCK = threading.Lock()
_MB_LAST_CALL = 0.0
_JUNK_RE = re.compile(
    r"\b(karaoke|tribute|8-?bit|ringtone|lullaby version|backing track|instrumental cover|"
    r"live at|live in|concert|bootleg|sped up|slowed|reverb|remaster(?:ed)?\s+\d{4})\b",
    re.I,
)
_STRICT_CONFLICT_ISO = {
    "eng": "english",
    "spa": "spanish",
    "tam": "tamil",
    "mal": "malayalam",
    "hin": "hindi",
    "ara": "arabic",
    "deu": "german",
    "ger": "german",
    "fra": "french",
    "fre": "french",
    "por": "portuguese",
    "ita": "italian",
    "jpn": "japanese",
    "kor": "korean",
    "rus": "russian",
    "zho": "chinese",
    "cmn": "chinese",
    "tur": "turkish",
    "nld": "dutch",
    "pol": "polish",
    "swe": "swedish",
    "tel": "telugu",
    "kan": "kannada",
    "ben": "bengali",
    "pan": "punjabi",
    "mar": "marathi",
    "urd": "urdu",
}


class MusicBrainzLookup(Protocol):
    def search_recording(
        self,
        title: str,
        artist: str,
        singers: str | None = None,
        composer: str | None = None,
        film: str | None = None,
        language: str | None = None,
    ) -> dict[str, Any] | None: ...


def _clean_lucene(value: str) -> str:
    return re.sub(r'["\\+\-!(){}\[\]^~*?:\/]', " ", value).strip()


def _extract_year(recording: dict[str, Any]) -> int | None:
    candidates: list[int] = []
    first = recording.get("first-release-date") or ""
    if len(first) >= 4 and first[:4].isdigit():
        candidates.append(int(first[:4]))
    for rel in recording.get("releases") or []:
        date = rel.get("date") or ""
        if len(date) >= 4 and date[:4].isdigit():
            candidates.append(int(date[:4]))
    valid = [y for y in candidates if 1900 <= y <= 2100]
    return min(valid) if valid else None


def _extract_artist_credit(recording: dict[str, Any]) -> str:
    parts: list[str] = []
    for credit in recording.get("artist-credit") or []:
        if isinstance(credit, dict):
            name = credit.get("name") or (credit.get("artist") or {}).get("name") or ""
            join = credit.get("joinphrase") or ""
            if name:
                parts.append(f"{name}{join}")
    return "".join(parts).strip()


def _extract_mb_languages(recording: dict[str, Any]) -> set[str]:
    langs: set[str] = set()
    for rel in recording.get("releases") or []:
        tr = rel.get("text-representation") or {}
        code = (tr.get("language") or "").strip().lower()
        if code and code not in ("mul", "zxx", "und"):
            langs.add(_STRICT_CONFLICT_ISO.get(code, ISO_TO_CATALOG.get(code, code)))
    return langs


def language_agrees(expected_lang: str | None, mb_langs: set[str]) -> bool:
    """Check whether MusicBrainz release language metadata conflicts with expected language."""
    if not expected_lang or not mb_langs:
        return True
    exp = expected_lang.strip().lower()
    if exp in mb_langs:
        return True
    # MusicBrainz text-representation.language often marks romanised Indian/Arabic releases as
    # 'english' (tracklist script language). Accept 'english' only for non-Latin catalog languages
    # when no conflicting third language is stated.
    if exp in ("tamil", "hindi", "malayalam", "arabic") and mb_langs == {"english"}:
        return True
    return False


def match_musicbrainz_recording(
    recordings: list[dict[str, Any]],
    title: str,
    artist: str,
    singers: str | None = None,
    composer: str | None = None,
    film: str | None = None,
    language: str | None = None,
) -> dict[str, Any] | None:
    """Pick the strongest verified MusicBrainz recording with duration, or None."""
    query_has_junk = bool(_JUNK_RE.search(title))
    people_queries = [p for p in (artist, singers, composer) if p and p.strip()]
    best: tuple[float, dict[str, Any]] | None = None

    for rec in recordings:
        rec_title = (rec.get("title") or "").strip()
        length_ms = rec.get("length")
        if not rec_title or not isinstance(length_ms, int | float):
            continue
        duration_sec = int(round(length_ms / 1000))
        if not (30 <= duration_sec <= 1200):
            continue
        disambig = rec.get("disambiguation") or ""
        if not query_has_junk and _JUNK_RE.search(f"{rec_title} {disambig}"):
            continue

        t_score = title_score(title, rec_title)
        if t_score < 85:
            continue

        credit = _extract_artist_credit(rec)
        rel_titles = [
            (rel.get("title") or "").strip()
            for rel in (rec.get("releases") or [])
            if rel.get("title")
        ]
        # Match against artist-credit (and film/release title as secondary confirmation for Indian
        # film songs where MB may credit singers while model gave composer or vice versa).
        a_score = 0.0
        if credit and people_queries:
            a_score = max(artist_score(pq, credit) for pq in people_queries)
        film_match = bool(
            film and rel_titles and max(title_score(film, rt) for rt in rel_titles) >= 82
        )

        if people_queries:
            if a_score < 80 and not (t_score >= 92 and film_match):
                continue
        elif t_score < 92:
            continue

        mb_langs = _extract_mb_languages(rec)
        if not language_agrees(language, mb_langs):
            continue

        mbid = rec.get("id") or ""
        year = _extract_year(rec)
        total = t_score * 0.6 + max(a_score, 80.0 if film_match else 0.0) * 0.4
        if language and language in mb_langs:
            total += 4.0
        if year is not None:
            total += 1.0
        parsed = {
            "mbid": mbid,
            "url": f"https://musicbrainz.org/recording/{mbid}" if mbid else "",
            "title": rec_title,
            "artist_credit": credit or artist,
            "duration_sec": duration_sec,
            "year": year,
            "era": era_for_year(year),
            "mb_languages": sorted(mb_langs),
            "release_title": rel_titles[0] if rel_titles else None,
            "score": round(total, 2),
        }
        if best is None or total > best[0]:
            best = (total, parsed)

    return best[1] if best else None


class MusicBrainzClient:
    """Rate-limited (<= 1 req/s), SQLite-cached MusicBrainz recording verifier."""

    def __init__(
        self,
        repo: Repository,
        user_agent: str = "PlaylistPilot/0.2 (https://github.com/Jeypraveen/Playlist-Pilot)",
        timeout_seconds: float = 6.0,
        min_interval: float = 1.05,
        http_get: Any = None,
    ):
        self.repo = repo
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self.min_interval = min_interval
        self._http_get = http_get
        self.network_calls = 0

    @staticmethod
    def _cache_key(
        title: str,
        artist: str,
        singers: str | None,
        composer: str | None,
        language: str | None,
    ) -> str:
        raw = "|".join(
            (x or "").strip().lower() for x in (title, artist, singers, composer, language)
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _pace(self) -> None:
        global _MB_LAST_CALL
        if self.min_interval <= 0:
            return
        with _MB_LOCK:
            now = time.monotonic()
            wait = self.min_interval - (now - _MB_LAST_CALL)
            if wait > 0:
                time.sleep(wait)
            _MB_LAST_CALL = time.monotonic()

    def _fetch(self, query: str) -> list[dict[str, Any]]:
        self._pace()
        self.network_calls += 1
        params = {"query": query, "limit": "10", "fmt": "json"}
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        if self._http_get is not None:
            data = self._http_get(MB_BASE_URL, params=params, headers=headers)
        else:
            response = httpx.get(
                MB_BASE_URL,
                params=params,
                headers=headers,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
        return list(data.get("recordings") or [])

    def search_recording(
        self,
        title: str,
        artist: str,
        singers: str | None = None,
        composer: str | None = None,
        film: str | None = None,
        language: str | None = None,
    ) -> dict[str, Any] | None:
        key = self._cache_key(title, artist, singers, composer, language)
        cached = self.repo.cached_mb_lookup(key)
        if cached is not None:
            return cached.get("match")

        q_title = _clean_lucene(to_latin(title) if has_non_ascii_letters(title) else title)
        if not q_title:
            return None

        # Build a single Lucene query covering artist, primary singer, composer, or film.
        artist_terms: list[str] = []
        for raw in (artist, singers, composer):
            if not raw:
                continue
            for name in sorted(artist_names(raw)):
                cleaned = _clean_lucene(name)
                if cleaned and cleaned not in artist_terms:
                    artist_terms.append(cleaned)
                    if len(artist_terms) >= 3:
                        break
            if len(artist_terms) >= 3:
                break

        if artist_terms:
            clauses = [f'artist:"{a}"' for a in artist_terms]
            if film and _clean_lucene(film):
                clauses.append(f'release:"{_clean_lucene(film)}"')
            query = f'recording:"{q_title}" AND ({" OR ".join(clauses)})'
        else:
            query = f'recording:"{q_title}"'

        recordings = self._fetch(query)
        match = match_musicbrainz_recording(
            recordings, title, artist, singers, composer, film, language
        )
        self.repo.cache_mb_lookup(key, {"match": match})
        return match


@dataclass
class ResolutionResult:
    songs: list[dict] = field(default_factory=list)
    exact_ids: list[int] = field(default_factory=list)
    musicbrainz_ids: list[int] = field(default_factory=list)
    substituted: list[dict[str, Any]] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    not_found: list[str] = field(default_factory=list)
    lookups_used: int = 0
    mb_degraded: bool = False

    def stats(self) -> dict[str, Any]:
        return {
            "exact": len(self.exact_ids),
            "musicbrainz": len(self.musicbrainz_ids),
            "substituted": len(self.substituted),
            "dropped": len(self.dropped),
            "lookups_used": self.lookups_used,
            "mb_degraded": self.mb_degraded,
            "substituted_pairs": [f"{s['from']} -> {s['to']}" for s in self.substituted],
            "dropped_titles": list(self.dropped),
        }


class CandidateResolver:
    """Resolve LLM-proposed candidates strictly to SQLite song row IDs."""

    def __init__(
        self,
        repo: Repository,
        searcher: Searcher,
        mb_client: MusicBrainzLookup | None = None,
        max_lookups: int = 8,
        deadline: float | None = None,
    ):
        self.repo = repo
        self.searcher = searcher
        self.mb_client = mb_client
        self.max_lookups = max_lookups
        self.deadline = deadline
        self.lookups_used = 0
        self.mb_degraded = False

    def _match_local(
        self,
        cand: dict[str, Any],
        songs_by_id: dict[int, dict],
        index_rows: list[dict],
        allowed_langs: set[str] | None,
        profile: Profile,
        allow_cross_lang: bool,
    ) -> dict | None:
        title = cand["title"]
        people = [p for p in (cand.get("artist"), cand.get("singers"), cand.get("composer")) if p]
        best: tuple[float, dict] | None = None

        # Fast path through song_index (handles artist, singers, composer, and Latin variants).
        seen_ids: set[int] = set()
        for idx in index_rows:
            sid = idx["song_id"]
            if sid in seen_ids or sid not in songs_by_id:
                continue
            song = songs_by_id[sid]
            if not allow_cross_lang and allowed_langs and song["language"] not in allowed_langs:
                continue
            if profile.blocks(song) or sid in profile.wrong_ids:
                continue
            t_sc = title_score(title, idx["title"])
            if t_sc < 85:
                continue
            a_sc = (
                max(artist_score(p, idx["artist_or_singers"]) for p in people) if people else 100.0
            )
            if a_sc < 80 and not (t_sc >= 93 and not people):
                continue
            seen_ids.add(sid)
            score = t_sc * 0.6 + a_sc * 0.4
            if best is None or score > best[0]:
                best = (score, song)

        # Fallback scan on songs table directly (handles film or multi-field combinations).
        for sid, song in songs_by_id.items():
            if sid in seen_ids:
                continue
            if not allow_cross_lang and allowed_langs and song["language"] not in allowed_langs:
                continue
            if profile.blocks(song) or sid in profile.wrong_ids:
                continue
            t_sc = title_score(title, song["title"], song.get("title_latin"))
            if t_sc < 85:
                continue
            a_sc = max(song_artist_score(p, song) for p in people) if people else 100.0
            if a_sc < 80 and not (t_sc >= 93 and (not people or t_sc >= 95)):
                continue
            score = t_sc * 0.6 + a_sc * 0.4
            if best is None or score > best[0]:
                best = (score, song)

        return best[1] if best else None

    def _insert_mb_song(
        self,
        cand: dict[str, Any],
        mb_match: dict[str, Any],
        target_lang: CatalogLanguage,
    ) -> dict | None:
        # Decide display artist, singers, composer cleanly for both film and non-film songs.
        singers = cand.get("singers") or mb_match["artist_credit"]
        composer = cand.get("composer")
        display_artist = (
            (composer or mb_match["artist_credit"])
            if target_lang in ("tamil", "hindi", "malayalam") and composer
            else (mb_match["artist_credit"] or cand.get("artist") or "Unknown")
        )
        payload = {
            "title": mb_match["title"],
            "artist": display_artist[:200],
            "singers": (singers or display_artist)[:300],
            "composer": composer[:200] if composer else None,
            "film": (cand.get("film") or mb_match.get("release_title"))[:200]
            if (cand.get("film") or target_lang in ("tamil", "hindi", "malayalam"))
            else None,
            "year": mb_match.get("year"),
            "era": mb_match.get("era"),
            "language": target_lang,
            "duration_sec": mb_match["duration_sec"],
            "mood": cand.get("mood") or "chill",
            "tempo": cand.get("tempo") or "medium",
            "bass": cand.get("bass") or "medium",
            "vocals": cand.get("vocals") or "male",
            "description": cand.get("description") or f"{target_lang} song by {display_artist}.",
            "added_source": "musicbrainz",
            "source": "musicbrainz",
            "verified": 1,
            "estimated": 1,
        }
        try:
            with self.repo.transaction():
                song_id = self.repo.insert_song(payload)
        except sqlite3.IntegrityError:
            # Already exists under (title, artist) unique constraint; return existing row.
            existing = [
                s
                for s in self.repo.all_songs()
                if s["title"].casefold() == payload["title"].casefold()
                and s["artist"].casefold() == payload["artist"].casefold()
            ]
            return existing[0] if existing else None
        return self.repo.song(song_id)

    def resolve(
        self,
        candidates: list[dict[str, Any]],
        songs_by_id: dict[int, dict],
        profile: Profile,
        allowed_langs: list[str],
        exclude_ids: set[int] = frozenset(),
        query: str = "",
        mood: str | None = None,
        tempo: str | None = None,
        bass: str | None = None,
    ) -> ResolutionResult:
        res = ResolutionResult()
        used_ids = set(exclude_ids)
        allowed_set = set(allowed_langs) if allowed_langs else None
        index_rows = self.repo.song_index_rows()
        default_lang: CatalogLanguage = (
            allowed_langs[0]
            if allowed_langs
            else (profile.preferred_languages[0] if profile.preferred_languages else "english")
        )

        # Pass 1 & 2: exact local DB match, else MusicBrainz lookup (within cap & deadline).
        need_substitute: list[dict[str, Any]] = []
        for cand in candidates:
            is_user_named = bool(cand.get("_user_named"))
            local = self._match_local(
                cand,
                songs_by_id,
                index_rows,
                allowed_set,
                profile,
                allow_cross_lang=is_user_named,
            )
            if local and local["id"] not in used_ids:
                res.songs.append(local)
                res.exact_ids.append(local["id"])
                used_ids.add(local["id"])
                continue
            if local and local["id"] in used_ids:
                continue

            # Step 2: MusicBrainz verification (capped and deadline-aware).
            cand_lang: CatalogLanguage = cand.get("language") or default_lang
            if not is_user_named and allowed_set and cand_lang not in allowed_set:
                cand_lang = default_lang

            can_lookup = (
                self.mb_client is not None
                and not self.mb_degraded
                and self.lookups_used < self.max_lookups
                and (self.deadline is None or time.monotonic() < self.deadline - 4.0)
            )
            mb_row = None
            if can_lookup:
                self.lookups_used += 1
                res.lookups_used = self.lookups_used
                try:
                    mb_match = self.mb_client.search_recording(
                        title=cand["title"],
                        artist=cand.get("artist") or "",
                        singers=cand.get("singers"),
                        composer=cand.get("composer"),
                        film=cand.get("film"),
                        language=None if is_user_named else cand_lang,
                    )
                except Exception as exc:
                    log.warning("MusicBrainz lookup failed: %s", type(exc).__name__)
                    self.mb_degraded = True
                    res.mb_degraded = True
                    mb_match = None
                if mb_match:
                    mb_row = self._insert_mb_song(cand, mb_match, cand_lang)

            if mb_row and mb_row["id"] not in used_ids:
                songs_by_id[mb_row["id"]] = mb_row
                res.songs.append(mb_row)
                res.musicbrainz_ids.append(mb_row["id"])
                used_ids.add(mb_row["id"])
                continue

            # Step 3: User-named missing titles are NEVER substituted; drop & report not_found.
            if is_user_named:
                res.dropped.append(cand["title"])
                res.not_found.append(cand["title"])
            else:
                need_substitute.append({**cand, "language": cand_lang})

        # Pass 3: Substitute closest existing catalog song (same language, similar mood/artist/vec).
        for cand in need_substitute:
            target_lang = cand["language"]
            pool = [
                s
                for s in self.repo.filter_songs([target_lang], tempo=tempo, bass=bass)
                if s["id"] not in used_ids
                and not profile.blocks(s)
                and s["id"] not in profile.wrong_ids
            ]
            if not pool:
                pool = [
                    s
                    for s in self.repo.filter_songs([target_lang])
                    if s["id"] not in used_ids
                    and not profile.blocks(s)
                    and s["id"] not in profile.wrong_ids
                ]
            if not pool:
                res.dropped.append(cand["title"])
                continue
            cand_query = " ".join(
                filter(None, [query, cand.get("artist"), cand.get("mood"), cand.get("description")])
            )
            mood_list = [
                m.strip() for m in (cand.get("mood") or mood or "").split(",") if m.strip()
            ]
            ranked = self.searcher.rank(pool, profile, cand_query, mood_list or None)
            if not ranked:
                res.dropped.append(cand["title"])
                continue
            pick = ranked[0]
            res.songs.append(pick)
            res.substituted.append(
                {"from": cand["title"], "to": pick["title"], "song_id": pick["id"]}
            )
            used_ids.add(pick["id"])

        return res
