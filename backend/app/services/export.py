import re
from html.parser import HTMLParser
from io import BytesIO
from typing import Any

import bleach
from docx import Document as WordDocument
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

# Block-level tags that should start a new paragraph/heading in the PDF.
_BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote"}
# Inline formatting tags tracked while parsing.
_BOLD_TAGS = {"b", "strong"}
_ITALIC_TAGS = {"i", "em"}
_UNDERLINE_TAGS = {"u"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

_WHITESPACE = re.compile(r"[ \t\r\n\f\v\xa0]+")


def csv_safe(value: Any) -> str:
    """Neutralise spreadsheet formula injection when exporting CSV."""
    text = "" if value is None else str(value)
    if text[:1] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def content_text(content_html: str) -> str:
    return bleach.clean(content_html, tags=[], strip=True).replace("&nbsp;", " ").strip()


class _BlockParser(HTMLParser):
    """Collect the document into blocks of inline runs so it can be laid out."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict[str, Any]] = []
        self._current: dict[str, Any] | None = None
        self._bold = 0
        self._italic = 0
        self._underline = 0

    def _ensure_block(self) -> dict[str, Any]:
        if self._current is None:
            self._current = {"tag": "p", "runs": []}
        return self._current

    def _append(self, text: str, *, break_line: bool = False) -> None:
        if break_line:
            self._ensure_block()["runs"].append(("\n", False, False, False))
            return
        if not text:
            return
        if self._current is None and not text.strip():
            return
        normalised = _WHITESPACE.sub(" ", text)
        self._ensure_block()["runs"].append((normalised, self._bold > 0, self._italic > 0, self._underline > 0))

    def _flush(self) -> None:
        if self._current is not None:
            self.blocks.append(self._current)
            self._current = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in _BLOCK_TAGS:
            self._flush()
            self._current = {"tag": tag, "runs": []}
        elif tag in _BOLD_TAGS:
            self._bold += 1
        elif tag in _ITALIC_TAGS:
            self._italic += 1
        elif tag in _UNDERLINE_TAGS:
            self._underline += 1
        elif tag == "br":
            self._append("", break_line=True)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "br":
            self._append("", break_line=True)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _BLOCK_TAGS:
            self._flush()
        elif tag in _BOLD_TAGS:
            self._bold = max(0, self._bold - 1)
        elif tag in _ITALIC_TAGS:
            self._italic = max(0, self._italic - 1)
        elif tag in _UNDERLINE_TAGS:
            self._underline = max(0, self._underline - 1)

    def handle_data(self, data: str) -> None:
        self._append(data)

    def close(self) -> None:
        super().close()
        self._flush()


def _runs_to_markup(runs: list[tuple[str, bool, bool, bool]]) -> str:
    parts: list[str] = []
    for text, bold, italic, underline in runs:
        escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        escaped = escaped.replace("\n", "<br/>")
        if bold:
            escaped = f"<b>{escaped}</b>"
        if italic:
            escaped = f"<i>{escaped}</i>"
        if underline:
            escaped = f"<u>{escaped}</u>"
        parts.append(escaped)
    return re.sub(r" {2,}", " ", "".join(parts)).strip()


def _pdf_styles() -> dict[str, ParagraphStyle]:
    body = ParagraphStyle(
        "Body",
        fontName="Times-Roman",
        fontSize=11.5,
        leading=11.5 * 1.45,
        alignment=TA_LEFT,
        spaceAfter=9,
    )
    return {
        "body": body,
        "h1": ParagraphStyle(
            "Heading1", parent=body, fontName="Times-Bold", fontSize=16, leading=16 * 1.3, spaceBefore=6, spaceAfter=10
        ),
        "h2": ParagraphStyle(
            "Heading2", parent=body, fontName="Times-Bold", fontSize=14, leading=14 * 1.3, spaceBefore=4, spaceAfter=9
        ),
        "h3": ParagraphStyle(
            "Heading3", parent=body, fontName="Times-Bold", fontSize=12, leading=12 * 1.3, spaceBefore=2, spaceAfter=8
        ),
        "li": ParagraphStyle("ListItem", parent=body, leftIndent=16, bulletIndent=4, spaceAfter=5),
        "blockquote": ParagraphStyle(
            "Blockquote", parent=body, fontName="Times-Italic", leftIndent=18, rightIndent=8
        ),
    }


def _build_pdf(content_html: str, title: str) -> bytes:
    parser = _BlockParser()
    parser.feed(content_html or "")
    parser.close()

    styles = _pdf_styles()
    flowables: list[Any] = []
    for block in parser.blocks:
        markup = _runs_to_markup(block["runs"])
        if not markup or markup == "<br/>":
            continue
        tag = block["tag"]
        if tag in _HEADING_TAGS:
            flowables.append(Paragraph(markup, styles.get(tag, styles["h3"])))
        elif tag == "li":
            flowables.append(Paragraph(markup, styles["li"], bulletText="\u2022"))
        elif tag == "blockquote":
            flowables.append(Paragraph(markup, styles["blockquote"]))
        else:
            flowables.append(Paragraph(markup, styles["body"]))

    if not flowables:
        flowables.append(Paragraph("", styles["body"]))

    margin = 20 * mm
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=title,
        author="Scholario",
    )
    document.build(flowables)
    return output.getvalue()


def export_document(content_html: str, title: str, format_name: str) -> tuple[bytes, str, str]:
    text = content_text(content_html)
    if format_name == "txt":
        return text.encode("utf-8"), "text/plain; charset=utf-8", f"{title}.txt"
    if format_name == "docx":
        document = WordDocument()
        for paragraph in text.splitlines():
            document.add_paragraph(paragraph)
        output = BytesIO()
        document.save(output)
        return (
            output.getvalue(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            f"{title}.docx",
        )
    if format_name == "pdf":
        return _build_pdf(content_html, title), "application/pdf", f"{title}.pdf"
    raise ValueError("format must be docx, pdf, or txt")
