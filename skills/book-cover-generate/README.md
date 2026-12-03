# Book Cover Generate Skill

AI-native book cover generation for the Atlas EPUB publishing workflow.

This version generates the final cover image directly with an AI image model, **rendering the book title, subtitle, and author inside the image**, paired with mandatory style selection, anti-homogeneity concept planning, and independent visual text review.

## Core capabilities

- Curated 9-style book cover library designed specifically for publishing covers
- Mandatory 4-style recommendation step before generation
- Explicit user-selected style before rendering
- Concept planner with diversity guard across metaphor, composition, palette, and title placement
- AI-native final cover prompt builder
- Strict Chinese-only and English-only cover text rules
- Provider adapters for `openai`, `gemini`, and generic `openai-compatible` (`--base-url` / `OPENAI_BASE_URL`)

## Install

```bash
cd book-cover-generate
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional real image providers:

```bash
pip install -r requirements-providers.txt
```

## Workflow

### 1. List styles

```bash
PYTHONPATH=scripts python3 scripts/cli.py list-styles
```

### 2. Recommend styles before generation

```bash
PYTHONPATH=scripts python3 scripts/cli.py recommend-styles   --title "时间的灰烬"   --subtitle "一部关于记忆与文明的小说"   --author "林远"   --genre sci-fi   --language zh-CN   --synopsis "一个文明通过记忆档案抵抗宇宙遗忘的故事。"   --keywords "时间,文明,记忆,宇宙"   --output-dir outputs/time-ashes
```

This writes:

```text
outputs/time-ashes/style-options.md
outputs/time-ashes/style-options.json
```

The user should choose one style ID, for example:

```text
atmospheric-sci-fi
```

### 3. Generate final AI-native cover concepts

```bash
PYTHONPATH=scripts python3 scripts/cli.py generate   --title "时间的灰烬"   --subtitle "一部关于记忆与文明的小说"   --author "林远"   --genre sci-fi   --language zh-CN   --synopsis "一个文明通过记忆档案抵抗宇宙遗忘的故事。"   --keywords "时间,文明,记忆,宇宙"   --style atmospheric-sci-fi   --concepts 3   --provider openai   --model gpt-image-1   --output-dir outputs/time-ashes
```

For CI or local testing only:

```bash
PYTHONPATH=scripts python3 scripts/cli.py generate   --brief templates/brief.zh.json   --style atmospheric-sci-fi   --concepts 3   --provider mock   --output-dir outputs/time-ashes
```

The `mock` provider writes prompt-card images only. It does **not** produce publishable covers.

## Chinese vs English cover rules

Chinese cover:

```bash
--language zh-CN --title-zh "时间的灰烬" --subtitle-zh "一部关于记忆与文明的小说"
```

English cover:

```bash
--language en --title-en "The Last Signal" --subtitle-en "A Novel of Memory and Machines"
```

The prompt builder enforces:

- Chinese cover: all visible text in Simplified Chinese only.
- English cover: all visible text in English only.
- Title, subtitle, and author must be rendered directly inside the image.

## Output structure

```text
outputs/<project>/
├── brief.json
├── selected-style.json
├── style-options.md
├── concepts/
│   └── concepts.json
├── prompts/
│   ├── concept-01-final-cover-prompt.txt
│   ├── concept-01-negative-prompt.txt
│   └── concept-01-prompt-package.json
├── final/
│   ├── concept-01-title.png
│   ├── concept-02-title.png
│   └── concept-03-title.png
├── reports/
│   └── generation-report.json
└── notes/
    └── design-rationale.md
```

## Provider credentials

Use environment variables. Do not put keys into command history or checked-in files.

```text
OPENAI_API_KEY
OPENAI_BASE_URL       # optional custom endpoint for openai / openai-compatible
GEMINI_API_KEY
```

## Tests

```bash
PYTHONPATH=scripts python3 scripts/run_tests.py
PYTHONPATH=scripts python3 scripts/smoke.py
```

## Production warning

This skill now follows the requirement to let AI render the cover text directly. That is the correct product direction for AI-native covers, but it is less text-safe than deterministic typography. Chinese text may still require regeneration or revision. The workflow therefore generates multiple concepts and stores exact prompts for iteration.
