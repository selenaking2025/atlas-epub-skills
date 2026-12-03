"""Feishu / Lark document fetcher.

Feishu docx and wiki pages are client-rendered single-page apps with aggressive
block virtualization: at any scroll position only the blocks inside the current
viewport are mounted in the DOM, and blocks that scroll out of view are
unmounted. A plain HTTP fetch therefore only ever sees the app shell, and even a
"render then read innerText" approach only captures the first screen.

This fetcher reuses the user's logged-in Chrome session through the local
``web-cli`` daemon. It opens the document in the real browser, scrolls through it
in small steps, and captures the mounted blocks after each step. Blocks are
de-duplicated by their stable ``data-record-id`` and re-assembled in reading
order into clean semantic HTML, which the existing ``html_to_markdown`` pipeline
then converts to Markdown.

Only the thin browser-driving layer needs Chrome. The pure assembly helpers
(:func:`is_feishu_url`, :func:`build_document_html`) are unit-testable without a
browser.
"""

from __future__ import annotations

import html as _html
import json
import os
import re
import subprocess
import time
from urllib.parse import urlparse

from ..models import FetchOptions, FetchResult

# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

_FEISHU_HOST_SUFFIXES = (
    ".feishu.cn",
    ".feishu.net",
    ".larksuite.com",
    ".larkoffice.com",
)
_FEISHU_EXACT_HOSTS = ("feishu.cn", "larksuite.com")
_FEISHU_PATH_SEGMENTS = ("wiki", "docx", "docs", "doc", "sheets")


def is_feishu_url(url: str) -> bool:
    """Return True for a Feishu/Lark document or wiki URL we know how to capture."""
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    host = (parsed.netloc or "").split("@")[-1].split(":")[0].lower()
    if not host:
        return False
    host_ok = host in _FEISHU_EXACT_HOSTS or any(host.endswith(s) for s in _FEISHU_HOST_SUFFIXES)
    if not host_ok:
        return False
    segments = [seg for seg in (parsed.path or "").split("/") if seg]
    return bool(segments) and segments[0] in _FEISHU_PATH_SEGMENTS


# ---------------------------------------------------------------------------
# In-page capture script (runs inside the logged-in tab via `web-cli eval`)
# ---------------------------------------------------------------------------

# Tokens are substituted per call. Each call performs a few scroll sub-steps and
# returns every qualifying block currently mounted, plus the scroll state so the
# driver knows when it has reached the bottom.
CAPTURE_JS_TEMPLATE = r"""
(async () => {
  const c = document.querySelector('.bear-web-x-container');
  if (!c) return { err: 'no_container', href: location.href, title: document.title };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  if (__RESET__) { c.scrollTop = 0; await sleep(__WAIT__); }

  const ZW = /[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]/g;
  const esc = (s) => (s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const containerTop = c.getBoundingClientRect().top;

  const absY = (el) => {
    try { return Math.round(el.getBoundingClientRect().top - containerTop + c.scrollTop); }
    catch (e) { return 0; }
  };

  const inTable = (el) => {
    const t = el.closest('.docx-table-block');
    return !!t && t !== el;
  };

  const depthOf = (el) => {
    let d = 0, p = el.parentElement;
    while (p && p !== c) {
      if (p.classList && p.classList.contains('list-wrapper')) d++;
      p = p.parentElement;
    }
    return Math.max(0, d - 1);
  };

  // Inline run -> HTML, preserving links, bold, italic, strike, inline code.
  const inlineHtml = (zone) => {
    if (!zone) return '';
    const renderLine = (line) => {
      let out = '';
      const walk = (node) => {
        node.childNodes.forEach((ch) => {
          if (ch.nodeType === 3) { out += esc(ch.nodeValue); return; }
          if (ch.nodeType !== 1) return;
          const el = ch;
          const tag = el.tagName.toLowerCase();
          if (tag === 'br') { out += '<br>'; return; }
          let cs; try { cs = getComputedStyle(el); } catch (e) { cs = {}; }
          const href = el.tagName === 'A' ? el.getAttribute('href') : null;
          const fw = parseInt(cs.fontWeight || '400', 10);
          const bold = fw >= 600;
          const italic = (cs.fontStyle || '').indexOf('italic') >= 0;
          const deco = (cs.textDecorationLine || cs.textDecoration || '');
          const strike = deco.indexOf('line-through') >= 0;
          const mono = /mono|consol|courier|menlo/i.test(cs.fontFamily || '')
            || /inline-code|codespan|inline_code/i.test(el.className || '');
          let pre = '', post = '';
          if (href) { pre += '<a href="' + esc(href) + '">'; post = '</a>' + post; }
          if (mono) { pre += '<code>'; post = '</code>' + post; }
          if (bold) { pre += '<strong>'; post = '</strong>' + post; }
          if (italic) { pre += '<em>'; post = '</em>' + post; }
          if (strike) { pre += '<del>'; post = '</del>' + post; }
          out += pre;
          if (el.childNodes.length) walk(el); else out += esc(el.textContent);
          out += post;
        });
      };
      walk(line);
      return out.replace(ZW, '').replace(/\s+$/,'');
    };
    const lines = [...zone.querySelectorAll('.ace-line')];
    if (!lines.length) return esc((zone.innerText || '').replace(ZW, '').trim());
    return lines.map(renderLine).filter((x) => x !== '').join('<br>');
  };

  // The block's own content zone, excluding any nested child blocks.
  const ownZone = (el) => {
    const clone = el.cloneNode(true);
    clone.querySelectorAll('[data-record-id]').forEach((x) => x.remove());
    return clone.querySelector('.zone-container.text-editor')
      || clone.querySelector('.zone-container')
      || clone;
  };

  const codeText = (el) => {
    const zone = ownZone(el);
    const lines = [...zone.querySelectorAll('.ace-line')];
    if (lines.length) return lines.map((l) => l.textContent.replace(ZW, '')).join('\n');
    return (zone.innerText || '').replace(ZW, '');
  };

  const tableHtml = (el) => {
    const rows = [...el.querySelectorAll('tr')];
    if (!rows.length) return '<p>' + esc((el.innerText || '').replace(ZW, '').trim()) + '</p>';
    let html = '<table>';
    rows.forEach((tr, ri) => {
      html += '<tr>';
      [...tr.children].forEach((cell) => {
        const zone = cell.querySelector('.zone-container.text-editor') || cell;
        const inner = inlineHtml(zone) || esc((cell.innerText || '').replace(ZW, '').trim());
        html += (ri === 0 ? '<th>' : '<td>') + inner + (ri === 0 ? '</th>' : '</td>');
      });
      html += '</tr>';
    });
    return html + '</table>';
  };

  const blockToObj = (el) => {
    const type = el.getAttribute('data-block-type')
      || (el.className.match(/docx-([a-z0-9_]+)-block/i) || [])[1] || 'unknown';
    const id = el.getAttribute('data-record-id');
    const o = { id, type, y: absY(el), depth: depthOf(el) };
    if (type === 'table') { o.kind = 'table'; o.html = tableHtml(el); return o; }
    if (type === 'divider') { o.kind = 'divider'; return o; }
    const img = el.querySelector('img');
    if (type === 'image' || (img && type === 'unknown')) {
      if (img) { o.kind = 'image'; o.src = img.getAttribute('src') || img.getAttribute('data-src') || ''; o.alt = img.getAttribute('alt') || ''; return o; }
    }
    if (type === 'code') {
      o.kind = 'code';
      o.code = codeText(el);
      const langEl = el.querySelector('[class*="language"], .code-block-language, .lang-select');
      o.lang = langEl ? (langEl.innerText || '').trim() : '';
      return o;
    }
    const m = type.match(/head(?:ing|er)?(\d)/i);
    if (m) { o.kind = 'heading'; o.level = Math.min(6, parseInt(m[1], 10)); }
    else if (type === 'bullet') o.kind = 'bullet';
    else if (type === 'ordered') o.kind = 'ordered';
    else if (type === 'todo') o.kind = 'todo';
    else if (type === 'quote' || type === 'quote_container') o.kind = 'quote';
    else if (type === 'callout') o.kind = 'quote';
    else if (type === 'page') o.kind = 'title';
    else o.kind = 'text';
    o.html = inlineHtml(ownZone(el));
    const todoBox = el.querySelector('.list-checkbox, [class*="checkbox"]');
    if (o.kind === 'todo' && todoBox) o.checked = /checked|active|done/i.test(todoBox.className || '');
    return o;
  };

  const TEXTY = { heading: 1, text: 1, bullet: 1, ordered: 1, quote: 1, todo: 1 };
  // The real document body lives inside the page block. Anything outside it
  // (back-reference list, comments, "mentioned by others" footer, etc.) is
  // Feishu UI chrome and must not leak into the capture.
  const pageEl = document.querySelector('[data-block-type="page"]');
  const out = {};
  const capture = () => {
    document.querySelectorAll('[data-record-id]').forEach((el) => {
      try {
        if (pageEl && !pageEl.contains(el)) return;
        if (inTable(el)) return;
        const o = blockToObj(el);
        if (!o.id) return;
        if (TEXTY[o.kind] && !(o.html && o.html.trim())) return;
        if (o.kind === 'code' && !(o.code && o.code.trim())) return;
        const prev = out[o.id];
        const len = (o.html || o.code || o.src || '').length;
        const prevLen = prev ? (prev.html || prev.code || prev.src || '').length : -1;
        if (!prev || len > prevLen) out[o.id] = o;
        else prev.y = o.y;
      } catch (e) { /* skip a bad block */ }
    });
  };

  capture();
  const step = Math.max(120, Math.round(c.clientHeight * __STEPFRAC__));
  for (let i = 0; i < __SUBSTEPS__; i++) {
    c.scrollTop += step;
    await sleep(__WAIT__);
    capture();
  }
  const atBottom = (c.scrollTop + c.clientHeight) >= (c.scrollHeight - 4);
  let docTitle = (document.title || '').replace(ZW, '').replace(/\s+-\s+(Feishu|Lark)\s+Docs?$/i, '').trim();
  if (!docTitle) {
    const pg = document.querySelector('[data-block-type="page"] .ace-line');
    if (pg) docTitle = (pg.textContent || '').replace(ZW, '').trim();
  }
  return {
    blocks: Object.values(out),
    scrollTop: c.scrollTop,
    scrollHeight: c.scrollHeight,
    clientHeight: c.clientHeight,
    atBottom,
    href: location.href,
    title: docTitle,
  };
})()
"""

READY_JS = (
    "(() => { const ZW=/[\\u200b-\\u200f\\u202a-\\u202e\\u2060-\\u2064\\u2066-\\u2069\\ufeff]/g; "
    "return { ready: !!document.querySelector('.bear-web-x-container'), "
    "n: document.querySelectorAll('[data-record-id]').length, "
    "href: location.href, "
    "title: (document.title||'').replace(ZW,'').replace(/\\s+-\\s+(Feishu|Lark)\\s+Docs?$/i,'').trim() }; })()"
)

# Re-locates an image block by its stable record id, scrolls it into the
# viewport so its (possibly virtualized / blob-backed) <img> is live, then
# fetches the bytes inside the logged-in page and returns a data URI. This
# handles both blob: object URLs and auth-gated CDN URLs that would 403 if
# downloaded from outside the browser session.
IMAGE_FETCH_JS_TEMPLATE = r"""
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const c = document.querySelector('.bear-web-x-container');
  if (c) { c.scrollTop = Math.max(0, __Y__ - 200); await sleep(280); }
  let el = document.querySelector('[data-record-id="__ID__"]');
  if (!el) return { ok: false, err: 'not_found' };
  try { el.scrollIntoView({ block: 'center' }); } catch (e) {}
  await sleep(220);
  el = document.querySelector('[data-record-id="__ID__"]') || el;
  const img = el.querySelector('img');
  if (!img) return { ok: false, err: 'no_img' };
  const src = img.currentSrc || img.src || img.getAttribute('data-src') || '';
  if (!src) return { ok: false, err: 'no_src' };
  try {
    const resp = await fetch(src);
    const blob = await resp.blob();
    if (blob.size > __MAXBYTES__) return { ok: false, err: 'too_large', size: blob.size };
    const dataurl = await new Promise((res, rej) => {
      const fr = new FileReader();
      fr.onload = () => res(fr.result);
      fr.onerror = () => rej(new Error('read_failed'));
      fr.readAsDataURL(blob);
    });
    return { ok: true, dataurl, mime: blob.type, size: blob.size };
  } catch (e) { return { ok: false, err: String(e) }; }
})()
"""


# ---------------------------------------------------------------------------
# Pure assembly (browser-free, unit tested)
# ---------------------------------------------------------------------------

def _esc(text: str) -> str:
    return _html.escape(text or "", quote=True)


def _render_list_run(items: list[dict]) -> str:
    """Render a run of consecutive list items into nested <ul>/<ol> HTML."""
    out: list[str] = []
    stack: list[tuple[str, int]] = []  # (tag, depth)
    for it in items:
        tag = "ol" if it.get("kind") == "ordered" else "ul"
        depth = int(it.get("depth", 0) or 0)
        # Close lists that are deeper than this item, or same depth but a
        # different marker type.
        while stack and (stack[-1][1] > depth or (stack[-1][1] == depth and stack[-1][0] != tag)):
            out.append(f"</{stack.pop()[0]}>")
        if not stack or stack[-1][1] < depth:
            out.append(f"<{tag}>")
            stack.append((tag, depth))
        prefix = ""
        if it.get("kind") == "todo":
            prefix = "[x] " if it.get("checked") else "[ ] "
        out.append(f"<li>{prefix}{it.get('html', '')}</li>")
    while stack:
        out.append(f"</{stack.pop()[0]}>")
    return "".join(out)


def _render_block(block: dict) -> str:
    kind = block.get("kind")
    if kind == "heading":
        level = int(block.get("level") or 2)
        level = min(6, max(1, level))
        return f"<h{level}>{block.get('html', '')}</h{level}>"
    if kind == "code":
        lang = (block.get("lang") or "").strip()
        cls = f' class="language-{_esc(lang)}"' if lang else ""
        return f"<pre><code{cls}>{_esc(block.get('code', ''))}</code></pre>"
    if kind == "quote":
        return f"<blockquote>{block.get('html', '')}</blockquote>"
    if kind == "divider":
        return "<hr>"
    if kind == "image":
        src = block.get("src", "")
        alt = block.get("alt", "")
        # Only a base64 data URI is reusable: Feishu serves images as blob: URLs
        # (revoked on unmount) or auth-gated CDN URLs that 403 outside the
        # session. With --download-images we fetch them in-page into data URIs;
        # otherwise we leave an honest placeholder rather than a broken link.
        if src.startswith("data:"):
            return f'<p><img src="{_esc(src)}" alt="{_esc(alt)}"></p>'
        label = f"[图片: {alt}]" if alt else "[图片]"
        return f"<p><em>{_esc(label)}</em></p>"
    if kind == "table":
        return block.get("html", "")
    # text and unknown fall back to a paragraph
    html = block.get("html", "")
    return f"<p>{html}</p>" if html.strip() else ""


def build_document_html(blocks: list[dict], title: str = "") -> str:
    """Assemble captured blocks into a clean semantic HTML document.

    Blocks are ordered by their absolute vertical position, the title block is
    dropped in favour of an explicit ``<h1>`` derived from the page title, and
    consecutive list items are grouped into (possibly nested) lists.
    """
    usable = [b for b in blocks if b.get("kind") not in (None, "title")]
    usable.sort(key=lambda b: (int(b.get("y", 0) or 0), str(b.get("id", ""))))

    parts: list[str] = []
    if title:
        parts.append(f"<h1>{_esc(title)}</h1>")

    run: list[dict] = []
    for block in usable:
        if block.get("kind") in ("bullet", "ordered", "todo"):
            run.append(block)
            continue
        if run:
            parts.append(_render_list_run(run))
            run = []
        rendered = _render_block(block)
        if rendered:
            parts.append(rendered)
    if run:
        parts.append(_render_list_run(run))

    return "<html><body>\n" + "\n".join(parts) + "\n</body></html>"


# ---------------------------------------------------------------------------
# Browser-driving fetcher
# ---------------------------------------------------------------------------

class FeishuError(RuntimeError):
    pass


class FeishuFetcher:
    """Capture a Feishu/Lark document into clean HTML via the web-cli daemon."""

    def __init__(self, options: FetchOptions | None = None, download_images: bool = False, image_max_mb: int = 10):
        self.options = options or FetchOptions()
        self.download_images = download_images
        self.image_max_bytes = max(1, int(image_max_mb)) * 1024 * 1024
        self.web_cli = os.environ.get("WEB2MD_WEBCLI_BIN", "web-cli")
        self.substeps = int(os.environ.get("WEB2MD_FEISHU_SUBSTEPS", "2"))
        self.wait_ms = int(os.environ.get("WEB2MD_FEISHU_WAIT_MS", "320"))
        self.step_frac = float(os.environ.get("WEB2MD_FEISHU_STEP_FRAC", "0.8"))
        self.max_calls = int(os.environ.get("WEB2MD_FEISHU_MAX_CALLS", "300"))
        self.ready_timeout = float(os.environ.get("WEB2MD_FEISHU_READY_TIMEOUT", "30"))
        self.cmd_timeout = float(os.environ.get("WEB2MD_FEISHU_CMD_TIMEOUT", "20"))

    # -- subprocess helpers -------------------------------------------------

    def _run(self, args: list[str]) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                [self.web_cli, *args],
                capture_output=True,
                text=True,
                timeout=self.cmd_timeout,
            )
        except FileNotFoundError as exc:
            raise FeishuError(
                f"`{self.web_cli}` not found. Install/configure the web-cli skill "
                "(shared/web-cli) and pair the Chrome extension before capturing Feishu docs."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise FeishuError(f"web-cli {args[0]} timed out") from exc

    def _eval(self, script: str, tab_id: int, retries: int = 1) -> dict:
        last_err = ""
        for _ in range(retries + 1):
            proc = self._run(["eval", script, "-t", str(tab_id)])
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    return json.loads(proc.stdout)
                except json.JSONDecodeError:
                    last_err = f"non-JSON eval output: {proc.stdout[:200]}"
            else:
                last_err = (proc.stderr or proc.stdout or "eval failed").strip()
            time.sleep(0.4)
        raise FeishuError(f"web-cli eval failed: {last_err}")

    def _ensure_ready(self) -> None:
        proc = self._run(["status"])
        if proc.returncode != 0:
            raise FeishuError(f"web-cli daemon not reachable: {(proc.stderr or proc.stdout).strip()}")
        try:
            status = json.loads(proc.stdout)
        except json.JSONDecodeError:
            raise FeishuError("could not parse `web-cli status` output")
        if not status.get("running"):
            raise FeishuError("web-cli daemon is not running (try: web-cli daemon --background)")
        if not status.get("extensionConnected"):
            raise FeishuError(
                "web-cli Chrome extension is not connected. Open Chrome (logged into Feishu) "
                "and pair the extension: web-cli extension pair"
            )

    def _list_tabs(self) -> list[tuple[int, str]]:
        """Parse `web-cli tabs` text output into (tab_id, url) pairs."""
        proc = self._run(["tabs"])
        if proc.returncode != 0:
            return []
        pairs: list[tuple[int, str]] = []
        pending_id: int | None = None
        for line in (proc.stdout or "").splitlines():
            m = re.match(r"\s*\*?\s*\[(\d+)\]", line)
            if m:
                pending_id = int(m.group(1))
                continue
            stripped = line.strip()
            if pending_id is not None and stripped.startswith(("http://", "https://")):
                pairs.append((pending_id, stripped))
                pending_id = None
        return pairs

    def _open(self, url: str) -> int:
        """Reuse a tab already on this exact URL, otherwise open a new one.

        Returns the Chrome tab id, used to target every subsequent command so
        that multiple open Feishu tabs never cause ambiguity. The tab is
        activated before returning: Chrome discards/throttles background tabs,
        and `eval` against a discarded tab hangs because it has no live JS
        context, so the target must be in the foreground.
        """
        tab_id: int | None = None
        for existing_id, tab_url in self._list_tabs():
            if tab_url == url or tab_url.split("?")[0] == url.split("?")[0]:
                tab_id = existing_id
                break
        if tab_id is None:
            proc = self._run(["newtab", url])
            if proc.returncode != 0:
                raise FeishuError(f"web-cli newtab failed: {(proc.stderr or proc.stdout).strip()}")
            try:
                tab_id = int(json.loads(proc.stdout)["id"])
            except (json.JSONDecodeError, KeyError, TypeError) as exc:
                raise FeishuError(f"could not parse newtab tab id: {proc.stdout[:200]}") from exc
        self._run(["activateTab", "-t", str(tab_id)])
        return tab_id

    def _wait_doc(self, tab_id: int) -> dict:
        deadline = time.time() + self.ready_timeout
        last: dict = {}
        while time.time() < deadline:
            try:
                last = self._eval(READY_JS, tab_id, retries=0)
            except FeishuError:
                last = {}
            if last.get("ready") and int(last.get("n", 0) or 0) > 0:
                time.sleep(0.6)  # let the first screen settle
                return last
            time.sleep(0.7)
        raise FeishuError(
            "Feishu document did not render in time. It may require login, or the "
            "link may be inaccessible to the current account."
        )

    # -- public API ---------------------------------------------------------

    def _capture_script(self, reset: bool) -> str:
        return (
            CAPTURE_JS_TEMPLATE
            .replace("__RESET__", "true" if reset else "false")
            .replace("__SUBSTEPS__", str(self.substeps))
            .replace("__WAIT__", str(self.wait_ms))
            .replace("__STEPFRAC__", str(self.step_frac))
        )

    def fetch(self, url: str) -> FetchResult:
        if not (urlparse(url).netloc or "").strip():
            raise FeishuError(f"invalid Feishu URL: {url}")

        self._ensure_ready()
        tab_id = self._open(url)
        ready = self._wait_doc(tab_id)

        title = ready.get("title") or ""
        final_url = ready.get("href") or url
        blocks: dict[str, dict] = {}
        reset = True
        stable = 0
        last_height = -1

        for _ in range(self.max_calls):
            res = self._eval(self._capture_script(reset), tab_id)
            reset = False
            if res.get("err"):
                raise FeishuError(f"capture failed: {res['err']}")
            title = res.get("title") or title
            final_url = res.get("href") or final_url
            for block in res.get("blocks", []):
                bid = block.get("id")
                if not bid:
                    continue
                prev = blocks.get(bid)
                cur_len = len(block.get("html") or block.get("code") or block.get("src") or "")
                prev_len = len(prev.get("html") or prev.get("code") or prev.get("src") or "") if prev else -1
                if prev is None or cur_len > prev_len:
                    blocks[bid] = block
                elif prev is not None:
                    prev["y"] = block.get("y", prev.get("y"))

            height = res.get("scrollHeight")
            if res.get("atBottom") and height == last_height:
                stable += 1
                if stable >= 2:
                    break
            else:
                stable = 0
            last_height = height

        images_ok = 0
        if self.download_images:
            images_ok = self._download_images(tab_id, blocks)

        html = build_document_html(list(blocks.values()), title)
        return FetchResult(
            url=url,
            final_url=final_url,
            status_code=200,
            headers={
                "content-type": "text/html; charset=utf-8",
                "x-source": "feishu/web-cli",
                "x-feishu-title": title,
                "x-feishu-blocks": str(len(blocks)),
                "x-feishu-images": str(images_ok),
            },
            text=html,
        )

    def _download_images(self, tab_id: int, blocks: dict[str, dict]) -> int:
        """Fill image blocks with base64 data URIs fetched inside the page.

        Returns the number of images successfully embedded. Failures are left as
        placeholders by the renderer and never abort the capture.
        """
        ok = 0
        image_blocks = [b for b in blocks.values() if b.get("kind") == "image"]
        for block in image_blocks:
            script = (
                IMAGE_FETCH_JS_TEMPLATE
                .replace("__ID__", str(block.get("id", "")))
                .replace("__Y__", str(int(block.get("y", 0) or 0)))
                .replace("__MAXBYTES__", str(self.image_max_bytes))
            )
            try:
                res = self._eval(script, tab_id, retries=1)
            except FeishuError:
                continue
            if res.get("ok") and isinstance(res.get("dataurl"), str) and res["dataurl"].startswith("data:"):
                block["src"] = res["dataurl"]
                ok += 1
        return ok
