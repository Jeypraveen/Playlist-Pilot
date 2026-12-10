"""Catalog search: SQL filters, RapidFuzz names, embeddings (NumPy), profile effects."""

import hashlib
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from rapidfuzz import fuzz, utils

from .languages import has_non_ascii_letters, to_latin
from .llm import Embedder, LimitError
from .models import SearchArgs
from .repository import Repository

log = logging.getLogger("pilot.search")
SOFT_FILTERS = ("mood", "vocals", "tempo", "bass")  # relaxed in this order
TITLE_THRESHOLD = 78
ARTIST_THRESHOLD = 80


def primary_artist(artist: str) -> str:
    return re.split(r"\s+(?:and|with|ft\.?|feat\.?)\s+|,\s*", artist)[0].strip()


def artist_names(artist: str) -> set[str]:
    if not artist:
        return set()
    parts = re.split(r"\s+(?:and|with|ft\.?|feat\.?|&)\s+|,\s*|;\s*", artist)
    names: set[str] = set()
    for part in parts:
        cleaned = part.strip()
        if not cleaned:
            continue
        names.add(cleaned.lower())
        if has_non_ascii_letters(cleaned):
            latin = to_latin(cleaned)
            if latin:
                names.add(latin.lower())
    return names


def song_people_names(song: dict) -> set[str]:
    """All artist, singer, and composer names (including Latin transliterations) for a song."""
    names: set[str] = set()
    for key in ("artist", "artist_latin", "singers", "composer"):
        val = song.get(key)
        if val:
            names |= artist_names(val)
    return names


def base_title(title: str) -> str:
    return utils.default_process(re.sub(r"\(.*?\)", "", title))


def mood_tags(mood: str) -> set[str]:
    return {tag.strip().lower() for tag in mood.split(",") if tag.strip()}


def _single_title_score(query: str, title: str) -> float:
    q, t = utils.default_process(query), utils.default_process(title)
    if not q or not t:
        return 0
    score = max(fuzz.ratio(q, t), fuzz.token_sort_ratio(q, t), fuzz.ratio(q, base_title(title)))
    if score < TITLE_THRESHOLD and len(q) >= 6 and len(q) < len(t):
        partial = fuzz.partial_ratio(q, t)  # "kolaveri" -> "Why This Kolaveri Di"
        if partial >= 90:
            score = partial - 5
    return score


def title_score(query: str, title: str, title_latin: str | None = None) -> float:
    queries = [query]
    if has_non_ascii_letters(query):
        q_lat = to_latin(query)
        if q_lat and q_lat != query:
            queries.append(q_lat)
    candidates = [title]
    if title_latin:
        candidates.append(title_latin)
    elif has_non_ascii_letters(title):
        t_lat = to_latin(title)
        if t_lat:
            candidates.append(t_lat)
    return max(_single_title_score(q, c) for q in queries for c in candidates)


def artist_score(query: str, artist: str) -> float:
    queries = [utils.default_process(query)]
    if has_non_ascii_letters(query):
        q_lat = to_latin(query)
        if q_lat:
            queries.append(utils.default_process(q_lat))
    queries = [q for q in queries if q]
    targets = [utils.default_process(a) for a in [artist, *artist_names(artist)] if a]
    targets = [t for t in targets if t]
    if not queries or not targets:
        return 0
    return max(fuzz.WRatio(q, t) for q in queries for t in targets)


def song_artist_score(query: str, song: dict) -> float:
    """Match an artist/creator query against artist, singers, composer, and film."""
    fields = [
        song.get("artist") or "",
        song.get("artist_latin") or "",
        song.get("singers") or "",
        song.get("composer") or "",
        song.get("film") or "",
    ]
    scores = [artist_score(query, f) for f in fields if f]
    return max(scores, default=0.0)


@dataclass
class Profile:
    preferred_languages: list[str] = field(default_factory=list)
    liked_ids: set[int] = field(default_factory=set)
    liked_artists: set[str] = field(default_factory=set)
    skipped_ids: set[int] = field(default_factory=set)
    wrong_ids: set[int] = field(default_factory=set)
    blocked_artists: set[str] = field(default_factory=set)

    def blocks(self, song: dict) -> bool:
        return bool(self.blocked_artists & song_people_names(song))


def load_profile(repo: Repository, sid: int) -> Profile:
    profile = Profile(preferred_languages=repo.preferred_languages(sid))
    for row in repo.feedback(sid):
        if row["kind"] == "like":
            profile.liked_ids.add(row["song_id"])
            profile.liked_artists.add(primary_artist(row["artist"]).lower())
        elif row["kind"] == "skip":
            profile.skipped_ids.add(row["song_id"])
        elif row["kind"] == "wrong_song":
            profile.wrong_ids.add(row["song_id"])
        else:
            profile.blocked_artists.add(primary_artist(row["artist"]).lower())
    return profile


def document_text(song: dict) -> str:
    body = (
        f"{song['artist']}. {song['language']} song. Mood: {song['mood']}. "
        f"Tempo: {song['tempo']}. Bass: {song['bass']}. Vocals: {song['vocals']}. "
        f"{song['description']}"
    )
    return f"title: {song['title']} | text: {body}"


def embedding_key(model_id: str, song: dict) -> str:
    return hashlib.sha256(f"{model_id}|{document_text(song)}".encode()).hexdigest()


def to_blob(vector: list[float]) -> bytes:
    array = np.asarray(vector, dtype=np.float32)
    norm = np.linalg.norm(array)
    return (array / norm if norm else array).tobytes()


def _embed_batch_with_retry(
    embedder: Embedder,
    texts: list[str],
    before_call: Callable[[], None] | None,
    retry_delays: tuple[float, ...],
) -> list[list[float]]:
    for attempt in range(len(retry_delays) + 1):
        if before_call:
            before_call()
        try:
            vectors = embedder.embed(texts)
        except LimitError:
            raise
        except Exception:
            if attempt >= len(retry_delays):
                raise
            if retry_delays[attempt] > 0:
                time.sleep(retry_delays[attempt])
            continue
        if len(vectors) != len(texts):
            raise ValueError("embedding count mismatch")
        return vectors
    raise RuntimeError("unreachable")


def sync_embeddings(
    repo: Repository,
    embedder: Embedder,
    before_call: Callable[[], None] | None = None,
    batch_pause: float = 1.0,
    retry_delays: tuple[float, ...] = (2.0, 4.0),
) -> int:
    """Embed songs that have no vector or whose text or model changed."""
    keys = repo.embedding_keys()
    stale = [s for s in repo.all_songs() if keys[s["id"]] != embedding_key(embedder.model_id, s)]
    for start in range(0, len(stale), 50):
        if start > 0 and batch_pause > 0:
            time.sleep(batch_pause)
        batch = stale[start : start + 50]
        vectors = _embed_batch_with_retry(
            embedder, [document_text(s) for s in batch], before_call, retry_delays
        )
        with repo.transaction():
            for song, vector in zip(batch, vectors, strict=True):
                repo.set_embedding(
                    song["id"], to_blob(vector), embedding_key(embedder.model_id, song)
                )
    return len(stale)


class Searcher:
    def __init__(
        self,
        repo: Repository,
        embedder: Embedder | None,
        before_call: Callable[[], None] | None = None,
    ):
        self.repo = repo
        self.embedder = embedder
        self.before_call = before_call
        self._vectors: dict[int, np.ndarray] | None = None

    def vectors(self) -> dict[int, np.ndarray]:
        if self._vectors is None:
            self._vectors = {
                sid: np.frombuffer(blob, dtype=np.float32)
                for sid, blob, _ in self.repo.song_embeddings()
            }
        return self._vectors

    def _query_vector(self, query: str) -> np.ndarray | None:
        if not self.embedder or not self.vectors():
            return None
        text = f"task: search result | query: {query}"
        key = hashlib.sha256(f"{self.embedder.model_id}|{text}".encode()).hexdigest()
        blob = self.repo.cached_query_embedding(key)
        if blob is None:
            try:
                if self.before_call:
                    self.before_call()
                blob = to_blob(self.embedder.embed([text])[0])
            except Exception as exc:  # fall back to keyword matching
                log.warning("query embedding failed: %s", type(exc).__name__)
                return None
            self.repo.cache_query_embedding(key, blob)
        return np.frombuffer(blob, dtype=np.float32)

    def _relevance(self, songs: list[dict], query: str) -> dict[int, float]:
        if not query:
            return {}
        vector = self._query_vector(query)
        if vector is not None:
            known = self.vectors()
            return {
                s["id"]: float(known[s["id"]] @ vector)
                for s in songs
                if s["id"] in known and known[s["id"]].shape == vector.shape
            }
        words = {w for w in utils.default_process(query).split() if len(w) > 2}
        scores = {}
        for song in songs:
            meta = " ".join(
                filter(
                    None,
                    [
                        song.get("singers"),
                        song.get("composer"),
                        song.get("film"),
                        song["mood"],
                        song["tempo"],
                        song["bass"],
                        "bass",
                        song["description"],
                    ],
                )
            )
            text = utils.default_process(meta)
            scores[song["id"]] = len(words & set(text.split())) / max(len(words), 1)
        return scores

    def rank(
        self,
        songs: list[dict],
        profile: Profile,
        query: str = "",
        moods: list[str] | None = None,
    ) -> list[dict]:
        """Drop blocked/wrong songs and order the rest. Deterministic."""
        allowed = [s for s in songs if not profile.blocks(s) and s["id"] not in profile.wrong_ids]
        relevance = self._relevance(allowed, query)
        wanted = {m.lower() for m in moods or []}
        query_words = {w for w in utils.default_process(query).split() if len(w) > 2}

        def score(song: dict) -> float:
            value = relevance.get(song["id"], 0.0)
            value += 0.3 * len(wanted & mood_tags(song["mood"]))
            if query_words:
                credit_text = utils.default_process(
                    " ".join(
                        filter(
                            None,
                            [
                                song.get("artist"),
                                song.get("singers"),
                                song.get("composer"),
                                song.get("film"),
                            ],
                        )
                    )
                )
                if query_words & set(credit_text.split()):
                    value += 0.35
            if song["id"] in profile.liked_ids:
                value += 0.25
            if song_people_names(song) & profile.liked_artists:
                value += 0.2
            if song["language"] in profile.preferred_languages:
                value += 0.15
            if song["id"] in profile.skipped_ids:
                value -= 0.5
            return value

        return sorted(allowed, key=lambda s: (-score(s), s["id"]))

    def search(self, args: SearchArgs, profile: Profile, exclude: set[int] = frozenset()) -> dict:
        """Name lookups are strict. Descriptive searches relax soft filters, never language."""
        if args.title or args.artist:
            return self._search_by_name(args, profile)
        filters = {"mood": args.mood, "vocals": args.vocals, "tempo": args.tempo, "bass": args.bass}
        relaxed: list[str] = []
        found: list[dict] = []
        query = " ".join(filter(None, [args.query, args.mood]))
        for drop in (None, *SOFT_FILTERS):
            if drop:
                if not filters[drop]:
                    continue
                filters[drop] = None
                relaxed.append(drop)
            rows = self.repo.filter_songs(
                args.languages, filters["tempo"], filters["bass"], filters["vocals"]
            )
            if filters["mood"]:
                wanted_mood = filters["mood"].strip().lower()
                rows = [r for r in rows if wanted_mood in mood_tags(r["mood"])]
            have = {s["id"] for s in found} | set(exclude)
            found += self.rank(
                [r for r in rows if r["id"] not in have],
                profile,
                query,
                [args.mood] if args.mood else None,
            )
            if len(found) >= args.limit:
                break
        songs = found[: args.limit]
        return {
            "songs": songs,
            "relaxed": relaxed,
            "shortfall": args.limit - len(songs),
            "not_found": None,
        }

    def _search_by_name(self, args: SearchArgs, profile: Profile) -> dict:
        rows = self.repo.filter_songs(args.languages)
        scored = []
        for song in rows:
            scores = []
            if args.title:
                score = title_score(args.title, song["title"], song.get("title_latin"))
                if score < TITLE_THRESHOLD:
                    continue
                scores.append(score)
            if args.artist:
                score = song_artist_score(args.artist, song)
                # A clear title match survives a rough artist spelling.
                if score < ARTIST_THRESHOLD and not (args.title and scores[0] >= 90):
                    continue
                scores.append(score)
            scored.append((sum(scores) / len(scores), song))
        scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
        songs = [s for _, s in scored]
        if not args.title:  # artist browsing respects blocks and taste
            songs = self.rank(songs, profile)
        missing = None if songs else " - ".join(filter(None, [args.title, args.artist]))
        return {"songs": songs[: args.limit], "relaxed": [], "shortfall": 0, "not_found": missing}

    def similar(
        self,
        song: dict,
        profile: Profile,
        limit: int,
        languages: list[str],
        exclude: set[int] = frozenset(),
    ) -> list[dict]:
        rows = [
            r
            for r in self.repo.filter_songs(languages or [song["language"]])
            if r["id"] != song["id"] and r["id"] not in exclude
        ]
        known = self.vectors()
        moods = mood_tags(song["mood"])
        people = song_people_names(song)
        film = (song.get("film") or "").strip().lower()
        ordered = self.rank(rows, profile)
        position = {s["id"]: i for i, s in enumerate(ordered)}

        def score(other: dict) -> float:
            value = len(moods & mood_tags(other["mood"])) * 0.3
            value += 0.2 * (other["tempo"] == song["tempo"]) + 0.2 * (other["bass"] == song["bass"])
            if people and (people & song_people_names(other)):
                value += 0.15
            if film and film == (other.get("film") or "").strip().lower():
                value += 0.1
            if song["id"] in known and other["id"] in known:
                value += float(known[song["id"]] @ known[other["id"]])
            return value - position[other["id"]] * 0.001

        return sorted(ordered, key=score, reverse=True)[:limit]
