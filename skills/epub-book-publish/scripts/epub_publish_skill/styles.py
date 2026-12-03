from __future__ import annotations

CLASSIC_CSS = """
body {
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.65;
  margin: 5%;
  color: #111;
}
h1, h2, h3, h4, h5, h6 {
  line-height: 1.25;
  margin: 1.35em 0 0.55em;
}
h1 { font-size: 1.9em; margin-top: 0; }
h2 { font-size: 1.45em; }
h3 { font-size: 1.2em; }
p { margin: 0 0 0.95em; text-indent: 2em; }
a { color: inherit; }
blockquote { border-left: 3px solid #777; margin: 1em 1.5em; padding-left: 1em; color: #444; }
pre { background: #f4f4f4; overflow-x: auto; padding: 0.8em; white-space: pre-wrap; }
code { font-family: ui-monospace, Menlo, Consolas, monospace; }
ul, ol { margin: 0.6em 0 1em 1.5em; }
li p { text-indent: 0; }
img { display: block; height: auto; margin: 1.2em auto; max-width: 100%; }
table { border-collapse: collapse; margin: 1em 0; width: 100%; }
th, td { border: 1px solid #ccc; padding: 0.35em 0.5em; }
.title-page { text-align: center; margin-top: 25%; }
.title-page h1 { font-size: 2.1em; }
.subtitle { font-size: 1.15em; color: #555; margin-top: 1em; text-indent: 0; }
.author { margin-top: 2.5em; font-size: 1.05em; text-indent: 0; }
.chapter-summary { border-left: 3px solid #999; color: #444; margin: 1em 0 1.2em; padding-left: 1em; text-indent: 0; }
.cover-page { text-align: center; }
.cover-page img { max-height: 95vh; max-width: 100%; }
.contents-page ol { margin: 0.6em 0 1em 1.5em; }
.contents-page li { margin: 0.25em 0; }
.contents-page a { text-decoration: none; }
.contents-page .toc-part { font-weight: 600; }
.math-block { white-space: pre-wrap; }
""".strip()

CHINESE_CSS = CLASSIC_CSS + """
body {
  font-family: "Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "SimSun", serif;
  line-height: 1.78;
}
p { text-indent: 2em; }
"""

READABLE_CSS = CLASSIC_CSS + """
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  line-height: 1.72;
}
p { text-indent: 0; margin-bottom: 1em; }
"""

CSS_PROFILES = {
    "classic": CLASSIC_CSS,
    "chinese": CHINESE_CSS,
    "readable": READABLE_CSS,
}


def css_for_profile(profile: str, language: str = "") -> str:
    profile = (profile or "").strip().lower()
    if not profile or profile == "auto":
        profile = "chinese" if language.startswith("zh") else "classic"
    return CSS_PROFILES.get(profile, CLASSIC_CSS)
