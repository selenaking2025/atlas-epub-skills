import tempfile
import unittest
import zipfile
from pathlib import Path
from epub_publish_skill.manuscript import load_manuscript
from epub_publish_skill.epub_writer import write_epub
from epub_publish_skill.validators.epub_validator import validate_epub


class IntegrityTest(unittest.TestCase):
    def test_rejects_broken_xml_resources_spine_and_nav(self):
        manuscript = load_manuscript(Path(__file__).resolve().parents[1] / "examples/manuscript/example-book.json")
        with tempfile.TemporaryDirectory() as tmp:
            valid = Path(tmp) / "valid.epub"
            write_epub(manuscript, valid)
            self.assertTrue(validate_epub(valid).passed)
            for mode in ("xml", "resource", "spine", "anchor"):
                broken = Path(tmp) / f"{mode}.epub"
                with zipfile.ZipFile(valid) as src, zipfile.ZipFile(broken, "w") as dst:
                    for info in src.infolist():
                        data = src.read(info.filename)
                        if info.filename == "OPS/content.opf":
                            if mode == "xml":
                                data = b"<broken>"
                            elif mode == "spine":
                                data = data.replace(b'idref="contents"', b'idref="absent"')
                            elif mode == "resource":
                                data = data.replace(b"styles/book.css", b"styles/missing.css")
                        if mode == "anchor" and info.filename == "OPS/nav.xhtml":
                            data = data.replace(b".xhtml\"", b".xhtml#missing\"")
                        dst.writestr(info, data)
                self.assertFalse(validate_epub(broken).passed, mode)
