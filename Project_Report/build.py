"""Build Project_Report.pdf from the chapters in content/.

    python Project_Report/build.py

Every content/NN_*.md file becomes a chapter, in filename order (files starting
with "_" are skipped). See content/09_extending.md for the markup. Code references
are resolved against a pinned commit, and any that do not resolve fail the build.

Requires: reportlab, pyyaml.
"""
from __future__ import annotations

import argparse
import collections
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import yaml
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONTENT = HERE / "content"

MARGIN = 62
CONTENT_WIDTH = A4[0] - 2 * MARGIN
CODE_WRAP = 94

INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#5f6b7a")
ACCENT = colors.HexColor("#0b5394")
RULE = colors.HexColor("#d5d9df")
CODE_BG = colors.HexColor("#f4f5f7")
WARN = colors.HexColor("#b4530a")
WARN_BG = colors.HexColor("#fdf3e7")
NOTE_BG = colors.HexColor("#eaf1f8")
LINK = "#0b5394"

STYLES = {
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, spaceAfter=7),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=INK, spaceBefore=16, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=INK, spaceBefore=11, spaceAfter=5, keepWithNext=1),
    "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=INK, spaceBefore=7, spaceAfter=3, keepWithNext=1),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, leftIndent=15, bulletIndent=3, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.8, leading=11.8, textColor=INK),
    "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=8.8, leading=11.8, textColor=INK),
    "caption": ParagraphStyle("caption", fontName="Helvetica", fontSize=8.3, leading=11, textColor=MUTED, spaceBefore=4, spaceAfter=8, keepWithNext=1),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=10.2, textColor=INK, backColor=CODE_BG, borderPadding=(5, 5, 5, 5), leftIndent=6, rightIndent=6, spaceBefore=5, spaceAfter=12),
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=INK, spaceBefore=26, spaceAfter=8),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=12, leading=17, textColor=MUTED, spaceAfter=10),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9.5, leading=14, textColor=MUTED),
    "toc_head": ParagraphStyle("toc_head", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=INK, spaceBefore=20, spaceAfter=7),
    "toc0": ParagraphStyle("toc0", fontName="Helvetica-Bold", fontSize=9.5, leading=12.5, textColor=INK, spaceBefore=4),
    "toc1": ParagraphStyle("toc1", fontName="Helvetica", fontSize=9, leading=11.5, textColor=INK, leftIndent=14),
}

# The built-in PDF fonts cover cp1252 only. These are replaced silently; anything
# else outside cp1252 becomes "?" and is reported as a warning.
CHAR_MAP = {"→": "->", "←": "<-", "≥": ">=", "≤": "<=", "✓": "yes", "✗": "no", "≈": "~"}


class BuildErrors(Exception):
    pass


class Repo:
    """Read-only access to the repo at any commit, so refs always match their links."""

    def __init__(self, root: Path, base_url: str):
        self.root = root
        self.base_url = base_url.rstrip("/")
        self._files: dict[tuple[str, str], list[str] | None] = {}
        self._kinds: dict[tuple[str, str], str | None] = {}

    def _git(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(self.root), *args], input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace")

    def resolve(self, rev: str) -> str | None:
        r = self._git("rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
        return r.stdout.strip() if r.returncode == 0 else None

    def is_pushed(self, sha: str) -> bool:
        return bool(self._git("branch", "-r", "--contains", sha).stdout.strip())

    def kind(self, sha: str, path: str) -> str | None:
        key = (sha, path)
        if key not in self._kinds:
            r = self._git("cat-file", "-t", f"{sha}:{path}")
            self._kinds[key] = r.stdout.strip() if r.returncode == 0 else None
        return self._kinds[key]

    def lines(self, sha: str, path: str) -> list[str] | None:
        key = (sha, path)
        if key not in self._files:
            r = self._git("show", f"{sha}:{path}")
            self._files[key] = r.stdout.replace("\r\n", "\n").split("\n") if r.returncode == 0 else None
        return self._files[key]

    def ctf_metadata(self, sha: str) -> list[dict]:
        names = self._git("ls-tree", "--name-only", sha, "CTF_database/").stdout.split()
        out = []
        for name in names:
            lines = self.lines(sha, f"{name}/metadata.yml")
            if lines is not None:
                out.append(yaml.safe_load("\n".join(lines)))
        return out

    def url(self, sha: str, path: str, start: int | None = None, end: int | None = None) -> str:
        section = "tree" if self.kind(sha, path) == "tree" else "blob"
        url = f"{self.base_url}/{section}/{sha}/{path}"
        if start:
            url += f"#L{start}" + (f"-L{end}" if end and end != start else "")
        return url


class CodeBlock(Preformatted):
    """Preformatted ignores backColor, so paint the background here, including on split parts."""

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(CODE_BG)
        c.rect(0, -5, self.width, self.height + 10, stroke=0, fill=1)
        c.restoreState()
        super().draw()

    def split(self, avail_width, avail_height):
        parts = super().split(avail_width, avail_height)
        for part in parts:
            part.__class__ = CodeBlock
        return parts


class Flow(Flowable):
    """A left-to-right row of labelled boxes joined by arrows (@flow a | b | c)."""

    GAP = 15
    HEIGHT = 58

    def __init__(self, labels: list[str]):
        super().__init__()
        self.labels = labels

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        return avail_width, self.HEIGHT + 12

    def draw(self):
        c = self.canv
        n = len(self.labels)
        box = (self.width - self.GAP * (n - 1)) / n
        for i, label in enumerate(self.labels):
            x = i * (box + self.GAP)
            c.setStrokeColor(RULE)
            c.setFillColor(NOTE_BG)
            c.roundRect(x, 6, box, self.HEIGHT, 4, stroke=1, fill=1)
            lines = simpleSplit(label, "Helvetica", 8, box - 8)
            y = 6 + self.HEIGHT / 2 + (len(lines) - 1) * 5 - 3
            c.setFillColor(INK)
            c.setFont("Helvetica", 8)
            for line in lines:
                c.drawCentredString(x + box / 2, y, line)
                y -= 10
            if i < n - 1:
                ax = x + box + 2
                ay = 6 + self.HEIGHT / 2
                c.setStrokeColor(MUTED)
                c.line(ax, ay, ax + self.GAP - 5, ay)
                c.setFillColor(MUTED)
                p = c.beginPath()
                p.moveTo(ax + self.GAP - 4, ay)
                p.lineTo(ax + self.GAP - 8, ay + 2.5)
                p.lineTo(ax + self.GAP - 8, ay - 2.5)
                p.close()
                c.drawPath(p, stroke=0, fill=1)


class ReportDoc(BaseDocTemplate):
    def __init__(self, filename: str, footer: str, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=58, bottomMargin=58, **kw)
        self.footer = footer
        frame = Frame(MARGIN, 58, CONTENT_WIDTH, A4[1] - 116, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates(PageTemplate(id="page", frames=[frame], onPage=self._draw_footer))

    def _draw_footer(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 34, self.footer)
        canvas.drawRightString(A4[0] - MARGIN, 34, str(doc.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        key = getattr(flowable, "toc_key", None)
        if key is None:
            return
        level, text = flowable.toc_level, flowable.toc_text
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=False)
        self.notify("TOCEntry", (level, text, self.page, key))


class Builder:
    def __init__(self, meta: dict, repo: Repo):
        self.meta = meta
        self.repo = repo
        self.aliases: dict[str, str] = meta.get("aliases") or {}
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.chapter = 0
        self.section = 0
        self.keys = 0
        self.source = ""
        self.pin = ""

    # --- text helpers -----------------------------------------------------
    def clean(self, text: str) -> str:
        for k, v in CHAR_MAP.items():
            text = text.replace(k, v)
        out = []
        for ch in text:
            try:
                ch.encode("cp1252")
                out.append(ch)
            except UnicodeEncodeError:
                self.warnings.append(f"{self.source}: replaced unsupported character {ch!r}")
                out.append("?")
        return "".join(out)

    def error(self, message: str) -> None:
        self.errors.append(f"{self.source}: {message}")

    def expand(self, path: str) -> str:
        head, _, rest = path.partition("/")
        return f"{self.aliases[head]}/{rest}".rstrip("/") if head in self.aliases else path

    def parse_ref(self, ref: str) -> tuple[str, int | None, int | None] | None:
        """Validate "path", "path:12" or "path:12-30" against the chapter's pin."""
        m = re.fullmatch(r"(.+?)(?::(\d+)(?:-(\d+))?)?", ref.strip())
        path = self.expand(m.group(1))
        start = int(m.group(2)) if m.group(2) else None
        end = int(m.group(3)) if m.group(3) else start
        if self.repo.kind(self.pin, path) is None:
            self.error(f"reference '{ref}': {path} does not exist at {self.pin[:7]}")
            return None
        if start is not None:
            lines = self.repo.lines(self.pin, path) or []
            count = len(lines) - (1 if lines and lines[-1] == "" else 0)
            if not 1 <= start <= end <= count:
                self.error(f"reference '{ref}': lines out of range ({path} has {count} lines at {self.pin[:7]})")
                return None
        return path, start, end

    def inline(self, text: str) -> str:
        """Convert the inline markup in `text` to reportlab's paragraph XML."""
        tokens: list[str] = []

        def stash(xml: str) -> str:
            tokens.append(xml)
            return f"\x00{len(tokens) - 1}\x00"

        def code_span(m: re.Match) -> str:
            return stash(f'<font face="Courier" size="9">{escape(self.clean(m.group(1)))}</font>')

        def code_ref(m: re.Match) -> str:
            parsed = self.parse_ref(m.group(1))
            label = escape(self.clean(m.group(1).strip()))
            if parsed is None:
                return stash(label)
            url = escape(self.repo.url(self.pin, *parsed), {'"': "&quot;"})
            return stash(f'<a href="{url}" color="{LINK}"><font face="Courier" size="9">{label}</font></a>')

        text = re.sub(r"`([^`]+)`", code_span, text)
        text = re.sub(r"\[\[([^\]]+)\]\]", code_ref, text)
        text = escape(self.clean(text))
        text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: f'<a href="{m.group(2)}" color="{LINK}">{m.group(1)}</a>', text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)
        return re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], text)

    # --- block helpers ----------------------------------------------------
    def heading(self, level: int, text: str) -> Paragraph:
        if level == 1:
            self.chapter += 1
            self.section = 0
            number = f"{self.chapter}"
        elif level == 2:
            self.section += 1
            number = f"{self.chapter}.{self.section}"
        else:
            number = ""
        plain = re.sub(r"[`*]", "", self.clean(text))
        p = Paragraph(f"{number}&nbsp;&nbsp;{self.inline(text)}" if number else self.inline(text), STYLES[f"h{level}"])
        if level < 3:
            self.keys += 1
            p.toc_key = f"sec{self.keys}"
            p.toc_level = level - 1
            p.toc_text = f"{number}  {plain}"
        return p

    def table(self, rows: list[list[str]], widths: list[float] | None = None, total: float = CONTENT_WIDTH, plain: bool = False) -> Table:
        columns = len(rows[0])
        if widths is None:
            widest = [max(min(len(r[i]), 42) for r in rows) + 4 for i in range(columns)]
            widths = widest
        scale = total / sum(widths)
        cells = [
            [Paragraph(cell if plain else self.inline(cell), STYLES["head" if y == 0 else "cell"]) for cell in row]
            for y, row in enumerate(rows)
        ]
        t = Table(cells, colWidths=[w * scale for w in widths], repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def callout(self, text: str, warn: bool) -> Table:
        t = Table([[Paragraph(self.inline(text), STYLES["cell"])]], colWidths=[CONTENT_WIDTH])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), WARN_BG if warn else NOTE_BG),
            ("LINEBEFORE", (0, 0), (0, -1), 2.5, WARN if warn else ACCENT),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return t

    def code_block(self, lines: list[str], number_from: int | None = None) -> CodeBlock:
        out: list[str] = []
        for i, line in enumerate(lines):
            line = self.clean(line.expandtabs(4))
            prefix = f"{number_from + i:>4}  " if number_from is not None else ""
            width = CODE_WRAP - len(prefix)
            chunks = []
            while len(line) > width:
                indent = len(line) - len(line.lstrip())
                cut = line.rfind(" ", indent + 1, width) + 1 or width
                chunks.append(line[:cut].rstrip())
                line = "    " + line[cut:]
            chunks.append(line)
            out.append(prefix + chunks[0])
            out.extend(" " * len(prefix) + chunk for chunk in chunks[1:])
        return CodeBlock("\n".join(out), STYLES["code"])

    def code_directive(self, ref: str) -> list[Flowable]:
        parsed = self.parse_ref(ref)
        if parsed is None:
            return []
        path, start, end = parsed
        lines = self.repo.lines(self.pin, path)
        if lines is None:
            self.error(f"@code {ref}: not a file")
            return []
        start = start or 1
        end = end or len(lines)
        block = self.code_block(lines[start - 1:end], start)
        caption = Paragraph(self.inline(f"[[{ref}]]"), STYLES["caption"])
        return [KeepTogether([caption, block])] if end - start < 45 else [caption, block]

    def ctf_tables(self, fields: list[str]) -> list[Flowable]:
        records = self.repo.ctf_metadata(self.pin)
        if not records:
            self.error(f"@ctf-table: no CTF_database metadata at {self.pin[:7]}")
            return []
        width = (CONTENT_WIDTH - 14 * (len(fields) - 1)) / len(fields)
        tables = []
        for field in fields:
            counts: collections.Counter = collections.Counter()
            for record in records:
                if field == "family":
                    counts[str(record["event"]).split(" 20")[0]] += 1
                    continue
                if field not in record:
                    self.error(f"@ctf-table: unknown field '{field}'")
                    return []
                value = record[field]
                for item in value if isinstance(value, list) else [value]:
                    counts[str(item)] += 1
            items = sorted(counts.items()) if field == "year" else counts.most_common()
            rows = [[field.replace("_", " ").capitalize(), "Count", "Share"]]
            rows += [[escape(k), str(v), f"{100 * v / len(records):.0f}%"] for k, v in items]
            tables.append(self.table(rows, widths=[2.6, 1.2, 1.2], total=width, plain=True))
        if len(tables) == 1:
            return [tables[0], Spacer(1, 10)]
        outer = Table([tables], colWidths=[width + 14] * (len(fields) - 1) + [width], hAlign="LEFT")
        outer.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        return [outer, Spacer(1, 10)]

    # --- chapter parser ---------------------------------------------------
    def chapter_story(self, path: Path) -> list[Flowable]:
        self.source = path.name
        self.pin = self.meta["_pin"]
        text = path.read_text(encoding="utf-8")
        m = re.match(r"\s*<!--\s*pin:\s*(\S+)\s*-->\s*\n", text)
        if m:
            sha = self.repo.resolve(m.group(1))
            if sha is None:
                self.error(f"pin '{m.group(1)}' is not a commit in this repo")
            else:
                self.pin = sha
            text = text[m.end():]
        if not self.repo.is_pushed(self.pin):
            self.warnings.append(f"{self.source}: pin {self.pin[:7]} is not on any remote branch, so its links will 404 until pushed")

        story: list[Flowable] = []
        lines = text.split("\n")
        widths: list[float] | None = None
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if not stripped:
                i += 1
            elif stripped.startswith("```"):
                block = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    block.append(lines[i])
                    i += 1
                i += 1
                story.append(self.code_block(block))
            elif m := re.match(r"(#{1,3})\s+(.*)", stripped):
                level = len(m.group(1))
                if level == 1:
                    story.append(CondPageBreak(170))
                elif level == 2:
                    story.append(CondPageBreak(90))
                story.append(self.heading(level, m.group(2)))
                i += 1
            elif stripped.startswith("@"):
                name, _, arg = stripped.partition(" ")
                arg = arg.strip()
                if name == "@code":
                    story.extend(self.code_directive(arg))
                elif name == "@flow":
                    story.append(Flow([self.clean(a.strip()) for a in arg.split("|")]))
                elif name == "@note" or name == "@warn":
                    story.extend([self.callout(arg, name == "@warn"), Spacer(1, 9)])
                elif name == "@ctf-table":
                    story.extend(self.ctf_tables(arg.split()))
                elif name == "@widths":
                    widths = [float(w) for w in arg.split()]
                elif name == "@pagebreak":
                    story.append(PageBreak())
                else:
                    self.error(f"unknown directive {name}")
                i += 1
            elif stripped.startswith("|"):
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    row = [c.strip() for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))]
                    if not all(re.fullmatch(r":?-+:?", c) for c in row):
                        rows.append([c.replace("\\|", "|") for c in row])
                    i += 1
                if len({len(r) for r in rows}) != 1:
                    self.error(f"table near '{rows[0][0]}' has rows of different lengths")
                else:
                    story.extend([self.table(rows, widths), Spacer(1, 11)])
                widths = None
            elif m := re.match(r"(-|\d+\.)\s+(.*)", stripped):
                item = [m.group(2)]
                marker = m.group(1)
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip():
                    item.append(lines[i].strip())
                    i += 1
                story.append(Paragraph(self.inline(" ".join(item)), STYLES["bullet"], bulletText="•" if marker == "-" else marker))
            else:
                para = []
                while i < len(lines) and lines[i].strip() and not re.match(r"\s*(#{1,3}\s|```|@\w|\||-\s|\d+\.\s)", lines[i]):
                    para.append(lines[i].strip())
                    i += 1
                if not para:
                    self.error(f"could not parse line: {lines[i]}")
                    i += 1
                    continue
                story.append(Paragraph(self.inline(" ".join(para)), STYLES["body"]))
        return story


def title_block(meta: dict, sha: str, repo: Repo) -> list[Flowable]:
    url = f"{repo.base_url}/tree/{sha}"
    details = [
        f"<b>Authors:</b> {escape(meta['authors'])}",
        f'<b>Repository:</b> <a href="{repo.base_url}" color="{LINK}">{escape(repo.base_url)}</a>',
        f'<b>Code described as of:</b> <a href="{url}" color="{LINK}">commit {sha[:7]}</a> unless a chapter pins another',
        f"<b>Built:</b> {date.today().isoformat()}",
    ]
    toc = TableOfContents()
    toc.levelStyles = [STYLES["toc0"], STYLES["toc1"]]
    toc.dotsMinLevel = 0
    toc.tableStyle = TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ])
    return [
        Paragraph(escape(meta["title"]), STYLES["title"]),
        Paragraph(escape(meta["subtitle"]), STYLES["subtitle"]),
        Paragraph("<br/>".join(details), STYLES["meta"]),
        Paragraph("Contents", STYLES["toc_head"]),
        toc,
        PageBreak(),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "Project_Report.pdf")
    args = parser.parse_args()

    meta = yaml.safe_load((CONTENT / "00_meta.yml").read_text(encoding="utf-8"))
    repo = Repo(ROOT, meta["repository"])
    sha = repo.resolve(str(meta["pin"]))
    if sha is None:
        print(f"ERROR: pin '{meta['pin']}' in 00_meta.yml is not a commit in this repo", file=sys.stderr)
        return 1
    meta["_pin"] = sha

    builder = Builder(meta, repo)
    story = title_block(meta, sha, repo)
    chapters = sorted(p for p in CONTENT.glob("*.md") if not p.name.startswith("_"))
    for path in chapters:
        story.extend(builder.chapter_story(path))

    for warning in dict.fromkeys(builder.warnings):
        print(f"WARNING: {warning}", file=sys.stderr)
    if builder.errors:
        for error in builder.errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Build failed with {len(builder.errors)} error(s); PDF not written.", file=sys.stderr)
        return 1

    doc = ReportDoc(str(args.out), footer=meta["title"], title=meta["title"], author=meta["authors"], subject=meta["subtitle"])
    doc.multiBuild(story)
    print(f"Wrote {args.out} ({doc.page} pages, {len(chapters)} chapters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
