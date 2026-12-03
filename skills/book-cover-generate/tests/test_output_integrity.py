import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from book_cover_skill.models import BookBrief
from book_cover_skill.pipeline import generate_covers
from book_cover_skill.validators.output_validator import validate_output_image, validate_text_review


class IntegrityTest(unittest.TestCase):
    def test_invalid_provider_output_changes_overall_status(self):
        from book_cover_skill.providers.base import ProviderResult
        class InvalidProvider:
            def generate(self, request):
                request.output_path.write_text("invalid image" * 100)
                return ProviderResult(output_path=request.output_path, model="fixture", status="ok")
        with tempfile.TemporaryDirectory() as tmp, patch("book_cover_skill.pipeline.get_provider", return_value=InvalidProvider()):
            report = generate_covers(BookBrief(title="坏图片"), Path(tmp), "atmospheric-sci-fi", concepts_count=1, provider_name="openai")
            self.assertEqual(report["status"], "failed")
            self.assertFalse(report["structure_valid"])
            self.assertFalse(report["ready_for_publication"])

    def test_decodes_image_and_checks_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cover.png"
            path.write_text("fake PNG " * 200)
            self.assertFalse(validate_output_image(path).passed)
            Image.new("RGB", (8, 8)).save(path)
            self.assertFalse(validate_output_image(path).passed)
            self.assertTrue(validate_output_image(path, mock=True).passed)
            Image.new("RGB", (600, 900)).save(path)
            self.assertTrue(validate_output_image(path).passed)
            receipt = {"image_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "method": "visual", "reviewer": "fixture", "observed_text": {"title": "实测", "author": "作者"}}
            self.assertTrue(validate_text_review(path, {"title": "实测", "author": "作者"}, receipt).passed)
            self.assertFalse(validate_text_review(path, {"title": "新书"}, receipt).passed)
            path.write_bytes(path.read_bytes()[:80])
            self.assertFalse(validate_output_image(path).passed)

    def test_resume_requires_matching_inputs_and_mock_is_not_publishable(self):
        from book_cover_skill.style_library import list_styles
        style = next(s.id for s in list_styles() if s.id != "auto")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            first = generate_covers(BookBrief(title="实测", author="作者"), out, style, concepts_count=1)
            self.assertEqual(first["status"], "mock")
            self.assertFalse(first["ready_for_publication"])
            self.assertTrue(first["structure_valid"])
            again = generate_covers(BookBrief(title="实测", author="作者"), out, style, concepts_count=1)
            self.assertEqual(again["results"][0]["status"], "skipped-existing")
            with self.assertRaises(ValueError):
                generate_covers(BookBrief(title="实测", author="另一位"), out, style, concepts_count=1)
