"""Password checks and generation without a desktop or network dependency."""

import secrets
import string
import unicodedata
from dataclasses import dataclass

from zxcvbn import zxcvbn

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
    if min(len(password), len(comparison)) < MIN_RECOMMENDED_LENGTH:
        score = min(score, MAX_SHORT_SCORE)
        advice.append(f"Aim for at least {MIN_RECOMMENDED_LENGTH} characters.")
    return Assessment(score, " ".join(filter(None, advice)))


def has_unsupported_characters(text: str) -> bool:
    return any(unicodedata.category(character) in {"Cc", "Cs", "Zl", "Zp"} for character in text)


def _comparison_text(password: str) -> str:
    """Fold compatibility forms and omit common invisible formatting marks for scoring."""
    return "".join(
        character for character in unicodedata.normalize("NFKC", password)
        if unicodedata.category(character) != "Cf"
        and character != "\u034f"
        and "VARIATION SELECTOR" not in unicodedata.name(character, "")
    )


def generate_password() -> str:
    """Draw uniformly from passwords that include all four character groups."""
    while True:
        candidate = "".join(secrets.choice(ALPHABET) for _ in range(SUGGESTION_LENGTH))
        if all(any(character in group for character in candidate) for group in CHARACTER_GROUPS):
            return candidate
