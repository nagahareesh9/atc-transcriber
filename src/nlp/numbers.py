import re

# Word to digit mapping (including ICAO pronunciations)
WORD_TO_DIGIT = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "tree": "3",
    "four": "4", "fower": "4", "five": "5", "fife": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "niner": "9",
}

RUNWAY_SUFFIX = {"left": "L", "right": "R", "center": "C"}

_NUM_WORDS = "|".join(WORD_TO_DIGIT.keys())
_NUM_WORD_RE = re.compile(r"\b(" + _NUM_WORDS + r")\b", re.IGNORECASE)


def _words_to_digits(text: str) -> str:
    """Convert a string of number words to digit string. 'two seven zero' -> '270'"""
    digits = []
    for word in text.split():
        w = word.lower().strip(".,")
        if w in WORD_TO_DIGIT:
            digits.append(WORD_TO_DIGIT[w])
    return "".join(digits)


class AviationNumberNormalizer:
    """Formats spoken aviation numbers for display."""

    def format_for_display(self, text: str) -> str:
        text = self._format_runways(text)
        text = self._format_frequencies(text)
        text = self._format_altimeter(text)
        text = self._format_squawk(text)
        text = self._format_headings(text)
        text = self._format_altitudes(text)
        return text

    def _format_runways(self, text: str) -> str:
        """'runway two seven left' -> 'runway 27L'"""
        pattern = re.compile(
            r"\brunway\s+(" + _NUM_WORDS + r")\s+(" + _NUM_WORDS + r")"
            r"(?:\s+(left|right|center))?\b",
            re.IGNORECASE,
        )

        def replace(m):
            d1 = WORD_TO_DIGIT.get(m.group(1).lower(), m.group(1))
            d2 = WORD_TO_DIGIT.get(m.group(2).lower(), m.group(2))
            suffix = RUNWAY_SUFFIX.get(m.group(3).lower(), "") if m.group(3) else ""
            return f"runway {d1}{d2}{suffix}"

        return pattern.sub(replace, text)

    def _format_frequencies(self, text: str) -> str:
        """'one two three point four five' -> '123.45'"""
        pattern = re.compile(
            r"\b((?:(?:" + _NUM_WORDS + r")\s+){2,3})point\s+"
            r"((?:(?:" + _NUM_WORDS + r")\s*){1,3})\b",
            re.IGNORECASE,
        )

        def replace(m):
            before = _words_to_digits(m.group(1))
            after = _words_to_digits(m.group(2))
            return f"{before}.{after}"

        return pattern.sub(replace, text)

    def _format_altimeter(self, text: str) -> str:
        """'altimeter two niner niner two' -> 'altimeter 29.92'"""
        pattern = re.compile(
            r"\baltimeter\s+((?:(?:" + _NUM_WORDS + r")\s+){3,4}(?:" + _NUM_WORDS + r"))\b",
            re.IGNORECASE,
        )

        def replace(m):
            digits = _words_to_digits(m.group(1))
            if len(digits) == 4:
                return f"altimeter {digits[:2]}.{digits[2:]}"
            return f"altimeter {digits}"

        return pattern.sub(replace, text)

    def _format_squawk(self, text: str) -> str:
        """'squawk one two zero zero' -> 'squawk 1200'"""
        pattern = re.compile(
            r"\bsquawk\s+((?:(?:" + _NUM_WORDS + r")\s+){3}(?:" + _NUM_WORDS + r"))\b",
            re.IGNORECASE,
        )

        def replace(m):
            digits = _words_to_digits(m.group(1))
            return f"squawk {digits}"

        return pattern.sub(replace, text)

    def _format_headings(self, text: str) -> str:
        """'heading two seven zero' -> 'heading 270'"""
        pattern = re.compile(
            r"\bheading\s+((?:(?:" + _NUM_WORDS + r")\s+){2}(?:" + _NUM_WORDS + r"))\b",
            re.IGNORECASE,
        )

        def replace(m):
            digits = _words_to_digits(m.group(1))
            return f"heading {digits}"

        return pattern.sub(replace, text)

    def _format_altitudes(self, text: str) -> str:
        """'flight level three five zero' -> 'FL350'"""
        pattern = re.compile(
            r"\bflight level\s+((?:(?:" + _NUM_WORDS + r")\s+){2}(?:" + _NUM_WORDS + r"))\b",
            re.IGNORECASE,
        )

        def replace(m):
            digits = _words_to_digits(m.group(1))
            return f"FL{digits}"

        return pattern.sub(replace, text)
