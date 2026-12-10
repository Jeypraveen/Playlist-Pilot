"""Single registry for catalog languages, aliases, era buckets, and Latin transliteration.

Catalog languages: english, spanish, tamil, malayalam, hindi, arabic, german.
Chat/reply UI languages stay: en, es, ta (everything else replies in English).
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from rapidfuzz import fuzz, utils

CatalogLanguage = Literal[
    "english",
    "spanish",
    "tamil",
    "malayalam",
    "hindi",
    "arabic",
    "german",
]
Era = Literal["old", "mid", "new"]
CHAT_LANGUAGES = ("en", "es", "ta")


@dataclass(frozen=True)
class LanguageSpec:
    code: CatalogLanguage
    display_name: str
    iso_codes: tuple[str, ...]
    aliases: tuple[str, ...]


REGISTRY: dict[CatalogLanguage, LanguageSpec] = {
    "english": LanguageSpec(
        code="english",
        display_name="English",
        iso_codes=("en", "eng"),
        aliases=("english", "ingles", "inglés", "ஆங்கில", "ஆங்கிலம்", "angilam", "inglish"),
    ),
    "spanish": LanguageSpec(
        code="spanish",
        display_name="Spanish",
        iso_codes=("es", "spa"),
        aliases=(
            "spanish",
            "español",
            "espanol",
            "castellano",
            "latino",
            "ஸ்பானிஷ்",
            "spanis",
        ),
    ),
    "tamil": LanguageSpec(
        code="tamil",
        display_name="Tamil",
        iso_codes=("ta", "tam"),
        aliases=("tamil", "tamizh", "thamizh", "தமிழ்"),
    ),
    "malayalam": LanguageSpec(
        code="malayalam",
        display_name="Malayalam",
        iso_codes=("ml", "mal"),
        aliases=(
            "malayalam",
            "malayaalam",
            "malayala",
            "mallu",
            "மலையாளம்",
            "மலையாள",
            "മലയാളം",
        ),
    ),
    "hindi": LanguageSpec(
        code="hindi",
        display_name="Hindi",
        iso_codes=("hi", "hin"),
        aliases=(
            "hindi",
            "bollywood",
            "ஹிந்தி",
            "இந்தி",
            "indhi",
            "हिन्दी",
            "हिंदी",
        ),
    ),
    "arabic": LanguageSpec(
        code="arabic",
        display_name="Arabic",
        iso_codes=("ar", "ara"),
        aliases=(
            "arabic",
            "árabe",
            "arabe",
            "arab",
            "arabi",
            "அரபிக்",
            "அரபு",
            "عربي",
            "العربية",
        ),
    ),
    "german": LanguageSpec(
        code="german",
        display_name="German",
        iso_codes=("de", "deu", "ger"),
        aliases=(
            "german",
            "deutsch",
            "alemán",
            "aleman",
            "alemana",
            "ஜெர்மன்",
        ),
    ),
}

CATALOG_LANGUAGE_CODES: tuple[CatalogLanguage, ...] = tuple(REGISTRY.keys())
LANGUAGE_WORDS: dict[str, tuple[str, ...]] = {k: v.aliases for k, v in REGISTRY.items()}
ISO_TO_CATALOG: dict[str, CatalogLanguage] = {
    iso: spec.code for spec in REGISTRY.values() for iso in (spec.code, *spec.iso_codes)
}


def era_for_year(year: int | None) -> Era | None:
    if year is None:
        return None
    if year < 1990:
        return "old"
    if year <= 2009:
        return "mid"
    return "new"


def resolve_language_code(raw: str | None) -> CatalogLanguage | None:
    """Resolve an ISO code, display name, or alias to a canonical catalog language code."""
    if not raw:
        return None
    key = raw.strip().lower()
    if key in ISO_TO_CATALOG:
        return ISO_TO_CATALOG[key]
    for code, spec in REGISTRY.items():
        if key == spec.display_name.lower() or key in spec.aliases:
            return code
    return None


def languages_in_text(message: str) -> set[str]:
    """Detect explicitly named catalog languages (including typo-tolerant Latin aliases)."""
    text = message.lower()
    tokens = [t for t in utils.default_process(message).split() if len(t) >= 4]
    raw_words = set(re.findall(r"[^\s,.;:!?()\-]+", text))

    def mentioned(word: str) -> bool:
        if any(ord(c) > 127 for c in word):
            if re.search(r"[a-záéíóúüñ]", word):
                return word in raw_words
            return word in text
        if word in raw_words:
            return True
        return len(word) >= 5 and any(fuzz.ratio(t, word) >= 84 for t in tokens)

    return {lang for lang, words in LANGUAGE_WORDS.items() if any(map(mentioned, words))}


# --- Non-Latin to Latin transliteration (stdlib unicodedata) ------------------
_LATIN_LIGATURES = str.maketrans(
    {"ß": "ss", "ẞ": "SS", "œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE", "ø": "o", "Ø": "O"}
)
_ARABIC_MAP = {
    "ALEF": "a",
    "BEH": "b",
    "TEH": "t",
    "TEH MARBUTA": "a",
    "THEH": "th",
    "JEEM": "j",
    "HAH": "h",
    "KHAH": "kh",
    "DAL": "d",
    "THAL": "dh",
    "REH": "r",
    "ZAIN": "z",
    "SEEN": "s",
    "SHEEN": "sh",
    "SAD": "s",
    "DAD": "d",
    "TAH": "t",
    "ZAH": "z",
    "AIN": "a",
    "GHAIN": "gh",
    "FEH": "f",
    "QAF": "q",
    "KAF": "k",
    "LAM": "l",
    "MEEM": "m",
    "NOON": "n",
    "HEH": "h",
    "WAW": "w",
    "YEH": "y",
    "ALEF MAKSURA": "a",
    "HAMZA": "",
    "FATHA": "a",
    "KASRA": "i",
    "DAMMA": "u",
}
_INDIC_SCRIPTS = ("TAMIL ", "DEVANAGARI ", "MALAYALAM ")
_INDIC_OVERRIDES = {
    "ZHA": "zh",
    "LLA": "ll",
    "LLLA": "zh",
    "RRA": "rr",
    "NNNA": "n",
    "NNA": "n",
    "NYA": "ny",
    "NGA": "ng",
    "CA": "ch",
    "CHA": "chh",
    "SHA": "sh",
    "SSA": "sh",
    "VOCALIC R": "ri",
}


def has_non_ascii_letters(text: str | None) -> bool:
    return bool(text and any(ord(c) > 127 and c.isalpha() for c in text))


def to_latin(text: str | None) -> str | None:
    """Produce a clean ASCII Latin transliteration for matching (or None if already ASCII)."""
    if not text:
        return None
    if all(ord(c) < 128 for c in text):
        return text
    src = text.translate(_LATIN_LIGATURES)
    out: list[str] = []
    pending_a = False

    def flush_a() -> None:
        nonlocal pending_a
        if pending_a:
            out.append("a")
            pending_a = False

    for ch in src:
        if ord(ch) < 128:
            flush_a()
            out.append(ch)
            continue
        name = unicodedata.name(ch, "")
        if any(name.startswith(p) for p in _INDIC_SCRIPTS):
            for p in _INDIC_SCRIPTS:
                if name.startswith(p):
                    rest = name[len(p) :]
                    break
            if rest in ("SIGN VIRAMA", "SIGN CHANDRAKKALA"):
                pending_a = False
            elif rest.startswith("VOWEL SIGN "):
                pending_a = False
                v = rest.removeprefix("VOWEL SIGN ").removeprefix("CANDRA ").lower()
                out.append(_INDIC_OVERRIDES.get(v.upper(), v.replace("aa", "a")))
            elif rest in ("SIGN ANUSVARA",):
                flush_a()
                out.append("m")
            elif rest in ("SIGN VISARGA", "AYTHAM"):
                flush_a()
                out.append("h")
            elif rest.startswith("SIGN CHILLU "):
                flush_a()
                c = rest.removeprefix("SIGN CHILLU ").lower()
                out.append(c[:-1] if c.endswith("a") and len(c) > 1 else c)
            elif rest.startswith("LETTER "):
                flush_a()
                token = rest.removeprefix("LETTER ")
                mapped = "s" if (p == "TAMIL " and token == "CA") else _INDIC_OVERRIDES.get(token)
                if mapped is not None:
                    out.append(mapped)
                    pending_a = True
                elif token in ("A", "AA", "I", "II", "U", "UU", "E", "EE", "AI", "O", "OO", "AU"):
                    out.append(token.lower())
                else:
                    base = token.lower()
                    if base.endswith("a") and len(base) > 1:
                        out.append(base[:-1])
                        pending_a = True
                    else:
                        out.append(base)
            continue
        if name.startswith("ARABIC "):
            flush_a()
            rest = (
                name.removeprefix("ARABIC ")
                .removeprefix("LETTER ")
                .removeprefix(" WITH HAMZA ABOVE")
                .removeprefix(" WITH HAMZA BELOW")
                .removeprefix(" WITH MADDA ABOVE")
            )
            out.append(_ARABIC_MAP.get(rest, ""))
            continue
        flush_a()
        decomposed = unicodedata.normalize("NFKD", ch)
        ascii_part = "".join(c for c in decomposed if ord(c) < 128)
        out.append(ascii_part)

    flush_a()
    cleaned = " ".join("".join(out).split())
    return cleaned or text
