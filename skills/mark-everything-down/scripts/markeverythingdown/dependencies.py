from __future__ import annotations

import importlib.util
from pathlib import Path


DEPENDENCIES = [
    ("markitdown", "markitdown[docx,pdf,pptx,audio-transcription,youtube-transcription]", True),
    ("fitz", "pymupdf", False),
    ("bs4", "beautifulsoup4", False),
    ("markdownify", "markdownify", False),
    ("pydub", "pydub", True),
    ("speech_recognition", "SpeechRecognition", True),
    ("youtube_transcript_api", "youtube-transcript-api", True),
]

DEFAULT_VENV_PATH = "/tmp/mark-everything-down-media-venv"


def check_dependencies() -> int:
    missing_required: list[str] = []
    missing_optional: list[str] = []
    for import_name, package_name, required in DEPENDENCIES:
        if importlib.util.find_spec(import_name) is not None:
            continue
        if required:
            missing_required.append(package_name)
        else:
            missing_optional.append(package_name)

    if not missing_required and not missing_optional:
        print("All Python dependencies are available.")
        return 0

    if missing_required:
        print("Missing required dependencies:")
        for package_name in missing_required:
            print(f"- {package_name}")
    if missing_optional:
        print("Missing optional dependencies:")
        for package_name in missing_optional:
            print(f"- {package_name}")

    requirements_path = Path(__file__).resolve().parents[2] / "requirements.txt"
    print("\nInstall with:")
    print(f"python3 -m venv {DEFAULT_VENV_PATH}")
    print(f"{DEFAULT_VENV_PATH}/bin/python -m pip install -r {requirements_path}")
    return 1 if missing_required else 0


def markitdown_required_message() -> str:
    requirements_path = Path(__file__).resolve().parents[2] / "requirements.txt"
    return (
        "markitdown is required for --engine markitdown. "
        "Create a virtual environment and install dependencies with: "
        f"python3 -m venv {DEFAULT_VENV_PATH} && "
        f"{DEFAULT_VENV_PATH}/bin/python -m pip install -r {requirements_path}"
    )
