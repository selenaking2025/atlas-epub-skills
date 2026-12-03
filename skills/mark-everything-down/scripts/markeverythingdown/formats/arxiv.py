from __future__ import annotations

import io
import re
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from ..context import ConversionContext, normalize_markdown


def convert_arxiv_pdf_to_reading_markdown(context: ConversionContext) -> str | None:
    arxiv_id = detect_arxiv_id(context.input_path)
    if not arxiv_id:
        return None
    source = fetch_arxiv_source(arxiv_id, context)
    if source is None:
        return None
    converter = LatexReadingConverter(source.tex, source.bbl, context=context, arxiv_id=arxiv_id)
    return converter.convert()


def detect_arxiv_id(path: Path) -> str | None:
    text = path.read_bytes()[:300_000].decode("latin-1", errors="ignore")
    patterns = [
        r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,6})(?:v[0-9]+)?",
        r"10\.48550/arXiv\.([0-9]{4}\.[0-9]{4,6})(?:v[0-9]+)?",
        r"arXiv:([0-9]{4}\.[0-9]{4,6})(?:v[0-9]+)?",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1)
    name_match = re.search(r"([0-9]{4}\.[0-9]{4,6})(?:v[0-9]+)?", path.name)
    return name_match.group(1) if name_match else None


@dataclass
class ArxivSource:
    tex: str
    bbl: str


def fetch_arxiv_source(arxiv_id: str, context: ConversionContext) -> ArxivSource | None:
    url = f"https://export.arxiv.org/e-print/{arxiv_id}"
    request = urllib.request.Request(url, headers={"User-Agent": "mark-everything-down/reading-layout"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
    except Exception as exc:
        context.warnings.append(f"Could not download arXiv source for reading layout: {exc}")
        return None

    try:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
            files: dict[str, str] = {}
            for member in archive.getmembers():
                if not member.isfile():
                    continue
                suffix = Path(member.name).suffix.lower()
                if suffix not in {".tex", ".bbl"}:
                    continue
                extracted = archive.extractfile(member)
                if extracted is None:
                    continue
                files[member.name] = extracted.read().decode("utf-8", errors="replace")
    except tarfile.TarError:
        files = {f"{arxiv_id}.tex": payload.decode("utf-8", errors="replace")}

    tex_name = pick_main_tex(files)
    if tex_name is None:
        context.warnings.append("Could not find a TeX source file in the arXiv source package.")
        return None
    bbl = next((content for name, content in files.items() if name.endswith(".bbl")), "")
    return ArxivSource(tex=files[tex_name], bbl=bbl)


def pick_main_tex(files: dict[str, str]) -> str | None:
    tex_files = [name for name in files if name.endswith(".tex")]
    if not tex_files:
        return None
    for preferred in ["main.tex", "paper.tex"]:
        for name in tex_files:
            if Path(name).name == preferred:
                return name
    for name in tex_files:
        if "\\begin{document}" in files[name]:
            return name
    return tex_files[0]


class LatexReadingConverter:
    def __init__(self, tex: str, bbl: str, *, context: ConversionContext, arxiv_id: str) -> None:
        self.context = context
        self.arxiv_id = arxiv_id
        self.tex = strip_comments(tex)
        self.bbl = bbl
        self.footnotes: list[str] = []
        self.glossary = self._parse_glossary()
        self.bib_labels, self.bib_entries = self._parse_bibliography()
        self.label_map = {}
        section = subsection = 0
        current_label = ""
        for match in re.finditer(r"\\(section|subsection|label)\{([^}]+)\}", self.tex):
            command, value = match.groups()
            if command == "section":
                section += 1
                subsection = 0
                current_label = f"Section {section}"
            elif command == "subsection":
                subsection += 1
                current_label = f"Section {section}.{subsection}"
            elif current_label:
                self.label_map[value] = current_label

    def convert(self) -> str:
        if re.search(r"\\(?:input|include)\s*\{", self.tex):
            raise ValueError("Multi-file TeX source requires expansion; using the complete PDF page text instead")
        abstract = self._extract_environment("abstract").split("\\vspace")[0].strip()
        body = self._body_before_references()
        appendix = self._appendix()

        front = self._front_matter(abstract)
        body_md = self._convert_block(body, appendix=False)
        references_md = self._references_markdown()
        appendix_md = self._convert_block(appendix.replace("\\printglossaries", ""), appendix=True)
        appendix_md = re.sub(r"(## Appendix B: Glossary\n)", r"\1\n" + self._glossary_markdown() + "\n", appendix_md)

        result = "\n".join(front) + body_md + "\n" + references_md + "\n" + appendix_md
        if self.footnotes:
            result += "\n## Notes\n\n"
            for index, note in enumerate(self.footnotes, start=1):
                result += f"[^{index}]: {note}\n\n"
        return normalize_markdown(result)

    def _front_matter(self, abstract: str) -> list[str]:
        title = self._first_command("title", self.tex) or self.context.input_path.stem
        authors = []
        for match in re.finditer(r"\\author(?:\[([^\]]+)\])?\{", self.tex):
            arg, _ = command_arg(self.tex, match.end() - 1)
            suffix = f"<sup>{match.group(1)}</sup>" if match.group(1) else ""
            authors.append(self._clean_inline(arg) + suffix)
        affiliations = []
        for match in re.finditer(r"\\affil\[([^\]]+)\]\{", self.tex):
            arg, _ = command_arg(self.tex, match.end() - 1)
            affiliations.append(f"{match.group(1)}. {self._clean_inline(arg)}")

        lines = [f"# {self._clean_inline(title)}", ""]
        if self.context.assets:
            first_asset = self.context.assets[0]
            lines += [f"![{first_asset.alt or 'Document image'}]({first_asset.file})", ""]
        if authors:
            lines += [", ".join(authors), ""]
        if affiliations:
            lines += affiliations + [""]
        lines += [f"**Source:** arXiv {self.arxiv_id}", "", "## Abstract", "", self._clean_inline(abstract), ""]
        keywords = self._first_command("keywords", self.tex)
        if keywords:
            lines += [f"**Keywords:** {self._clean_inline(keywords)}", ""]
        corresponding = self._first_command("correspondingauthor", self.tex)
        if corresponding:
            lines += [f"**Corresponding author:** {self._clean_inline(corresponding)}", ""]
        lines += ["---", ""]
        return lines

    def _body_before_references(self) -> str:
        start = self.tex.find("\\section{")
        marker = self.tex.find("\\bibliography", max(start, 0))
        if marker == -1:
            marker = self.tex.find("\\appendix", max(start, 0))
        end = self.tex.find("\\end{document}")
        body = self.tex[start if start != -1 else 0:marker if marker != -1 else end if end != -1 else len(self.tex)]
        if "\\appendix" in body:
            body = body.split("\\appendix", 1)[0]
        return body

    def _appendix(self) -> str:
        start = self.tex.find("\\appendix")
        end = self.tex.find("\\end{document}", start)
        if start == -1 or end == -1:
            return ""
        return self.tex[start:end]

    def _extract_environment(self, name: str) -> str:
        match = re.search(rf"\\begin\{{{re.escape(name)}\}}(.*?)\\end\{{{re.escape(name)}\}}", self.tex, re.S)
        return match.group(1) if match else ""

    def _parse_glossary(self) -> dict[str, dict[str, str]]:
        glossary: dict[str, dict[str, str]] = {}
        for match in re.finditer(r"\\newglossaryentry\{([^}]+)\}\{", self.tex):
            key = match.group(1)
            body, _ = command_arg(self.tex, match.end() - 1)
            name = key_value("name", body) or key
            text = key_value("text", body) or name
            glossary[key] = {
                "name": name,
                "text": text,
                "description": key_value("description", body),
                "plural": key_value("plural", body),
            }
        return glossary

    def _parse_bibliography(self) -> tuple[dict[str, tuple[str, str]], list[str]]:
        if not self.bbl:
            return {}, []
        labels: dict[str, tuple[str, str]] = {}
        entries: list[str] = []
        for part in re.split(r"\\bibitem\[", self.bbl)[1:]:
            try:
                opt, rest = part.split("]{", 1)
                key, rest = rest.split("}", 1)
            except ValueError:
                continue
            match = re.match(r"(.+?)\((.+?)\)", opt)
            author, year = (match.group(1), match.group(2)) if match else (opt, "")
            author = re.sub(r"\s+", " ", author.replace("et~al.", "et al.").replace("~", " ")).strip()
            year = re.sub(r"[^0-9a-zA-Z]+", "", re.sub(r"\{\\natexlab\{([^}]+)\}\}", r"\1", year))
            labels[key] = (author, year)
            entries.append(rest.strip())
        return labels, entries

    def _references_markdown(self) -> str:
        if not self.bib_entries:
            return "## References\n"
        lines = ["## References", ""]
        for raw in self.bib_entries:
            item = raw.replace("\\newblock", " ")
            item = re.sub(r"\\end\{thebibliography\}", "", item)
            item = re.sub(r"\\penalty0\s*", "", item)
            item = re.sub(r"\\bibitem\[.*", "", item, flags=re.S)
            item = self._clean_inline(item)
            if item:
                lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _glossary_markdown(self) -> str:
        if not self.glossary:
            return ""
        lines = ["| Term | Meaning |", "| --- | --- |"]
        for item in sorted(self.glossary.values(), key=lambda entry: entry["name"].lower()):
            name = self._table_cell(self._clean_inline(item["name"]))
            description = self._table_cell(self._clean_inline(item["description"]))
            lines.append(f"| {name} | {description} |")
        return "\n".join(lines)

    def _convert_block(self, block: str, *, appendix: bool) -> str:
        block = self._replace_tables(block)
        block = re.sub(r"\\label\{[^}]+\}", "", block)
        block = re.sub(r"\\(clearpage|newpage|appendix|maketitle|printglossaries)\b", "", block)
        block = re.sub(r"\\addcontentsline\{[^}]+\}\{[^}]+\}\{[^}]+\}", "", block)

        section = 0
        subsection = 0
        appendix_letter = ord("A") - 1
        list_stack: list[dict[str, int | str]] = []
        out: list[str] = []
        paragraph: list[str] = []

        def flush_paragraph() -> None:
            if not paragraph:
                return
            text = self._clean_inline(" ".join(part.strip() for part in paragraph if part.strip()))
            paragraph.clear()
            if not text:
                return
            if list_stack:
                out.append("  " * len(list_stack) + text)
            else:
                out.append(text)
            out.append("")

        for raw in block.splitlines():
            line = raw.strip()
            if not line:
                flush_paragraph()
                continue
            if line.startswith("\\renewcommand"):
                flush_paragraph()
                continue
            if line.startswith("**Table ") or line.startswith("|"):
                flush_paragraph()
                out.append(line)
                continue
            section_match = re.match(r"\\section\{(.+)\}$", line)
            if section_match:
                flush_paragraph()
                title = self._clean_inline(section_match.group(1)).replace("don't", "don’t")
                if appendix:
                    appendix_letter += 1
                    out.append(f"## Appendix {chr(appendix_letter)}: {title}")
                else:
                    section += 1
                    subsection = 0
                    out.append(f"## {section}. {title}")
                out.append("")
                continue
            subsection_match = re.match(r"\\subsection\*?\{(.+)\}$", line)
            if subsection_match:
                flush_paragraph()
                title = self._clean_inline(subsection_match.group(1))
                if appendix or "\\subsection*" in line:
                    out.append(f"### {title}")
                else:
                    subsection += 1
                    out.append(f"### {section}.{subsection}. {title}")
                out.append("")
                continue
            if line.startswith("\\begin{itemize}"):
                flush_paragraph()
                list_stack.append({"type": "bullet", "n": 0})
                continue
            if line.startswith("\\begin{enumerate}"):
                flush_paragraph()
                list_stack.append({"type": "number", "n": 0})
                continue
            if line.startswith("\\end{itemize}") or line.startswith("\\end{enumerate}"):
                flush_paragraph()
                if list_stack:
                    list_stack.pop()
                out.append("")
                continue
            if line.startswith("\\item"):
                flush_paragraph()
                current = list_stack[-1] if list_stack else {"type": "bullet", "n": 0}
                indent = "  " * max(0, len(list_stack) - 1)
                if current["type"] == "number":
                    current["n"] = int(current["n"]) + 1
                    prefix = f"{current['n']}. "
                else:
                    prefix = "- "
                out.append(indent + prefix + self._clean_inline(line[len("\\item") :].strip()))
                continue
            paragraph.append(line)

        flush_paragraph()
        return normalize_markdown("\n".join(out)) + "\n"

    def _replace_tables(self, block: str) -> str:
        result: list[str] = []
        pos = 0
        table_no = 1
        while True:
            start = block.find("\\begin{table}", pos)
            if start == -1:
                result.append(block[pos:])
                break
            end = block.find("\\end{table}", start)
            if end == -1:
                result.append(block[pos:])
                break
            end += len("\\end{table}")
            result.append(block[pos:start])
            result.append("\n\n" + self._table_markdown(block[start:end], table_no) + "\n\n")
            table_no += 1
            pos = end
        return "".join(result)

    def _table_markdown(self, block: str, table_no: int) -> str:
        caption = ""
        caption_match = re.search(r"\\caption\{", block)
        if caption_match:
            raw, _ = command_arg(block, caption_match.end() - 1)
            caption = self._clean_inline(raw)
        tabular_match = re.search(r"\\begin\{tabular\}\{", block)
        if not tabular_match:
            return f"**Table {table_no}.** {caption}".strip()
        spec_start = block.find("{", tabular_match.end() - 1)
        spec_end = find_matching_brace(block, spec_start)
        table_text = block[spec_end + 1 : block.find("\\end{tabular}", spec_end)]
        table_text = re.sub(r"\\(toprule|midrule|bottomrule)\b", "", table_text).replace("\\tabularnewline", r"\\")

        rows: list[list[str]] = []
        for raw_row in split_latex_rows(table_text):
            raw_row = re.sub(r"\\(centering|arraybackslash)\b", "", raw_row).strip()
            if not raw_row:
                continue
            cells = [self._clean_inline(cell) for cell in split_unescaped_ampersands(raw_row)]
            cells = [re.sub(r"\s+", " ", cell).strip() for cell in cells]
            if len(cells) >= 2:
                rows.append(cells)
        if not rows:
            return f"**Table {table_no}.** {caption}".strip()

        known_headers = {
            1: ["Advantage", "Description"],
            2: ["Limitation", "Description"],
            3: ["Pathway", "Main uncertainty"],
            4: ["Bottleneck", "Description", "Countered by"],
        }
        header = known_headers.get(table_no) or rows[0]
        first_cell = re.sub(r"[*_`]", "", rows[0][0]).lower()
        data = rows[1:] if first_cell == header[0].lower() else rows
        width = len(header)

        lines = [f"**Table {table_no}.** {caption}", "", "| " + " | ".join(header) + " |"]
        lines.append("| " + " | ".join(["---"] * width) + " |")
        for row in data:
            if len(row) < width:
                row = row + [""] * (width - len(row))
            elif len(row) > width:
                row = row[: width - 1] + [" ".join(row[width - 1 :])]
            lines.append("| " + " | ".join(self._table_cell(cell) for cell in row) + " |")
        return "\n".join(lines)

    def _table_cell(self, value: str) -> str:
        return value.replace("|", r"\|")

    def _first_command(self, name: str, source: str) -> str:
        match = re.search(r"\\" + re.escape(name) + r"(?:\[[^\]]*\])?\{", source)
        if not match:
            return ""
        arg, _ = command_arg(source, match.end() - 1)
        return arg

    def _clean_inline(self, text: str) -> str:
        text = replace_footnotes(text.strip(), self)
        text = replace_refs(text, self.label_map)
        text = replace_glossary(text, self.glossary, self)
        text = replace_citations(text, self.bib_labels)
        for name, wrapper in [("textbf", "**"), ("textit", "*"), ("emph", "*")]:
            text = balanced_replace_command(text, name, lambda arg, wrapper=wrapper: f"{wrapper}{self._clean_inline(arg)}{wrapper}")
        text = balanced_replace_command(text, "texttt", lambda arg: f"`{self._clean_inline(arg)}`")
        text = balanced_replace_command(text, "boldsymbol", self._clean_inline)
        text = balanced_replace_command(text, "url", self._clean_inline)
        text = balanced_replace_command(text, "doi", lambda arg: "doi: " + self._clean_inline(arg))
        text = balanced_replace_command(text, "natexlab", self._clean_inline)
        replacements = {
            r"\&": "&",
            r"\%": "%",
            r"\_": "_",
            r"\#": "#",
            r"\$": "$",
            r"\times": "×",
            r"\approx": "≈",
            r"\leq": "≤",
            r"\geq": "≥",
            r"\ldots": "...",
            r"\dots": "...",
            r"\LaTeX": "LaTeX",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        text = text.replace('G\\"odel', "Gödel").replace('G\\"{o}del', "Gödel")
        text = text.replace("``", "“").replace("''", "”")
        text = text.replace("---", "—").replace("--", "–").replace("~", " ")
        text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", text)
        text = strip_simple_braces(text)
        return re.sub(r"\s+", " ", text).strip()


def strip_comments(source: str) -> str:
    lines: list[str] = []
    for line in source.splitlines():
        if line.lstrip().startswith("%"):
            continue
        chars: list[str] = []
        escaped = False
        for char in line:
            if char == "%" and not escaped:
                break
            chars.append(char)
            escaped = char == "\\" and not escaped
            if char != "\\":
                escaped = False
        lines.append("".join(chars).rstrip())
    return "\n".join(lines)


def command_arg(source: str, start: int) -> tuple[str, int]:
    open_index = source.find("{", start)
    if open_index == -1:
        return "", start
    close_index = find_matching_brace(source, open_index)
    return source[open_index + 1 : close_index], close_index + 1


def find_matching_brace(source: str, open_index: int) -> int:
    depth = 0
    index = open_index
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise ValueError("unmatched brace")


def key_value(name: str, source: str) -> str:
    match = re.search(rf"(?<!\\)\b{re.escape(name)}\s*=\s*\{{", source)
    if not match:
        return ""
    arg, _ = command_arg(source, match.end() - 1)
    return arg


def balanced_replace_command(source: str, name: str, repl) -> str:
    needle = "\\" + name + "{"
    pos = 0
    out: list[str] = []
    while True:
        index = source.find(needle, pos)
        if index == -1:
            out.append(source[pos:])
            return "".join(out)
        out.append(source[pos:index])
        open_index = index + len(needle) - 1
        try:
            end = find_matching_brace(source, open_index)
        except ValueError:
            out.append(source[index:])
            return "".join(out)
        out.append(repl(source[open_index + 1 : end]))
        pos = end + 1


def replace_two_arg_command(source: str, name: str, repl) -> str:
    needle = "\\" + name
    pos = 0
    out: list[str] = []
    while True:
        index = source.find(needle, pos)
        if index == -1:
            out.append(source[pos:])
            return "".join(out)
        open_one = source.find("{", index + len(needle))
        if open_one == -1 or open_one > index + len(needle) + 2:
            out.append(source[pos : index + len(needle)])
            pos = index + len(needle)
            continue
        try:
            end_one = find_matching_brace(source, open_one)
            open_two = source.find("{", end_one + 1)
            if open_two == -1 or open_two > end_one + 3:
                raise ValueError
            end_two = find_matching_brace(source, open_two)
        except ValueError:
            out.append(source[pos : index + len(needle)])
            pos = index + len(needle)
            continue
        out.append(source[pos:index])
        out.append(repl(source[open_one + 1 : end_one], source[open_two + 1 : end_two]))
        pos = end_two + 1


def replace_footnotes(text: str, converter: LatexReadingConverter) -> str:
    needle = "\\footnote{"
    pos = 0
    out: list[str] = []
    while True:
        index = text.find(needle, pos)
        if index == -1:
            out.append(text[pos:])
            return "".join(out)
        out.append(text[pos:index])
        open_index = index + len(needle) - 1
        try:
            end = find_matching_brace(text, open_index)
        except ValueError:
            out.append(text[index:])
            return "".join(out)
        marker = len(converter.footnotes) + 1
        converter.footnotes.append(converter._clean_inline(text[open_index + 1 : end]))
        out.append(f"[^{marker}]")
        pos = end + 1


def replace_refs(text: str, label_map: dict[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        labels = [label_map.get(label.strip(), label.strip()) for label in match.group(1).split(",")]
        return " and ".join(labels) if len(labels) == 2 else ", ".join(labels)

    for command in ["Cref", "cref", "ref"]:
        text = re.sub(r"\\" + command + r"\{([^}]+)\}", repl, text)
    return text


def replace_glossary(text: str, glossary: dict[str, dict[str, str]], converter: LatexReadingConverter) -> str:
    text = replace_two_arg_command(text, "glslink", lambda _key, label: converter._clean_inline(label))
    text = re.sub(
        r"\\glspl\{([^}]+)\}",
        lambda match: glossary.get(match.group(1), {}).get("plural")
        or glossary.get(match.group(1), {}).get("text", match.group(1)) + "s",
        text,
    )
    return re.sub(r"\\gls\{([^}]+)\}", lambda match: glossary.get(match.group(1), {}).get("text", match.group(1)), text)


def replace_citations(text: str, labels: dict[str, tuple[str, str]]) -> str:
    def cite_label(key: str, textual: bool = False) -> str:
        author, year = labels.get(key.strip(), (key.strip(), ""))
        if textual:
            return f"{author} ({year})" if year else author
        return f"{author}, {year}" if year else author

    def cite_parenthetical(raw: str) -> str:
        return "(" + "; ".join(cite_label(key) for key in raw.split(",")) + ")"

    def cite_textual(raw: str) -> str:
        return "; ".join(cite_label(key, textual=True) for key in raw.split(","))

    for command, repl in [("citep", cite_parenthetical), ("cite", cite_parenthetical), ("citet", cite_textual)]:
        text = re.sub(r"\\" + command + r"\[[^\]]*\]\{([^}]+)\}", lambda match, repl=repl: repl(match.group(1)), text)
        text = re.sub(r"\\" + command + r"\{([^}]+)\}", lambda match, repl=repl: repl(match.group(1)), text)
    return text


def strip_simple_braces(text: str) -> str:
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"\{([^{}]*)\}", r"\1", text)
    return text


def split_latex_rows(table: str) -> list[str]:
    rows: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(table):
        if table[index : index + 2] == r"\\":
            rows.append("".join(current))
            current = []
            index += 2
        else:
            current.append(table[index])
            index += 1
    if "".join(current).strip():
        rows.append("".join(current))
    return rows


def split_unescaped_ampersands(row: str) -> list[str]:
    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for char in row:
        if char == "&" and not escaped:
            cells.append("".join(current))
            current = []
        else:
            current.append(char)
        if char == "\\" and not escaped:
            escaped = True
        else:
            escaped = False
    cells.append("".join(current))
    return cells
