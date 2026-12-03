from __future__ import annotations

import zipfile
import posixpath
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from pathlib import Path
from .manuscript_validator import ValidationResult


def _check_documents(zf: zipfile.ZipFile, errors: list[str], metrics: dict) -> None:
    names = zf.namelist()
    if len(set(names)) != len(names):
        errors.append("ZIP contains duplicate entries")
    for name in names:
        if name.startswith("/") or ".." in name.split("/") or "\\" in name:
            errors.append(f"Unsafe archive path: {name}")
    documents = {}
    for name in names:
        if name.endswith((".xml", ".opf", ".xhtml", ".ncx", ".svg")):
            try:
                data = zf.read(name)
                if b"<!ENTITY" in data.upper():
                    raise ValueError("XML entity declarations are unsupported")
                documents[name] = ET.fromstring(data)
            except (ET.ParseError, ValueError) as exc:
                errors.append(f"Invalid XML in {name}: {exc}")

    def target(base, href):
        parsed = urlsplit(href)
        if parsed.scheme or parsed.netloc:
            return None
        path = posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(parsed.path))) if parsed.path else base
        if path not in names:
            errors.append(f"Missing resource: {base} -> {href}")
        elif parsed.fragment and path in documents:
            ids = {e.get("id") for e in documents[path].iter()}
            if unquote(parsed.fragment) not in ids:
                errors.append(f"Missing anchor: {base} -> {href}")
        return path

    container = documents.get("META-INF/container.xml")
    rootfile = container.find(".//{*}rootfile") if container is not None else None
    opf_path = rootfile.get("full-path", "") if rootfile is not None else ""
    opf = documents.get(opf_path)
    if opf is None or opf.tag != "{http://www.idpf.org/2007/opf}package":
        errors.append("Container does not reference a valid OPF package")
    else:
        items = opf.findall("./{*}manifest/{*}item")
        item_ids = [i.get("id") for i in items]
        if None in item_ids or len(set(item_ids)) != len(item_ids):
            errors.append("OPF manifest has missing or duplicate IDs")
        mapped = {i.get("id"): i for i in items}
        for item in items:
            target(opf_path, item.get("href", ""))
        spine = [i.get("idref") for i in opf.findall("./{*}spine/{*}itemref")]
        metrics["spine"] = spine
        if not spine or len(set(spine)) != len(spine):
            errors.append("Spine is empty or contains duplicate chapters")
        for ref in spine:
            if ref not in mapped or mapped[ref].get("media-type") != "application/xhtml+xml":
                errors.append(f"Spine references missing/non-XHTML item: {ref}")
        nav = [i for i in items if "nav" in i.get("properties", "").split()]
        if len(nav) != 1:
            errors.append("EPUB requires one navigation document")
        else:
            nav_path = target(opf_path, nav[0].get("href", ""))
            nav_doc = documents.get(nav_path)
            toc = nav_doc.find(".//{*}nav[@{http://www.idpf.org/2007/ops}type='toc']") if nav_doc is not None else None
            if toc is None or not toc.findall(".//{*}a"):
                errors.append("Navigation document has no linked table of contents")
    for name, doc in documents.items():
        if name.endswith(".xhtml") and doc.tag != "{http://www.w3.org/1999/xhtml}html":
            errors.append(f"Invalid XHTML namespace: {name}")
        ids = [e.get("id") for e in doc.iter() if e.get("id")]
        if len(ids) != len(set(ids)):
            errors.append(f"Duplicate document IDs: {name}")
        for element in doc.iter():
            if element.tag.rsplit("}", 1)[-1] in {"a", "img", "link", "image", "content", "audio", "video", "source"}:
                for key in ("href", "src", "{http://www.w3.org/1999/xlink}href"):
                    if element.get(key):
                        target(name, element.get(key))
    for name in names:
        if name.endswith(".css"):
            for href in re.findall(r"url\(\s*['\"]?([^)'\"]+)", zf.read(name).decode("utf-8")):
                target(name, href.strip())


def validate_epub(path: Path | str) -> ValidationResult:
    source = Path(path).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    metrics = {"epub_path": str(source), "size_bytes": 0, "entries": 0}
    if not source.exists():
        return ValidationResult(False, [f"EPUB does not exist: {source}"], [], metrics)
    metrics["size_bytes"] = source.stat().st_size
    if source.stat().st_size < 500:
        warnings.append("EPUB file is very small")
    try:
        with zipfile.ZipFile(source, "r") as zf:
            names = zf.namelist()
            metrics["entries"] = len(names)
            if not names or names[0] != "mimetype":
                errors.append("mimetype must be the first zip entry")
            else:
                if zf.getinfo("mimetype").compress_type != zipfile.ZIP_STORED:
                    errors.append("mimetype must be stored without compression")
                mimetype = zf.read("mimetype").decode("utf-8", errors="replace")
                if mimetype != "application/epub+zip":
                    errors.append("mimetype entry is not application/epub+zip")
            required = ["META-INF/container.xml", "OPS/content.opf", "OPS/nav.xhtml", "OPS/styles/book.css"]
            for item in required:
                if item not in names:
                    errors.append(f"missing required EPUB entry: {item}")
            text_pages = [name for name in names if name.startswith("OPS/text/") and name.endswith(".xhtml")]
            metrics["text_pages"] = len(text_pages)
            if not text_pages:
                errors.append("EPUB has no text/*.xhtml content pages")
            _check_documents(zf, errors, metrics)
    except (zipfile.BadZipFile, OSError, UnicodeError, KeyError) as exc:
        errors.append(f"Cannot read EPUB archive: {exc}")
    return ValidationResult(not errors, errors, warnings, metrics)
