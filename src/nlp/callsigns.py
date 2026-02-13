import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

# Airline name to ICAO code mapping
AIRLINE_MAP = {
    "united": "UAL", "southwest": "SWA", "american": "AAL",
    "delta": "DAL", "alaska": "ASA", "jetblue": "JBU",
    "spirit": "NKS", "frontier": "FFT", "skywest": "SKW",
    "republic": "RPA", "envoy": "ENY", "mesa": "ASH",
    "endeavor": "EDV", "cactus": "AWE", "speedbird": "BAW",
    "citrus": "AWE", "shamrock": "EIN", "air canada": "ACA",
    "westjet": "WJA", "compass": "CPZ",
}

# GA aircraft types commonly used as callsign prefix
GA_TYPES = (
    "cessna|skyhawk|skylane|cherokee|cirrus|bonanza|warrior|archer|"
    "piper|mooney|cardinal|baron|king air|citation|twin cessna|"
    "diamondstar|diamond|lancair|rv|experimental"
)

# Compile patterns once
_AIRLINE_NAMES = "|".join(re.escape(k) for k in sorted(AIRLINE_MAP.keys(), key=len, reverse=True))

PATTERNS = [
    # N-numbers: N followed by 1-5 alphanumeric characters
    (re.compile(r"\b[Nn]\s*(\d[\s\d]{0,4}[A-Za-z]{0,2})\b"), "n_number"),
    # Airline + flight number: "United 437", "Southwest 1234A"
    (re.compile(r"\b(" + _AIRLINE_NAMES + r")\s+(\d{1,4}[A-Za-z]?)\b", re.IGNORECASE), "airline"),
    # GA type + short callsign: "Cessna 34 Alpha", "Skyhawk 21 Kilo"
    (re.compile(r"\b(" + GA_TYPES + r")\s+(.{2,15}?)\b", re.IGNORECASE), "ga_type"),
]


class CallsignExtractor:
    """Extracts aviation callsigns from transcribed text."""

    def __init__(self, airlines_file: str = None):
        self.airline_map = dict(AIRLINE_MAP)
        if airlines_file and Path(airlines_file).exists():
            with open(airlines_file) as f:
                extra = json.load(f)
            self.airline_map.update(extra)

    def extract(self, text: str) -> list:
        """Return list of extracted callsign dicts from text."""
        callsigns = []
        seen_spans = set()

        for pattern, ctype in PATTERNS:
            for match in pattern.finditer(text):
                span = (match.start(), match.end())
                # Avoid overlapping matches
                if any(s[0] <= span[0] < s[1] or s[0] < span[1] <= s[1] for s in seen_spans):
                    continue
                seen_spans.add(span)
                callsigns.append({
                    "raw": match.group(0),
                    "type": ctype,
                    "formatted": self._format(match, ctype),
                    "span": span,
                })

        return callsigns

    def _format(self, match, ctype: str) -> str:
        if ctype == "n_number":
            digits = re.sub(r"\s+", "", match.group(1))
            return f"N{digits}".upper()
        elif ctype == "airline":
            airline = match.group(1).lower()
            icao = self.airline_map.get(airline, airline.upper()[:3])
            return f"{icao}{match.group(2)}"
        elif ctype == "ga_type":
            return f"{match.group(1).title()} {match.group(2).strip()}"
        return match.group(0).upper()
