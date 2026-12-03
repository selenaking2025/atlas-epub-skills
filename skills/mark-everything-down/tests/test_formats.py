import base64
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from convert import main, convert_document
from markeverythingdown.context import ConversionContext
from markeverythingdown.formats.arxiv import LatexReadingConverter
from markeverythingdown.formats.pdf import convert_pdf_reading

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aL1kAAAAASUVORK5CYII=")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"


class FormatsTest(unittest.TestCase):
    def context(self, root, suffix):
        source = root / ("sample" + suffix)
        return ConversionContext(source, root / (suffix[1:] + ".md"), root / "assets", root / (suffix[1:] + ".json"), engine="native")

    def check(self, ctx, expected):
        text = convert_document(ctx)
        for part in expected:
            self.assertIn(part, text)
        self.assertTrue(ctx.assets)
        for asset in ctx.assets:
            self.assertTrue((ctx.output_path.parent / asset.file).is_file())
            self.assertIn(asset.file, text)
        return text

    def test_docx_text_table_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp), ".docx")
            paragraph = lambda text: f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"
            with zipfile.ZipFile(ctx.input_path, "w") as z:
                z.writestr("word/document.xml", f'<w:document xmlns:w="{W}" xmlns:a="{A}" xmlns:r="{R}"><w:body>{paragraph("中文正文")}<w:tbl><w:tr><w:tc>{paragraph("表格")}</w:tc></w:tr><w:tr><w:tc>{paragraph("数据")}</w:tc></w:tr></w:tbl><w:p><w:r><w:drawing><a:blip r:embed="img"/></w:drawing></w:r></w:p></w:body></w:document>')
                z.writestr("word/_rels/document.xml.rels", f'<Relationships xmlns="{REL}"><Relationship Id="img" Target="media/image.png" Type="image"/></Relationships>')
                z.writestr("word/media/image.png", PNG)
            self.check(ctx, ["中文正文", "表格", "数据"])

    def test_pptx_text_table_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp), ".pptx")
            with zipfile.ZipFile(ctx.input_path, "w") as z:
                z.writestr("ppt/slides/slide1.xml", f'<p:sld xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>幻灯片正文</a:t></a:r></a:p></p:txBody></p:sp><p:graphicFrame><a:graphic><a:graphicData><a:tbl><a:tr><a:tc><a:txBody><a:p><a:r><a:t>表格数据</a:t></a:r></a:p></a:txBody></a:tc></a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame><p:pic><p:blipFill><a:blip r:embed="img"/></p:blipFill></p:pic></p:spTree></p:cSld></p:sld>')
                z.writestr("ppt/slides/_rels/slide1.xml.rels", f'<Relationships xmlns="{REL}"><Relationship Id="img" Target="../media/image.png" Type="image"/></Relationships>')
                z.writestr("ppt/media/image.png", PNG)
            self.check(ctx, ["幻灯片正文", "表格数据"])

    def test_epub_preserves_spine_order_text_table_and_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp), ".epub")
            with zipfile.ZipFile(ctx.input_path, "w") as z:
                z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>')
                z.writestr("OPS/book.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="a" href="a.xhtml"/><item id="b" href="b.xhtml"/></manifest><spine><itemref idref="b"/><itemref idref="a"/></spine></package>')
                z.writestr("OPS/b.xhtml", '<html><body><h1>第一篇</h1><p>中文正文</p><table><tr><th>列名</th></tr><tr><td>表格数据</td></tr></table><img src="image.png"/></body></html>')
                z.writestr("OPS/a.xhtml", '<html><body><p>第二篇</p></body></html>')
                z.writestr("OPS/image.png", PNG)
            text = self.check(ctx, ["第一篇", "第二篇", "表格数据"])
            self.assertLess(text.index("第一篇"), text.index("第二篇"))

    def test_pdf_and_arxiv_failure_fallback(self):
        import fitz
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp), ".pdf")
            image = Path(tmp) / "image.png"
            Image.new("RGB", (16, 16), "red").save(image)
            with fitz.open() as doc:
                page = doc.new_page()
                page.insert_text((72, 72), "PDF body and table values: A 12 B 24")
                page.insert_image(fitz.Rect(72, 100, 120, 148), filename=str(image))
                doc.save(ctx.input_path)
            self.check(ctx, ["PDF body", "A 12 B 24"])
            with patch("markeverythingdown.formats.pdf.convert_arxiv_pdf_to_reading_markdown", side_effect=ValueError("broken TeX")):
                self.assertIn("PDF body", convert_pdf_reading(ctx))
            self.assertTrue(any("fallback" in w for w in ctx.warnings))

    def test_arxiv_labels_are_derived_from_each_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.context(Path(tmp), ".pdf")
            tex = r"\title{Reading fixture}\begin{document}\begin{abstract}Abstract text.\end{abstract}\section{Introduction}\label{sec:intro} Body.\section{Results}\label{sec:results} See \ref{sec:intro}.\end{document}"
            converter = LatexReadingConverter(tex, "", context=ctx, arxiv_id="fixture")
            text = converter.convert()
            self.assertEqual(converter.label_map["sec:intro"], "Section 1")
            self.assertIn("Body", text)
            with self.assertRaises(ValueError):
                LatexReadingConverter(tex + r"\input{missing}", "", context=ctx, arxiv_id="fixture").convert()

    def test_audio_placeholder_is_partial_not_a_completed_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "audio.wav"; source.write_bytes(b"RIFF fixture")
            with patch("convert.convert_with_markitdown", return_value=None):
                self.assertEqual(main([str(source), "--engine", "auto"]), 2)
            self.assertEqual(json.loads((root / "audio.assets.json").read_text())["status"], "partial")
