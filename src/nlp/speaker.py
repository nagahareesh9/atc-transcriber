import re


# Weighted pattern lists for speaker classification
CONTROLLER_PATTERNS = [
    (r"\bcleared (for takeoff|to land|for the option|to |the )", 3),
    (r"\btaxi to\b", 3),
    (r"\bhold short\b", 3),
    (r"\bcontact (tower|ground|departure|approach|center)\b", 3),
    (r"\bline up and wait\b", 3),
    (r"\bdescend and maintain\b", 3),
    (r"\bclimb and maintain\b", 3),
    (r"\bfly (runway )?heading\b", 2),
    (r"\bturn (left|right) heading\b", 2),
    (r"\bwind \d", 2),
    (r"\btraffic .{3,30} o'?clock\b", 2),
    (r"\bsquawk \d", 2),
    (r"\baltimeter \d", 2),
    (r"\bexpect\b", 1),
    (r"\breport\b", 1),
    (r"\bfrequency change approved\b", 2),
    (r"\bradar contact\b", 2),
    (r"\bident\b", 1),
]

PILOT_PATTERNS = [
    (r"\brequest\b", 2),
    (r"\bready (for|to)\b", 2),
    (r"\bwith you\b", 2),
    (r"\bchecking in\b", 2),
    (r"\blooking for traffic\b", 2),
    (r"\btraffic in sight\b", 2),
    (r"\broger\b", 1),
    (r"\bwilco\b", 2),
    (r"\bunable\b", 1),
    (r"\bsay again\b", 1),
    (r"\bgo ahead\b", 1),
    (r"\bwith information\b", 2),
]


class SpeakerDetector:
    """
    Classifies whether a transmission is from ATC or a pilot
    using text-based pattern scoring.
    """

    def classify(self, text: str) -> str:
        """Returns 'TOWER', 'PILOT', or 'UNKNOWN'."""
        text_lower = text.lower()

        ctrl_score = sum(
            weight for pattern, weight in CONTROLLER_PATTERNS
            if re.search(pattern, text_lower)
        )
        pilot_score = sum(
            weight for pattern, weight in PILOT_PATTERNS
            if re.search(pattern, text_lower)
        )

        if ctrl_score > pilot_score and ctrl_score >= 2:
            return "TOWER"
        elif pilot_score > ctrl_score and pilot_score >= 1:
            return "PILOT"
        return "UNKNOWN"
