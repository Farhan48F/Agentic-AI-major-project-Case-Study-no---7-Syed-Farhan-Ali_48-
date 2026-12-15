"""Perception layer: wake word + voice-print (speaker verification).

Real Swar would run a wake-word model and a speaker-verification model on
the microphone stream. Here an Utterance carries the transcript plus the
facts those models would produce, so the agent logic can be tested.
"""
from dataclasses import dataclass


@dataclass
class Utterance:
    text: str                     # ASR transcript
    speaker: str = "customer"     # who actually spoke: customer / tv / stranger
    wake_word: bool = True        # did the wake-word detector fire?
    asr_confidence: float = 0.95  # ASR confidence for the transcript


@dataclass
class Percept:
    text: str
    accepted: bool
    authenticated: bool
    reason: str = ""


ENROLLED_VOICEPRINT = "customer"


def perceive(utt: Utterance, min_asr_conf: float = 0.6) -> Percept:
    """Turn raw audio facts into a percept the agent can act on."""
    if not utt.wake_word:
        return Percept(utt.text, False, False, "no wake word")
    voice_match = utt.speaker == ENROLLED_VOICEPRINT
    if not voice_match:
        return Percept(utt.text, False, False, "voice-print mismatch")
    if utt.asr_confidence < min_asr_conf:
        return Percept(utt.text, False, True, "low ASR confidence - ask to repeat")
    return Percept(utt.text, True, True)
