from __future__ import annotations

from ..context import ConversionContext


IMAGE_INPUT_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".tif", ".tiff", ".bmp"}


def convert_standalone_image(context: ConversionContext) -> str:
    data = context.input_path.read_bytes()
    asset = context.save_asset(data, str(context.input_path), suffix=context.input_path.suffix)
    return f"# {context.input_path.stem}\n\n![]({asset.file})"
