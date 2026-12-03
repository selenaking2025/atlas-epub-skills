## Feishu / Lark documents (logged-in capture)

Feishu/Lark docx and wiki pages (`*.feishu.cn`, `*.feishu.net`, `*.larksuite.com`,
`*.larkoffice.com` with a `/wiki`, `/docx`, `/docs`, or `/sheets` path) are NOT
plain HTML. They are single-page apps with **block virtualization**: only the
blocks inside the current viewport exist in the DOM, so a normal fetch (and the
previous "only the first screen" behaviour) cannot capture the whole document.

These URLs are auto-detected and routed to a dedicated adapter that drives your
**already-logged-in Chrome** through the shared `web-cli` daemon: it opens the
doc, scrolls through it in small steps, de-duplicates blocks by their stable
`data-record-id`, and re-assembles them in reading order into clean Markdown
(headings, paragraphs, ordered/unordered/nested lists, to-dos, code blocks,
quotes, tables, dividers, images). No Feishu app id / secret is required.

```bash
# Single doc or wiki page — same command, auto-detected:
python3 "$SKILL_DIR/scripts/cli.py" archive \
  --url "https://your-space.feishu.cn/wiki/XXXXXXXX" \
  --output-dir ./outputs/feishu-doc

# Embed images too (fetched in-page as base64, then saved as local files):
python3 "$SKILL_DIR/scripts/cli.py" archive \
  --url "https://your-space.feishu.cn/docx/XXXXXXXX" \
  --output-dir ./outputs/feishu-doc \
  --download-images
```

Prerequisites:

- the `web-cli` daemon is running and its Chrome extension is paired
  (`web-cli status` shows `extensionConnected: true`);
- Chrome is logged into the Feishu/Lark account that can open the document.

Behaviour and limits:

- Without `--download-images`, images become a `[图片]` placeholder (Feishu image
  URLs are `blob:`/auth-gated and would 403 as plain links); with it they are
  fetched inside the page and stored under `assets/`.
- Tables and code blocks are best-effort; uncommon block types (mind-maps,
  embedded cards, Base tables, flowcharts) degrade to text/placeholder.
- **Whole-wiki recursion is not automatic.** The wiki sibling tree is not
  exposed in the docx view and the internal tree API is CSRF-gated, so capture a
  whole space by passing multiple doc URLs to `batch` (see below) rather than a
  single space URL.

Tuning (environment variables, all optional):

- `WEB2MD_FEISHU_SUBSTEPS` (default 2) — scroll sub-steps per capture call;
- `WEB2MD_FEISHU_WAIT_MS` (default 320) — render wait after each scroll step;
- `WEB2MD_FEISHU_STEP_FRAC` (default 0.8) — scroll distance as a fraction of the viewport;
- `WEB2MD_FEISHU_READY_TIMEOUT` (default 30) — seconds to wait for first render;
- `WEB2MD_WEBCLI_BIN` (default `web-cli`) — path to the web-cli binary.
