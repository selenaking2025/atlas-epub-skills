from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from book_cover_skill.providers import get_provider
from book_cover_skill.providers.base import ProviderRequest


class ProviderResolutionTests(unittest.TestCase):
    def test_supported_providers_resolve(self):
        self.assertEqual(get_provider("mock").name, "mock")
        self.assertEqual(get_provider("openai").name, "openai")
        self.assertEqual(get_provider("gemini").name, "gemini")
        self.assertEqual(get_provider("openai-compatible").name, "openai-compatible")

    def test_unknown_provider_rejected(self):
        with self.assertRaises(KeyError):
            get_provider("unknown-provider")

    def test_openai_compatible_uses_metadata_base_url(self):
        provider = get_provider("openai-compatible")
        fake_response = MagicMock()
        fake_response.json.return_value = {
            "data": [{"b64_json": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="}]
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cover.png"
            req = ProviderRequest(
                positive_prompt="test prompt",
                negative_prompt="none",
                output_path=out,
                model="custom-image-model",
                metadata={"base_url": "https://example.invalid/v1/"},
            )
            with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=False), \
                 patch("book_cover_skill.providers.openai_compatible.requests.post", return_value=fake_response) as mock_post:
                result = provider.generate(req)
            self.assertEqual(result.status, "ok")
            self.assertTrue(out.exists())
            called_url = mock_post.call_args.args[0]
            self.assertEqual(called_url, "https://example.invalid/v1/images/generations")


if __name__ == "__main__":
    unittest.main()
