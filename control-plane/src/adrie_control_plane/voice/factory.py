"""Build one configured provider; an unconfigured one refuses instead of falling back."""

from __future__ import annotations

from typing import Literal

from adrie_control_plane.config import Settings
from adrie_control_plane.voice.adapters.elevenlabs import ElevenLabsVoice
from adrie_control_plane.voice.adapters.openai_compatible import OpenAICompatibleVoice
from adrie_control_plane.voice.ports import VoiceNotConfigured, VoiceSynthesizer

Provider = Literal["elevenlabs", "openai_compatible"]


def build_voice(settings: Settings, provider: Provider) -> VoiceSynthesizer:
    if provider == "elevenlabs":
        if settings.ADRIE_ELEVENLABS_API_KEY is None:
            raise VoiceNotConfigured("elevenlabs")
        return ElevenLabsVoice(settings.ADRIE_ELEVENLABS_API_KEY.get_secret_value())
    if settings.ADRIE_VOICE_OPENAI_COMPATIBLE_BASE_URL is None:
        raise VoiceNotConfigured("openai_compatible")
    key = settings.ADRIE_VOICE_OPENAI_COMPATIBLE_API_KEY
    return OpenAICompatibleVoice(
        str(settings.ADRIE_VOICE_OPENAI_COMPATIBLE_BASE_URL),
        key.get_secret_value() if key else None,
    )
