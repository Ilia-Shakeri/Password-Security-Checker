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


@dataclass(frozen=True)
class Assessment:
    score: int | None
    advice: str

    @property
    def label(self) -> str:
        return "" if self.score is None else STRENGTH_LABELS[self.score]


def assess_password(password: str) -> Assessment:
    """Estimate the strength of the exact text and return only display data."""
    if not password:
        return Assessment(None, "Enter or suggest a password to check.")
    if len(password) > MAX_CHECK_LENGTH:
        return Assessment(None, f"The meter checks up to {MAX_CHECK_LENGTH} characters.")
    if any(unicodedata.category(character) in {"Cc", "Cs"} for character in password):
        return Assessment(None, "Use a single line with no control characters.")

    result = zxcvbn(password, max_length=MAX_CHECK_LENGTH)
    feedback = result["feedback"]
    advice = [feedback["warning"], *feedback["suggestions"]]
    score = result["score"]
    if len(password) < MIN_RECOMMENDED_LENGTH:
        score = min(score, MAX_SHORT_SCORE)
        advice.append(f"Aim for at least {MIN_RECOMMENDED_LENGTH} characters.")
    return Assessment(score, " ".join(filter(None, advice)))


def generate_password() -> str:
    """Draw uniformly from passwords that include all four character groups."""
    while True:
        candidate = "".join(secrets.choice(ALPHABET) for _ in range(SUGGESTION_LENGTH))
        if all(any(character in group for character in candidate) for group in CHARACTER_GROUPS):
            return candidate
