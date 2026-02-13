class AviationPromptBuilder:
    """
    Builds the initial_prompt for Whisper to bias toward aviation terminology.

    The initial_prompt acts as "previous transcript context" that conditions
    the decoder. Stuffing it with aviation terms dramatically improves
    recognition of callsigns, phonetic alphabet, and ATC commands.
    """

    PHONETIC_ALPHABET = (
        "Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliet "
        "Kilo Lima Mike November Oscar Papa Quebec Romeo Sierra Tango "
        "Uniform Victor Whiskey Xray Yankee Zulu"
    )

    AVIATION_NUMBERS = (
        "Zero One Two Three Four Five Six Seven Eight Niner Tree Fower Fife"
    )

    CORE_PHRASES = (
        "Cleared for takeoff. Cleared to land. Line up and wait. "
        "Hold short of runway. Contact tower. Contact ground. Contact departure. "
        "Taxi to runway. Taxi via. Cross runway. Squawk. Altimeter. "
        "Roger. Wilco. Affirmative. Negative. Unable. Say again. "
        "Traffic in sight. Go around. Extend downwind. Make short approach. "
        "Frequency change approved. Radar contact. Ident. "
        "Descend and maintain. Climb and maintain. Fly heading. "
        "Turn left heading. Turn right heading. Report. "
        "Wind. Runway. Cleared ILS approach. Cleared visual approach."
    )

    COMMON_CALLSIGNS = (
        "Cessna Skyhawk Cherokee Cirrus Bonanza Piper Mooney "
        "United Southwest American Delta Alaska JetBlue Spirit SkyWest "
        "November"
    )

    def __init__(self, custom_prompt: str = ""):
        self.custom_prompt = custom_prompt

    def build(self, mode: str = "aviation") -> str:
        if mode == "none":
            return ""
        if mode == "custom":
            return self.custom_prompt

        parts = [
            self.PHONETIC_ALPHABET,
            self.AVIATION_NUMBERS,
            self.CORE_PHRASES,
            self.COMMON_CALLSIGNS,
        ]
        if self.custom_prompt:
            parts.append(self.custom_prompt)

        prompt = " ".join(parts)
        # Whisper initial_prompt limited to ~224 tokens (~800 chars)
        return prompt[:800]
