import numpy as np

from src.core.config import EnhancerConfig


class AudioEnhancer:
    """
    Audio preprocessing optimized for VHF radio:
    1. Bandpass filter (300-3400 Hz) matching VHF AM bandwidth
    2. Noise gate to suppress cockpit background noise
    3. AGC (Automatic Gain Control) to normalize volume
    """

    def __init__(self, config: EnhancerConfig):
        self.config = config

    def enhance(self, audio: np.ndarray) -> np.ndarray:
        if not self.config.enabled or len(audio) < 1600:  # <100ms at 16kHz
            return audio
        audio = self._bandpass(audio)
        audio = self._noise_gate(audio)
        audio = self._agc(audio)
        return audio

    def _bandpass(self, audio: np.ndarray) -> np.ndarray:
        """FFT-based bandpass filter for VHF radio frequency range."""
        fft_data = np.fft.rfft(audio)
        freqs = np.fft.rfftfreq(len(audio), 1.0 / 16000)
        mask = (freqs >= self.config.bandpass_low_hz) & (freqs <= self.config.bandpass_high_hz)
        fft_data[~mask] = 0
        return np.fft.irfft(fft_data, n=len(audio)).astype(np.float32)

    def _noise_gate(self, audio: np.ndarray) -> np.ndarray:
        """Adaptive noise gate based on percentile threshold."""
        threshold = np.percentile(np.abs(audio), self.config.noise_gate_percentile)
        return np.where(np.abs(audio) > threshold, audio, 0.0).astype(np.float32)

    def _agc(self, audio: np.ndarray) -> np.ndarray:
        """RMS normalization with peak limiting."""
        rms = np.sqrt(np.mean(audio ** 2))
        if rms > 1e-6:
            audio = audio * (self.config.agc_target_rms / rms)
        peak = np.abs(audio).max()
        if peak > 0.95:
            audio = audio * (0.95 / peak)
        return audio.astype(np.float32)
