from __future__ import annotations

from ..context import ConversionContext


AUDIO_INPUT_SUFFIXES = {".wav", ".mp3", ".m4a", ".mp4"}


def is_audio_suffix(suffix: str) -> bool:
    return suffix.lower() in AUDIO_INPUT_SUFFIXES


def audio_fallback_markdown(context: ConversionContext) -> str:
    context.status = "partial"
    context.issues.append("Audio metadata only; no transcript was produced")
    return (
        f"# {context.input_path.stem}\n\n"
        f"Audio source: {context.input_path.name}\n\n"
        "MarkItDown did not return transcript text for this audio file."
    )
