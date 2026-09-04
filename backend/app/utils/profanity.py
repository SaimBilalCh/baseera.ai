"""
Lightweight profanity / offensive-language filter.

Uses a curated word-set with word-boundary matching so innocent substrings
(e.g. "Scunthorpe", "assessment") are not flagged.  No external dependencies.
"""

import re

# ── Word list ────────────────────────────────────────────────────────────────
# Common profanity, slurs, and clearly offensive terms.
# Kept deliberately conservative: the goal is to catch overt abuse, not
# to police tone or negative-but-constructive criticism.

_PROFANE_WORDS: set[str] = {
    # Explicit / vulgar
    "fuck", "fucking", "fucked", "fucker", "fck", "fuk", "motherfucker",
    "shit", "shitty", "bullshit", "horseshit",
    "damn", "dammit", "goddamn",
    "ass", "asshole", "arsehole", "arse", "jackass", "dickhead",
    "bastard", "bitch", "bitchy",
    "cock", "dick", "penis", "vagina",
    "tits", "boobs", "wanker", "wank",
    "slut", "whore", "hoe",
    "prick", "piss", "crap",
    # Slurs / hateful
    "nigger", "nigga", "faggot", "fag", "fagg", "dyke", "retard",
    "retarded", "spic", "kike", "chink", "gook", "towelhead",
    "raghead", "wetback", "beaner", "cracker",
    "tranny", "shemale",
    "cripple", "crip",
    # Threats / harassment
    "kill yourself", "kys", "go die", "die in a fire",
    # Sexual harassment
    "rape", "rapist", "molest", "pedophile", "paedophile",
    # Dehumanizing
    "scum", "vermin", "trash", "garbage",
}

# Build regex once at import time for performance.
# Each word is matched as a whole word (surrounded by non-alpha or string edges).
_pattern_parts = []
for w in _PROFANE_WORDS:
    escaped = re.escape(w)
    _pattern_parts.append(rf"(?:^|(?<=\s)|(?<=[^a-zA-Z])){escaped}(?:$|(?=\s)|(?=[^a-zA-Z]))")

PROFANITY_RE = re.compile("|".join(_pattern_parts), re.IGNORECASE)


# ── Public API ───────────────────────────────────────────────────────────────

_FRIENDLY_MESSAGE = (
    "Your feedback is welcome, including criticism and low ratings — "
    "they help us improve. However, your comment contains wording that "
    "violates our community guidelines. Please revise the wording while "
    "keeping your feedback intact."
)


def check_profanity(text: str) -> tuple[bool, str]:
    """Return ``(is_clean, message)``.

    * ``is_clean=True``  → no issues detected; *message* is empty.
    * ``is_clean=False`` → offensive content found; *message* explains
      that the user should revise their wording.
    """
    if not text or not text.strip():
        return True, ""

    if PROFANITY_RE.search(text):
        return False, _FRIENDLY_MESSAGE

    return True, ""
