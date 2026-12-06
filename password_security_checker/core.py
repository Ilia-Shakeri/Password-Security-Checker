"""Password checks and generation without a desktop or network dependency."""

import secrets
import string
import unicodedata
from dataclasses import dataclass

from zxcvbn import zxcvbn
from zxcvbn.adjacency_graphs import ADJACENCY_GRAPHS
from zxcvbn.matching import spatial_match

from .common_words import DICTIONARY_NAME, is_simple_word_chain, register_common_words

MAX_CHECK_LENGTH = 72
MIN_RECOMMENDED_LENGTH = 15
MAX_SHORT_SCORE = 2
SUGGESTION_LENGTH = 20
CHARACTER_GROUPS = (
    string.ascii_lowercase,
    string.ascii_uppercase,
    string.digits,
    string.punctuation,
)
ALPHABET = "".join(CHARACTER_GROUPS)
STRENGTH_LABELS = ("Very weak", "Weak", "Fair", "Strong", "Very strong")
SINGLE_LINE_MESSAGE = "Use a single line with no control characters."
ARABIC_LETTER_EQUIVALENTS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ـ": None})
# ISIRI 9147 Persian letter keys in the same physical positions as QWERTY.
_PERSIAN_KEYS = str.maketrans("ضصثقفغعهخحجچشسیبلاتنمکگظطزرذدپوژ", "qwertyuiop[]asdfghjkl;'zxcvbnm,C")
_PERSIAN_KEY_GRAPH = {"qwerty": ADJACENCY_GRAPHS["qwerty"]}


@dataclass(frozen=True)
class Assessment:
    score: int | None
    advice: str

    @property
    def label(self) -> str:
        return "" if self.score is None else STRENGTH_LABELS[self.score]


def assess_password(password: str) -> Assessment:
    """Estimate strength without returning the supplied text."""
    if not password:
        return Assessment(None, "Enter or suggest a password to check.")
    if len(password) > MAX_CHECK_LENGTH:
        return Assessment(None, f"The meter checks up to {MAX_CHECK_LENGTH} characters.")
    if has_unsupported_characters(password):
        return Assessment(None, SINGLE_LINE_MESSAGE)

    comparison = _comparison_text(password)
    if not comparison:
        return Assessment(0, "Use visible characters in your password.")
    if len(comparison) > MAX_CHECK_LENGTH:
        return Assessment(None, "This text expands past the meter's limit when checking for look-alike forms.")

    result = zxcvbn(password, max_length=MAX_CHECK_LENGTH)
    if comparison != password:
        comparison_result = zxcvbn(comparison, max_length=MAX_CHECK_LENGTH)
        if comparison_result["score"] <= result["score"]:
            result = comparison_result

    feedback = result["feedback"]
    advice = [feedback["warning"], *feedback["suggestions"]]
    score = result["score"]
    if is_simple_word_chain(comparison, _CHAIN_WORDS):
        score = min(score, 2)
        advice.insert(0, "Common words and names are easy to guess.")
    elif score <= 2 and any(match.get("dictionary_name") == DICTIONARY_NAME for match in result["sequence"]):
        advice.insert(0, "Common words and names are easy to guess.")
    if _is_simple_persian_key_walk(comparison):
        score = min(score, 2)
        advice.insert(0, "Avoid simple Persian keyboard patterns.")
    if min(len(password), len(comparison)) < MIN_RECOMMENDED_LENGTH:
        score = min(score, MAX_SHORT_SCORE)
        advice.append(f"Aim for at least {MIN_RECOMMENDED_LENGTH} characters.")
    return Assessment(score, " ".join(filter(None, advice)))


def has_unsupported_characters(text: str) -> bool:
    return any(unicodedata.category(character) in {"Cc", "Cs", "Zl", "Zp"} for character in text)


def _is_simple_persian_key_walk(text: str) -> bool:
    projected = text.translate(_PERSIAN_KEYS)
    mapped_positions = {index for index, (letter, key) in enumerate(zip(text, projected)) if letter != key}
    if len(mapped_positions) < 4:
        return False

    covered = set()
    for match in spatial_match(projected, _PERSIAN_KEY_GRAPH):
        positions = range(match["i"], match["j"] + 1)
        if len(mapped_positions.intersection(positions)) >= 3:
            covered.update(positions)

    if not mapped_positions.issubset(covered):
        return False
    extras = [character for index, character in enumerate(text) if index not in covered]
    return len(extras) <= 6 and all(
        character.isdecimal() or character.isspace() or character in string.punctuation for character in extras
    )


def _comparison_text(password: str) -> str:
    """Fold compatibility forms and omit common invisible formatting marks for scoring."""
    normalized = unicodedata.normalize("NFKC", password).translate(ARABIC_LETTER_EQUIVALENTS)
    return "".join(
        str(digit) if (digit := unicodedata.decimal(character, None)) is not None else character
        for character in normalized
        if _keep_for_comparison(character)
    )


def _keep_for_comparison(character: str) -> bool:
    name = unicodedata.name(character, "")
    category = unicodedata.category(character)
    if category == "Mn" and name.startswith("ARABIC "):
        return False
    return category != "Cf" and character != "\u034f" and "VARIATION SELECTOR" not in name


def generate_password() -> str:
    """Draw uniformly from passwords that include all four character groups."""
    while True:
        candidate = "".join(secrets.choice(ALPHABET) for _ in range(SUGGESTION_LENGTH))
        if all(any(character in group for character in candidate) for group in CHARACTER_GROUPS):
            return candidate


_CHAIN_WORDS = register_common_words(_comparison_text)
