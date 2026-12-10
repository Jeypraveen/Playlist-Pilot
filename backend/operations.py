"""Apply typed operations to an in-memory playlist state. Nothing here writes to disk."""

import copy
import random
import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz, utils

from . import messages
from . import models as m
from .languages import (
    CATALOG_LANGUAGE_CODES,
    has_non_ascii_letters,
    languages_in_text,
    to_latin,
)
from .search import (
    Profile,
    Searcher,
    base_title,
    mood_tags,
    song_artist_score,
    song_people_names,
)

LEVELS = {"tempo": ["slow", "medium", "fast"], "bass": ["low", "medium", "high"]}
NUMBER_WORDS = {
    # English
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "twenty-five": 25,
    "twenty five": 25,
    "thirty": 30,
    "forty": 40,
    "forty-five": 45,
    "forty five": 45,
    "fifty": 50,
    "sixty": 60,
    "ninety": 90,
    # Spanish
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
    "once": 11,
    "doce": 12,
    "trece": 13,
    "catorce": 14,
    "quince": 15,
    "veinte": 20,
    "veinticinco": 25,
    "treinta": 30,
    "cuarenta": 40,
    "cuarenta y cinco": 45,
    "cincuenta": 50,
    "sesenta": 60,
    "noventa": 90,
    # Tamil script & Tanglish
    "இரண்டு": 2,
    "ரெண்டு": 2,
    "rendu": 2,
    "irandu": 2,
    "மூன்று": 3,
    "மூணு": 3,
    "moonu": 3,
    "moondru": 3,
    "நான்கு": 4,
    "நாலு": 4,
    "naalu": 4,
    "naangu": 4,
    "ஐந்து": 5,
    "அஞ்சு": 5,
    "ainthu": 5,
    "anju": 5,
    "ஆறு": 6,
    "aaru": 6,
    "ஏழு": 7,
    "ezhu": 7,
    "yezhu": 7,
    "எட்டு": 8,
    "ettu": 8,
    "ஒன்பது": 9,
    "onbathu": 9,
    "பத்து": 10,
    "pathu": 10,
    "paththu": 10,
    "பன்னிரண்டு": 12,
    "pannirendu": 12,
    "பதினைந்து": 15,
    "பதினஞ்சு": 15,
    "pathinainthu": 15,
    "pathinanju": 15,
    "இருபது": 20,
    "irubathu": 20,
    "iruvathu": 20,
    "இருபத்தைந்து": 25,
    "முப்பது": 30,
    "muppathu": 30,
    "நாற்பது": 40,
    "naarpathu": 40,
    "ஐம்பது": 50,
    "aimbathu": 50,
    "அறுபது": 60,
    "arubathu": 60,
}
_NUM_PATTERN = (
    r"(?:\d+|" + "|".join(re.escape(w) for w in sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"
)
_SONG_NOUN = (
    r"(?:songs?|tracks?|canciones|canci[oó]n|temas?|rolas?|pistas?|"
    r"பாடல்கள்|பாடல்|பாட்டுகள்|பாட்டு|paattu|paatu|pattu)"
)
_MIN_NOUN = r"(?:min(?:ute)?s?|minutos?|நிமிடங்கள்|நிமிடம்|nimidam|nimisham)"
_DELTA_WORDS = (
    r"(?:add|plus|more|extra|another|remove|delete|drop|quita|elimina|a[ñn]ade|agrega|"
    r"சேர்|நீக்கு|தூக்கு|innum|இன்னும்)"
)
_B_LEFT = r"(?:^|[\s,.;:!?()\-])"
_B_RIGHT = r"(?=$|[\s,.;:!?()\-])"


class OperationError(Exception):
    """The proposal is invalid; the message is safe to show to the agent."""


def empty_state(name: str = "New playlist") -> dict:
    return {"name": name, "items": [], "brief": {"languages": [], "moods": [], "description": ""}}


def languages_in(message: str) -> set[str]:
    return languages_in_text(message)


_SPANISH_MARKERS = {
    "quiero",
    "canciones",
    "cancion",
    "lista",
    "para",
    "ponme",
    "quita",
    "añade",
    "anade",
    "agrega",
    "más",
    "hazme",
    "dame",
    "musica",
    "música",
    "fiesta",
    "triste",
    "tristes",
    "alegre",
    "alegres",
    "noche",
    "lluvia",
    "relajada",
    "relajado",
    "romantica",
    "romántica",
    "lenta",
    "lentas",
    "rapida",
    "rápida",
    "rápidas",
    "bajo",
    "cambia",
    "cambiala",
    "cámbiala",
    "llamala",
    "llámala",
    "ordena",
    "elimina",
    "repetidas",
    "porfa",
    "minutos",
    "cosinar",
    "cocinar",
    "verano",
    "fuego",
    "hola",
    "una",
    "unas",
    "las",
    "los",
    "dure",
    "cinco",
    "diez",
    "doce",
    "quince",
    "veinte",
    "treinta",
    "cuarenta",
}
_ENGLISH_PROSE = {
    "the",
    "and",
    "for",
    "with",
    "not",
    "too",
    "but",
    "make",
    "give",
    "gimme",
    "want",
    "need",
    "some",
    "songs",
    "song",
    "tracks",
    "track",
    "music",
    "rainy",
    "night",
    "drive",
    "driving",
    "sad",
    "happy",
    "hapy",
    "slow",
    "fast",
    "calm",
    "evening",
    "morning",
    "cooking",
    "upbeat",
    "heavy",
    "soft",
    "quiet",
    "angry",
    "romantic",
    "sleep",
    "study",
    "road",
    "trip",
    "please",
    "something",
    "another",
    "feel",
    "like",
    "similar",
    "minutes",
    "minute",
    "hour",
    "hits",
}
_MUSIC_LOANWORDS = {
    "playlist",
    "playlists",
    "mix",
    "party",
    "rock",
    "pop",
    "chill",
    "bass",
    "tempo",
    "dj",
    "club",
    "workout",
    "gym",
    "vibe",
    "vibes",
    "beat",
    "beats",
    "dance",
}
_ANY_LANGUAGE_RE = re.compile(
    r"(?:any language|all languages|mixed languages?|multilingual|every language|"
    r"cualquier idioma|todos los idiomas|varios idiomas|எந்த மொழி|எல்லா மொழி)"
)


def resolve_new_playlist_languages(
    message: str, preferred_languages: list[str]
) -> tuple[str, list[str], bool]:
    """Return (status, languages, enforced) for a new playlist request.

    status is 'ok' or 'unclear'. When enforced is True, Python overrides conflicting LLM guesses.
    """
    text = message.lower()
    if _ANY_LANGUAGE_RE.search(text):
        return "ok", list(CATALOG_LANGUAGE_CODES), True
    mentioned = sorted(languages_in(message))
    if mentioned:
        return "ok", mentioned, True

    words = set(re.findall(r"[a-záéíóúüñ]+", text))
    has_ta_script = bool(re.search(r"[஀-௿]", message))
    has_tanglish = bool(words & messages.TANGLISH_MARKERS)
    has_ta = has_ta_script or has_tanglish
    has_es = bool(re.search(r"[¿¡ñáéíóúü]", text)) or bool(words & _SPANISH_MARKERS)
    has_en_prose = bool(words & _ENGLISH_PROSE)
    has_en_any = has_en_prose or bool(words & _MUSIC_LOANWORDS)

    # Conflicting language signals (e.g. Spanish + Tamil, or Spanish + English prose) -> unclear
    if (has_ta and has_es) or (has_es and has_en_prose):
        return "unclear", [], True
    if has_ta:
        return "ok", ["tamil"], True
    if has_es:
        return "ok", ["spanish"], True
    if preferred_languages:
        if has_en_any:
            return "ok", list(preferred_languages), True
        return "unclear", [], True
    if has_en_any:
        return "ok", ["english"], False
    return "unclear", [], True


def _match_text_variants(target: str, message: str, threshold: int) -> bool:
    targets = [base_title(target)]
    if has_non_ascii_letters(target):
        t_lat = to_latin(target)
        if t_lat:
            targets.append(base_title(t_lat))
    msgs = [utils.default_process(message)]
    if has_non_ascii_letters(message):
        m_lat = to_latin(message)
        if m_lat:
            msgs.append(utils.default_process(m_lat))
    for wanted in targets:
        if not wanted:
            continue
        for text in msgs:
            if not text:
                continue
            if len(wanted) < 5:
                if f" {wanted} " in f" {text} ":
                    return True
            elif (
                len(text) >= max(len(wanted) - 2, 4)
                and fuzz.partial_ratio(wanted, text) >= threshold
            ):
                return True
    return False


def named_in_message(title: str, message: str) -> bool:
    return _match_text_variants(title, message, 88)


def _parse_number(token: str) -> int | None:
    token = " ".join(token.lower().strip().split())
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def requested_length(message: str, max_size: int = 50, is_new: bool = True) -> m.SetLength | None:
    """Extract an explicit song count or minute target from the user's message."""
    text = message.lower()
    if not is_new and re.search(rf"{_B_LEFT}{_DELTA_WORDS}{_B_RIGHT}", text):
        return None

    # Fixed hour/half-hour idioms
    if re.search(rf"{_B_LEFT}(?:half an hour|half hour|media hora|அரை மணி நேரம்){_B_RIGHT}", text):
        return m.SetLength(op="set_length", minutes=30)
    if re.search(
        rf"{_B_LEFT}(?:an hour|one hour|1 hour|una hora|1 hora|ஒரு மணி நேரம்){_B_RIGHT}", text
    ):
        return m.SetLength(op="set_length", minutes=60)

    # Explicit minutes (e.g. "30 minute", "40 minutos", "20 நிமிடம்", "treinta minutos")
    min_match = re.search(
        rf"{_B_LEFT}({_NUM_PATTERN})[\s\-]+{_MIN_NOUN}{_B_RIGHT}", text
    ) or re.search(rf"{_B_LEFT}{_MIN_NOUN}\s+({_NUM_PATTERN}){_B_RIGHT}", text)
    if min_match:
        minutes = _parse_number(min_match.group(1))
        if minutes and 1 <= minutes <= 180:
            return m.SetLength(op="set_length", minutes=minutes)

    # Explicit song count before noun (up to 3 descriptive words between, no digits)
    # e.g. "5 songs", "5 calm tamil songs", "cinco canciones alegres", "ஐந்து தமிழ் பாடல்கள்"
    before = re.search(
        rf"{_B_LEFT}({_NUM_PATTERN})\s+(?:[^\d\s]+\s+){{0,3}}?{_SONG_NOUN}{_B_RIGHT}", text
    )
    # Or noun before number (common in Tamil: "தமிழ் பாடல்கள் 5 வேண்டும்", "பாடல்கள் ஐந்து")
    after = re.search(rf"{_B_LEFT}{_SONG_NOUN}\s+({_NUM_PATTERN}){_B_RIGHT}", text)
    # Or "... songs ..., 6 of them"
    of_them = (
        re.search(rf"{_B_LEFT}({_NUM_PATTERN})\s+of\s+them{_B_RIGHT}", text)
        if re.search(rf"{_B_LEFT}{_SONG_NOUN}{_B_RIGHT}", text)
        else None
    )
    match = after or before or of_them
    if match:
        count = _parse_number(match.group(1))
        if count and 1 <= count <= max_size:
            return m.SetLength(op="set_length", count=count)
    return None


def query_in_message(query: str, message: str) -> bool:
    """True only when a searched song title actually came from the user's message."""
    return _match_text_variants(query, message, 78)


def is_similarity_request(message: str) -> bool:
    text = message.lower()
    has_like = bool(
        re.search(
            rf"{_B_LEFT}(?:like|similar to|feel like|sounds? like|como|estilo|"
            rf"மாதிரி|போல|maari|madhiri){_B_RIGHT}",
            text,
        )
    )
    has_direct_add = bool(
        re.search(rf"{_B_LEFT}(?:add|include|put|a[ñn]ade|agrega|சேர்){_B_RIGHT}", text)
    )
    return has_like and not has_direct_add


def wants_collection(message: str) -> bool:
    text = message.lower()
    return bool(
        re.search(
            rf"{_B_LEFT}(?:playlist|mix|list|lista|பட்டியல்|songs|tracks|canciones|"
            rf"temas|பாடல்கள்|பாட்டுகள்){_B_RIGHT}",
            text,
        )
    )


def total_seconds(state: dict, songs: dict[int, dict]) -> int:
    return sum(songs[i["song_id"]]["duration_sec"] for i in state["items"])


@dataclass
class OperationContext:
    searcher: Searcher
    profile: Profile
    message: str = ""
    default_size: int = 10
    max_size: int = 50
    seen_ids: set[int] = field(default_factory=set)  # ids returned by tools in this run
    named_ids: set[int] = field(default_factory=set)  # ids found by a user-typed title lookup
    reference_ids: set[int] = field(default_factory=set)  # ids used as similar_songs seeds
    notes: list[str] = field(default_factory=list)
    songs: dict[int, dict] = field(default_factory=dict)

    def __post_init__(self):
        self.songs = {s["id"]: s for s in self.searcher.repo.all_songs()}


def reason_for(song: dict, profile: Profile) -> str:
    text = f"{song['mood'].replace(',', ', ')}; {song['tempo']} tempo, {song['bass']} bass"
    if song["id"] in profile.liked_ids:
        return f"{text}; you liked this song"
    if song_people_names(song) & profile.liked_artists:
        return f"{text}; you liked this artist"
    if song["language"] in profile.preferred_languages:
        return f"{text}; one of your preferred languages"
    return text


def _item(song: dict, ctx: OperationContext, added_by: str = "mood", reason: str = "") -> dict:
    return {
        "song_id": song["id"],
        "added_by": added_by,
        "reason": m.clean_text(reason, 120) or reason_for(song, ctx.profile),
    }


def _languages(state: dict, ctx: OperationContext) -> list[str]:
    if state["brief"]["languages"]:
        return state["brief"]["languages"]
    present = {ctx.songs[i["song_id"]]["language"] for i in state["items"]}
    return sorted(present) or ctx.profile.preferred_languages


def _candidates(
    state: dict, ctx: OperationContext, languages: list[str] | None = None
) -> list[dict]:
    used = {i["song_id"] for i in state["items"]}
    pool = ctx.searcher.repo.filter_songs(languages or _languages(state, ctx))
    pool = [s for s in pool if s["id"] not in used and s["id"] not in ctx.profile.skipped_ids]
    brief = state["brief"]
    return ctx.searcher.rank(pool, ctx.profile, brief["description"], brief["moods"])


def _require_present(state: dict, song_id: int) -> int:
    for index, item in enumerate(state["items"]):
        if item["song_id"] == song_id:
            return index
    raise OperationError(f"song_id {song_id} is not in the playlist")


# --- one function per operation -----------------------------------------------
def add_songs(state: dict, op: m.AddSongs, ctx: OperationContext) -> None:
    allowed = set(
        state["brief"]["languages"] or {ctx.songs[i["song_id"]]["language"] for i in state["items"]}
    )
    mentioned = languages_in(ctx.message)
    present = {i["song_id"] for i in state["items"]}
    for choice in op.songs:
        song = ctx.songs.get(choice.song_id)
        if not song or (choice.song_id not in ctx.seen_ids and choice.song_id not in present):
            raise OperationError(
                f"unknown song_id {choice.song_id}; only use ids returned by search"
            )
        named = named_in_message(song["title"], ctx.message)
        if song["id"] in present:
            ctx.notes.append(f"{song['title']} is already in the playlist.")
            continue
        if ctx.profile.blocks(song):
            ctx.notes.append(f"Left out {song['title']}: you blocked this artist.")
            continue
        looked_up = song["id"] in ctx.named_ids
        if allowed and song["language"] not in allowed:
            if not (named or looked_up or song["language"] in mentioned):
                ctx.notes.append(f"Left out {song['title']}: language not requested.")
                continue
            state["brief"]["languages"] = sorted(allowed | {song["language"]})
            allowed.add(song["language"])
        # Protect songs the user explicitly asked to include, not model-picked or style-seed tracks.
        is_ref = song["id"] in ctx.reference_ids or is_similarity_request(ctx.message)
        asked = (named or choice.requested_by_user or looked_up) and not (
            is_ref and not choice.requested_by_user
        )
        added_by = "user" if asked else "mood"
        state["items"].append(_item(song, ctx, added_by, choice.reason))
        present.add(song["id"])


def remove_songs(state: dict, op: m.RemoveSongs, ctx: OperationContext) -> None:
    if not op.song_ids and (not op.filter or not op.filter.model_dump(exclude_none=True)):
        raise OperationError("remove_songs needs song_ids or a filter")
    for song_id in op.song_ids:
        _require_present(state, song_id)

    def matches(song: dict) -> bool:
        if song["id"] in op.song_ids:
            return True
        f = op.filter
        if not f or not f.model_dump(exclude_none=True):
            return False
        return all(
            (
                not f.tempo or song["tempo"] == f.tempo,
                not f.bass or song["bass"] == f.bass,
                not f.language or song["language"] == f.language,
                not f.mood or f.mood.strip().lower() in mood_tags(song["mood"]),
                not f.artist or song_artist_score(f.artist, song) >= 85,
            )
        )

    before = len(state["items"])
    state["items"] = [i for i in state["items"] if not matches(ctx.songs[i["song_id"]])]
    if len(state["items"]) == before:
        ctx.notes.append("No songs in the playlist matched what you asked to remove.")


def adjust_sound(state: dict, op: m.AdjustSound, ctx: OperationContext) -> None:
    """Swap up to half of the playlist (mood-added songs only) toward the requested sound."""
    levels = LEVELS[op.attribute]
    sign = 1 if op.direction == "more" else -1

    def level(song_id: int) -> int:
        return sign * levels.index(ctx.songs[song_id][op.attribute])

    best = max(sign * i for i in range(3))
    weakest = sorted(
        (
            i
            for i, item in enumerate(state["items"])
            if item["added_by"] == "mood" and level(item["song_id"]) < best
        ),
        key=lambda i: level(state["items"][i]["song_id"]),
    )[: (len(state["items"]) + 1) // 2]
    swapped = 0
    for index in weakest:
        current = level(state["items"][index]["song_id"])
        pool = [s for s in _candidates(state, ctx) if level(s["id"]) > current]
        if not pool:
            continue
        pick = max(pool, key=lambda s: level(s["id"]))  # max keeps the ranking order on ties
        state["items"][index] = _item(pick, ctx)
        swapped += 1
    if not swapped:
        ctx.notes.append(f"No better matches for {op.direction} {op.attribute} here.")
    elif swapped < len(weakest):
        ctx.notes.append(f"Only {swapped} song(s) could be swapped for {op.attribute}.")


def change_language(state: dict, op: m.ChangeLanguage, ctx: OperationContext) -> None:
    current = set(
        state["brief"]["languages"] or {ctx.songs[i["song_id"]]["language"] for i in state["items"]}
    )
    if set(op.languages) - current - languages_in(ctx.message):
        raise OperationError(
            "the user did not name that language; use ask_user to get permission first"
        )
    state["brief"]["languages"] = list(dict.fromkeys(op.languages))
    short = 0
    kept_user = 0
    result = []
    for item in state["items"]:
        if ctx.songs[item["song_id"]]["language"] in op.languages:
            result.append(item)
        elif item["added_by"] == "user":
            result.append(item)
            kept_user += 1
        else:
            used = {i["song_id"] for i in result}
            pool = [s for s in _candidates(state, ctx, op.languages) if s["id"] not in used]
            if pool:
                result.append(_item(pool[0], ctx))
            else:
                short += 1
    state["items"] = result
    if kept_user:
        ctx.notes.append(f"Kept {kept_user} song(s) you added in another language.")
    if short:
        ctx.notes.append(f"Not enough songs in that language: {short} fewer than before.")


def reorder(state: dict, op: m.Reorder, ctx: OperationContext) -> None:
    items = state["items"]
    if op.song_id is not None and op.position is not None:
        item = items.pop(_require_present(state, op.song_id))
        items.insert(min(op.position - 1, len(items)), item)
        return
    if op.by is None:
        raise OperationError("reorder needs 'by', or song_id with position")

    def song(item: dict) -> dict:
        return ctx.songs[item["song_id"]]

    if op.by == "shuffle":
        random.shuffle(items)
    elif op.by == "reverse":
        items.reverse()
    elif op.by in ("tempo_up", "tempo_down"):
        items.sort(
            key=lambda i: LEVELS["tempo"].index(song(i)["tempo"]), reverse=op.by == "tempo_down"
        )
    elif op.by == "bass_down":
        items.sort(key=lambda i: LEVELS["bass"].index(song(i)["bass"]), reverse=True)
    else:
        items.sort(key=lambda i: str(song(i)[op.by]).lower())


def rename(state: dict, op: m.Rename, ctx: OperationContext) -> None:
    name = m.clean_text(op.name, 80)
    if not name:
        raise OperationError("name is empty")
    state["name"] = name


def set_length(state: dict, op: m.SetLength, ctx: OperationContext) -> None:
    if (op.count is None) == (op.minutes is None):
        raise OperationError("set_length needs exactly one of count or minutes")
    items = state["items"]

    def too_long() -> bool:
        if op.count is not None:
            return len(items) > op.count
        return total_seconds(state, ctx.songs) > op.minutes * 60 + 120

    def too_short() -> bool:
        if len(items) >= ctx.max_size:
            return False
        if op.count is not None:
            return len(items) < op.count
        return total_seconds(state, ctx.songs) < op.minutes * 60 - 90

    while too_long():
        removable = [i for i, item in enumerate(items) if item["added_by"] == "mood"]
        if not removable:
            ctx.notes.append("Kept all songs you added, so the playlist is longer than asked.")
            break
        items.pop(removable[-1])
    for song in _candidates(state, ctx):
        if not too_short():
            break
        items.append(_item(song, ctx))
    if too_short():
        ctx.notes.append(f"Only {len(items)} songs match; the catalog has no more.")


def remove_duplicates(state: dict, op: m.RemoveDuplicates, ctx: OperationContext) -> None:
    keep: dict[int, dict] = {}
    for item in state["items"]:
        if item["song_id"] not in keep or item["added_by"] == "user":
            keep[item["song_id"]] = item
    result = [i for i in state["items"] if keep[i["song_id"]] is i]
    if len(result) == len(state["items"]):
        ctx.notes.append("There were no duplicates.")
    state["items"] = result


def replace_song(state: dict, op: m.ReplaceSong, ctx: OperationContext) -> None:
    index = _require_present(state, op.song_id)
    old = ctx.songs[op.song_id]
    used = {i["song_id"] for i in state["items"]}
    allowed_langs = set(_languages(state, ctx) or [old["language"]])
    versions = [
        s
        for s in ctx.searcher.rank(list(ctx.songs.values()), ctx.profile)
        if s["id"] not in used
        and s["language"] in allowed_langs
        and base_title(s["title"]) == base_title(old["title"])
    ]
    pool = versions or ctx.searcher.similar(old, ctx.profile, 1, sorted(allowed_langs), used)
    if not pool:
        ctx.notes.append(f"No replacement found for {old['title']}.")
        return
    reason = f"another version of {old['title']}" if versions else f"similar to {old['title']}"
    state["items"][index] = _item(pool[0], ctx, reason=reason)


HANDLERS = {
    "add_songs": add_songs,
    "remove_songs": remove_songs,
    "adjust_sound": adjust_sound,
    "change_language": change_language,
    "reorder": reorder,
    "rename": rename,
    "set_length": set_length,
    "remove_duplicates": remove_duplicates,
    "replace_song": replace_song,
}


def apply_operations(state: dict, ops: list[m.Operation], ctx: OperationContext) -> dict:
    """All or nothing: returns a new state, or raises OperationError."""
    added_ids = {c.song_id for op in ops if op.op == "add_songs" for c in op.songs}
    removed_ids = {sid for op in ops if op.op == "remove_songs" for sid in op.song_ids}
    overlap = added_ids & removed_ids
    if overlap:
        raise OperationError(
            f"contradictory ops: song_id(s) {sorted(overlap)} were both added and removed in one "
            "propose_changes call; retry without cancelling out the songs you added"
        )
    new = copy.deepcopy(state)
    ctx.notes.clear()
    for op in ops:
        before_ids = {i["song_id"] for i in new["items"]}
        HANDLERS[op.op](new, op, ctx)
        if op.op == "remove_songs" and added_ids:
            after_ids = {i["song_id"] for i in new["items"]}
            cancelled = (before_ids - after_ids) & added_ids
            if cancelled:
                raise OperationError(
                    f"contradictory ops: song_id(s) {sorted(cancelled)} were both added and "
                    "removed in one propose_changes call; retry without cancelling out the songs "
                    "you added"
                )
        if len(new["items"]) > ctx.max_size:
            del new["items"][ctx.max_size :]
            ctx.notes.append(f"Playlists are limited to {ctx.max_size} songs.")
    return new


def diff(base: dict, new: dict, songs: dict[int, dict]) -> dict:
    """What changes if `new` is approved. Protection is enforced here, for every operation."""
    before = [i["song_id"] for i in base["items"]]
    after = [i["song_id"] for i in new["items"]]
    remaining = list(after)
    removed = []
    for song_id in before:
        if song_id in remaining:
            remaining.remove(song_id)
        else:
            removed.append(song_id)
    added = remaining
    protected = sorted(
        {i["song_id"] for i in base["items"] if i["added_by"] == "user"} - set(after)
    )
    common_before = [s for s in before if s in after]
    common_after = [s for s in after if s in before]
    destructive = bool(protected) or (len(before) >= 4 and len(removed) * 2 > len(before))
    return {
        "added": added,
        "removed": removed,
        "protected_removals": protected,
        "reordered": (
            common_before != common_after and sorted(common_before) == sorted(common_after)
        ),
        "renamed": [base["name"], new["name"]] if base["name"] != new["name"] else None,
        "count": [len(before), len(after)],
        "seconds": [total_seconds(base, songs), total_seconds(new, songs)],
        "needs_confirmation": destructive,
        "changed": base["items"] != new["items"] or base["name"] != new["name"],
    }
