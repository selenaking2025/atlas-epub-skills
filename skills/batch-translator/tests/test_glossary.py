import json
import tempfile
import unittest
from pathlib import Path

from translation_skill.glossary import format_glossary, load_glossary


class GlossaryTests(unittest.TestCase):
    def test_load_json(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "g.json"
            path.write_text(json.dumps({"LLM": "大语言模型"}, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(load_glossary(path)["LLM"], "大语言模型")

    def test_format(self):
        self.assertIn("A => B", format_glossary({"A": "B"}))


if __name__ == "__main__":
    unittest.main()
