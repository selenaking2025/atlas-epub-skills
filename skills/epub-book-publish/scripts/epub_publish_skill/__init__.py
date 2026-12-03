"""EPUB Book Publish Skill package."""

__version__ = "1.1.0"

from .models import BookMetadata, BookManuscript, Chapter, Part

__all__ = ["BookMetadata", "BookManuscript", "Chapter", "Part"]
