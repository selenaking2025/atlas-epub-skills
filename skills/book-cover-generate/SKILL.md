---
name: book-cover-generate
namespace: atlas
canonical_name: atlas-book-cover-generate
description: >-
  Generate AI-native book covers with user-selected editorial style, diverse concepts,
  and title/subtitle/author rendered directly inside the final image. Use when the user asks
  to design or generate a book cover (生成书籍封面), needs a cover for an EPUB or publishing
  workflow, or wants cover style recommendations and concepts for a manuscript.
---

# Book Cover Generate

Use this skill when the user wants to create a professional book cover for an EPUB or publishing workflow.

This version is AI-native: the final cover image should be generated directly by an AI image model. Do not use a local script to composite the final title/subtitle/author typography unless the user explicitly asks for deterministic typography.

## Required workflow

1. Collect the book brief:
   - title
   - subtitle
   - author
   - genre
   - language mode: `zh-CN` or `en`
   - synopsis
   - audience
   - keywords
2. Recommend 4 fitting cover styles from the built-in publishing style catalog (`references/cover-styles.md`).
3. Ask which style the user selects.
4. Generate 3+ distinct concepts under the selected style.
5. Build final AI image prompts that render title, subtitle, and author directly in the cover image.
6. Use a real image provider for publishable covers.
7. Save prompts, concepts, reports, and final images.

## Style selection is mandatory

If the user has not chosen a style, run (with `SKILL_DIR` set to this skill's absolute directory path):

```bash
SKILL_DIR=/absolute/path/to/book-cover-generate
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" recommend-styles   --title "<title>"   --subtitle "<subtitle>"   --author "<author>"   --genre "<genre>"   --language zh-CN   --synopsis "<synopsis>"   --output-dir outputs/<project>
```

Then continue only after the user selects one of the recommended style IDs.

## Generate

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" generate   --title "时间的灰烬"   --subtitle "一部关于记忆与文明的小说"   --author "林远"   --genre sci-fi   --language zh-CN   --synopsis "一个文明通过记忆档案抵抗宇宙遗忘的故事。"   --style atmospheric-sci-fi   --concepts 3   --provider openai   --model gpt-image-1   --output-dir outputs/time-ashes
```

## Chinese cover rule

For Chinese covers:

- Render all visible text in Simplified Chinese only.
- Use the Chinese title as the main title.
- Use the Chinese subtitle as the subtitle.
- Do not include English title or English subtitle.
- Do not invent English labels, fake publisher names, fake awards, or random Latin letters.

## English cover rule

For English covers:

- Render all visible text in English only.
- Use the English title as the main title.
- Use the English subtitle as the subtitle.
- Do not include Chinese text.
- Do not invent extra slogans, fake awards, fake logos, or publisher names.

## Anti-homogeneity rule

If generating multiple covers, they must not look identical. Vary:

- core metaphor
- main visual object
- composition
- palette
- texture
- title placement

Do not reuse the same centered-symbol template for different books.

## Real provider note

The `mock` provider is only for testing and produces prompt cards, not publishable covers. For real covers use `openai`, `gemini`, or `openai-compatible` (with `OPENAI_BASE_URL` or `--base-url`).

## Output contract

This skill outputs `atlas-book-cover-ai-native-v1`, including:

- `brief.json`
- `selected-style.json`
- `concepts/concepts.json`
- `prompts/*.txt`
- `final/*.png`
- `reports/generation-report.json`
- `notes/design-rationale.md`

## 可靠性与续跑

生成后必须通过实际图片解码和尺寸检查。mock 只用于测试，报告固定为不可发布。真实图片未核对文字时为 `needs-text-review`；按 [文字核对记录](references/text-review.md) 将独立读图结果绑定到当前图片，核对书名、副标题和作者。复用前核对 brief、风格、提示词、模型及图片指纹；不匹配时使用新目录，或明确 `--overwrite` 保存历史后更新。
