"""Which language the Seller is writing in, decided by code: the model gets it wrong often enough
(an English message answered in Urdu script) that it cannot be left to the model.

`detect` answers only when the message shows it clearly; a short one ("5 marla", "skip") shows
nothing, and the conversation then stays in the language it was in.
"""

import re

NAMES = {
    "en": "English",
    "roman_urdu": "Roman Urdu (Urdu written in Latin letters, never Urdu script)",
    "urdu": "Urdu script",
}
_URDU_SCRIPT = re.compile(r"[؀-ۿ]")
# An explicit wish wins over the words around it: "ask me in roman urdu" is written in English.
_ASKED = (
    ("roman_urdu", re.compile(r"\broman\s+(urdu|english)\b", re.IGNORECASE)),
    ("en", re.compile(r"\b(in|speak|use)\s+english\b|\benglish\s+(please|mein|me)\b", re.I)),
    ("urdu", re.compile(r"\b(in|speak|use)\s+urdu\b|\burdu\s+(please|mein|me)\b", re.I)),
)
# Words common in one and absent from the other ("me", "to" and "is" are in both or neither).
_ROMAN_URDU = frozenset(
    "hai hy hain mein mera meri mere apna aap ap pas paas ka ki ke ko se aur nahi nahin kya "
    "kia kitna kitni chahiye ghar makan gaz kiraye kiraya bechna chahta chahti karna hun hoon "
    "wala wali bhi tha thi yeh ye woh qareeb masjid".split()
)
_ENGLISH = frozenset(
    "i have has it is are the a an and my in to for of with on this that there want sell sale "
    "rent can you please yes what how do does not our we".split()
)
_WORD = re.compile(r"[a-z']+")


def detect(message: str) -> str | None:
    """`en`, `roman_urdu` or `urdu`; None when the message does not show which."""
    for language, wish in _ASKED:
        if wish.search(message):
            return language
    if _URDU_SCRIPT.search(message):
        return "urdu"
    words = _WORD.findall(message.casefold())
    urdu = sum(word in _ROMAN_URDU for word in words)
    english = sum(word in _ENGLISH for word in words)
    if urdu >= 2 and urdu >= english:
        return "roman_urdu"
    if english >= 2 and english > urdu:
        return "en"
    return None
