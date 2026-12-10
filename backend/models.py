"""Typed operations (the only way an agent can change a playlist) and API bodies."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator

from .languages import CatalogLanguage, Era, era_for_year, has_non_ascii_letters, to_latin

Language = CatalogLanguage
Tempo = Literal["slow", "medium", "fast"]
Bass = Literal["low", "medium", "high"]
Vocals = Literal["male", "female", "duet", "group", "instrumental"]
SongId = Annotated[int, Field(ge=1)]


def clean_text(value: str, limit: int) -> str:
    """Single line, no control characters, bounded length."""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())[:limit]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- operations ---------------------------------------------------------------
class SongChoice(Strict):
    song_id: SongId
    reason: str = Field("", max_length=400)
    requested_by_user: bool = False


class AddSongs(Strict):
    op: Literal["add_songs"]
    songs: list[SongChoice] = Field(min_length=1, max_length=50)


class SongFilter(Strict):
    tempo: Tempo | None = None
    bass: Bass | None = None
    language: Language | None = None
    mood: str | None = Field(None, max_length=30)
    artist: str | None = Field(None, max_length=100)


class RemoveSongs(Strict):
    op: Literal["remove_songs"]
    song_ids: list[SongId] = Field(default_factory=list, max_length=50)
    filter: SongFilter | None = None


class AdjustSound(Strict):
    op: Literal["adjust_sound"]
    attribute: Literal["bass", "tempo"]
    direction: Literal["more", "less"]


class ChangeLanguage(Strict):
    op: Literal["change_language"]
    languages: list[Language] = Field(min_length=1, max_length=3)


class Reorder(Strict):
    op: Literal["reorder"]
    by: (
        Literal[
            "tempo_up",
            "tempo_down",
            "bass_down",
            "title",
            "artist",
            "language",
            "shuffle",
            "reverse",
        ]
        | None
    ) = None
    song_id: SongId | None = None
    position: int | None = Field(None, ge=1, le=50)


class Rename(Strict):
    op: Literal["rename"]
    name: str = Field(min_length=1, max_length=80)


class SetLength(Strict):
    op: Literal["set_length"]
    count: int | None = Field(None, ge=1, le=50)
    minutes: int | None = Field(None, ge=1, le=180)


class RemoveDuplicates(Strict):
    op: Literal["remove_duplicates"]


class ReplaceSong(Strict):
    op: Literal["replace_song"]
    song_id: SongId


Operation = Annotated[
    AddSongs
    | RemoveSongs
    | AdjustSound
    | ChangeLanguage
    | Reorder
    | Rename
    | SetLength
    | RemoveDuplicates
    | ReplaceSong,
    Field(discriminator="op"),
]


class Brief(Strict):
    languages: list[Language] = Field(default_factory=list)
    moods: list[str] = Field(default_factory=list, max_length=6)
    description: str = Field("", max_length=300)


class ProposeArgs(Strict):
    ops: list[Operation] = Field(min_length=1, max_length=10)
    new_playlist: bool = False
    brief: Brief | None = None


class SearchArgs(Strict):
    query: str | None = Field(None, max_length=300)
    title: str | None = Field(None, max_length=200)
    artist: str | None = Field(None, max_length=200)
    languages: list[Language] = Field(default_factory=list)
    mood: str | None = Field(None, max_length=30)
    tempo: Tempo | None = None
    bass: Bass | None = None
    vocals: Vocals | None = None
    limit: int = Field(10, ge=1, le=25)


class SimilarArgs(Strict):
    song_id: SongId
    limit: int = Field(5, ge=1, le=15)


class CandidateSong(Strict):
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field("", max_length=200)
    singers: str | None = Field(None, max_length=300)
    composer: str | None = Field(None, max_length=200)
    film: str | None = Field(None, max_length=200)
    language: Language | None = None
    mood: str = Field("chill", max_length=100)
    tempo: Tempo = "medium"
    bass: Bass = "medium"
    vocals: Vocals = "male"
    description: str = Field("", max_length=300)
    requested_by_user: bool = False


class ProposeCandidatesArgs(Strict):
    candidates: list[CandidateSong] = Field(min_length=1, max_length=25)
    query: str | None = Field(None, max_length=300)
    languages: list[Language] = Field(default_factory=list)
    mood: str | None = Field(None, max_length=30)
    tempo: Tempo | None = None
    bass: Bass | None = None


OPERATIONS = TypeAdapter(list[Operation])


# --- API request bodies -------------------------------------------------------
class ChatIn(Strict):
    message: str = Field(min_length=1, max_length=2000)
    playlist_id: int | None = Field(None, ge=1)


class ApproveIn(Strict):
    confirm_destructive: bool = False


class NameIn(Strict):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def tidy(cls, value: str) -> str:
        value = clean_text(value, 80)
        if not value:
            raise ValueError("name is empty")
        return value


class ItemIn(Strict):
    song_id: SongId
    position: int | None = Field(None, ge=1, le=50)


class MoveIn(Strict):
    position: int = Field(ge=1, le=50)


class PreferencesIn(Strict):
    preferred_languages: list[Language] = Field(max_length=7)


class FeedbackIn(Strict):
    kind: Literal["like", "skip", "wrong_song", "block_artist"]
    song_id: SongId
    playlist_id: int | None = Field(None, ge=1)


class SongIn(Strict):
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field(min_length=1, max_length=200)
    singers: str | None = Field(None, max_length=300)
    composer: str | None = Field(None, max_length=200)
    film: str | None = Field(None, max_length=200)
    year: int | None = Field(None, ge=1900, le=2100)
    era: Era | None = None
    title_latin: str | None = Field(None, max_length=200)
    artist_latin: str | None = Field(None, max_length=200)
    language: Language
    duration_sec: int = Field(ge=30, le=1200)
    mood: str = Field(min_length=1, max_length=100)
    tempo: Tempo
    bass: Bass
    vocals: Vocals
    description: str = Field("", max_length=500)
    added_source: str = Field("admin", max_length=40)
    source: str | None = Field(None, max_length=40)
    verified: bool = False
    estimated: bool = False

    @field_validator("title", "artist")
    @classmethod
    def clean_200(cls, value: str) -> str:
        value = clean_text(value, 200)
        if not value:
            raise ValueError("value is empty")
        return value

    @field_validator("singers", "composer", "film", "title_latin", "artist_latin")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = clean_text(value, 300)
        return cleaned or None

    @field_validator("mood")
    @classmethod
    def clean_mood(cls, value: str) -> str:
        value = clean_text(value, 100)
        if not value:
            raise ValueError("mood is empty")
        return value

    @field_validator("added_source")
    @classmethod
    def clean_source(cls, value: str) -> str:
        value = clean_text(value, 40)
        if not value:
            raise ValueError("added_source is empty")
        return value

    @field_validator("source")
    @classmethod
    def clean_opt_source(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return clean_text(value, 40) or None

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return clean_text(value, 500)

    @model_validator(mode="after")
    def populate_derived(self) -> "SongIn":
        if self.era is None and self.year is not None:
            self.era = era_for_year(self.year)
        if not self.source:
            self.source = self.added_source
        if self.title_latin is None and has_non_ascii_letters(self.title):
            self.title_latin = to_latin(self.title)
        if self.artist_latin is None and has_non_ascii_letters(self.artist):
            self.artist_latin = to_latin(self.artist)
        return self
