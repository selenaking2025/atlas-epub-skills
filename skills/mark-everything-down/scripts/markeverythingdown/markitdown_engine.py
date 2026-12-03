from __future__ import annotations

import importlib.util

from .context import ConversionContext
from .dependencies import markitdown_required_message


def convert_with_markitdown(context: ConversionContext) -> str | None:
    if importlib.util.find_spec("markitdown") is None:
        context.warnings.append(markitdown_required_message())
        return None
    try:
        from markitdown import MarkItDown  # type: ignore
    except ImportError as exc:
        context.warnings.append(f"Could not import markitdown: {exc}")
        return None
    try:
        result = MarkItDown().convert(context.source or str(context.input_path))
    except Exception as exc:
        context.warnings.append(f"markitdown conversion failed: {exc}")
        return None
    markdown = getattr(result, "markdown", None) or getattr(result, "text_content", None)
    return markdown if isinstance(markdown, str) else None
