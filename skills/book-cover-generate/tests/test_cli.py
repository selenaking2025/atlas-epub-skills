import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from book_cover_skill.cli_entry import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bcg-cli-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_generate_without_style_requires_selection(self):
        with redirect_stdout(io.StringIO()):
            code = main([
                "generate",
                "--title", "时间的灰烬",
                "--subtitle", "一部关于记忆与文明的小说",
                "--genre", "sci-fi",
                "--output-dir", str(self.tmp),
            ])
        self.assertEqual(code, 2)
        self.assertTrue((self.tmp / "style-options.md").exists())
        result = json.loads((self.tmp / "style-options.json").read_text(encoding="utf-8"))
        self.assertEqual(len(result["recommendations"]), 4)
        self.assertFalse(any(r["style_id"].startswith("atlas-") for r in result["recommendations"]))

    def test_auto_select_style_option_is_not_available(self):
        with self.assertRaises(SystemExit):
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                main([
                    "generate",
                    "--title", "时间的灰烬",
                    "--auto-select-style",
                    "--output-dir", str(self.tmp),
                ])


if __name__ == "__main__":
    unittest.main()
