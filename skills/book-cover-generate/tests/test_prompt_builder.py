import unittest
from book_cover_skill.models import BookBrief
from book_cover_skill.style_library import get_style
from book_cover_skill.concept_planner import plan_concepts
from book_cover_skill.prompt_builder import build_prompt_package


class PromptBuilderTest(unittest.TestCase):
    def test_chinese_prompt_has_direct_text_and_language_rule(self):
        brief = BookBrief(title="时间的灰烬", subtitle="一部关于记忆与文明的小说", author="林远", genre="sci-fi", language="zh-CN")
        style = get_style("atmospheric-sci-fi")
        concept = plan_concepts(brief, style, count=1)[0]
        package = build_prompt_package(brief, concept)
        self.assertIn("时间的灰烬", package.positive_prompt)
        self.assertIn("一部关于记忆与文明的小说", package.positive_prompt)
        self.assertIn("Simplified Chinese only", package.positive_prompt)
        self.assertIn("Do NOT create a blank poster", package.positive_prompt)
        self.assertIn("garbled text", package.negative_prompt)

    def test_english_prompt_excludes_chinese_rule(self):
        brief = BookBrief(title="The Last Signal", subtitle="A Novel", author="Ada Chen", genre="sci-fi", language="en")
        style = get_style("atmospheric-sci-fi")
        concept = plan_concepts(brief, style, count=1)[0]
        package = build_prompt_package(brief, concept)
        self.assertIn("English only", package.positive_prompt)
        self.assertIn("The Last Signal", package.positive_prompt)
        self.assertIn("Chinese characters", package.negative_prompt)


if __name__ == "__main__":
    unittest.main()
