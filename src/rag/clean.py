"""Remove text that would pollute search: headers, reference lists and chart labels.

Tables, algorithms and captions are kept. Keeping them in one piece is the chunker's job.
"""

import re
from collections import Counter
from dataclasses import replace
from itertools import groupby

from rag.load import Page

LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})

ARXIV_STAMP = re.compile(r"arXiv:\d{4}\.\d+v\d+ \[.+\] .+")
REFERENCES = re.compile(r"(\d+\.? )?references", re.IGNORECASE)
APPENDIX = re.compile(r"A [A-Z][a-z].*")
# "Figure 3: The ..." and "Fig. 3. The ..." are captions. "Figure 3 shows ..." is a sentence.
FIGURE_CAPTION = re.compile(r"(Figure|Fig\.) ?\d+[.:]")
HEADING = re.compile(r"([A-Z]|\d(\.\d)*) [A-Z][a-z].*")  # "B Human Evaluation", "4.2 Results"

DIVIDER = re.compile(r"\W{3,}")
MIN_REPEATS = 3  # a first or last line seen on this many pages is a header or footer
MAX_LABEL_LENGTH = 30  # chart labels are short, body lines are not


def _shape(line: str) -> str:
    """Hide numbers so that "TITLE 3" and "TITLE 5" count as the same header."""
    return re.sub(r"\d+", "#", line)


def remove_headers(pages: list[list[str]]) -> list[list[str]]:
    first = Counter(_shape(lines[0]) for lines in pages if lines)
    last = Counter(_shape(lines[-1]) for lines in pages if lines)
    result = []
    for lines in pages:
        lines = [line for line in lines if not ARXIV_STAMP.fullmatch(line)]
        if lines and first[_shape(lines[0])] >= MIN_REPEATS:
            lines = lines[1:]
        if lines and last[_shape(lines[-1])] >= MIN_REPEATS:
            lines = lines[:-1]
        result.append(lines)
    return result


def remove_references(pages: list[list[str]]) -> list[list[str]]:
    """Drop everything from the last "References" heading up to appendix A, if there is one."""
    headings = [
        (page_number, row_number)
        for page_number, lines in enumerate(pages)
        for row_number, line in enumerate(lines)
        if REFERENCES.fullmatch(line)
    ]
    if not headings:
        return pages

    start = headings[-1]
    inside = False
    result = []
    for page_number, lines in enumerate(pages):
        lines_kept_in_page = []
        for row, line in enumerate(lines):
            if (page_number, row) == start:
                inside = True
            elif inside and APPENDIX.fullmatch(line):
                inside = False
            if not inside:
                lines_kept_in_page.append(line)
        result.append(lines_kept_in_page)
    return result


def _is_label(line: str) -> bool:
    if not line or len(line) > MAX_LABEL_LENGTH or HEADING.fullmatch(line):
        return False
    return line[-1] not in ".:;,?!"


def remove_figure_labels(lines: list[str]) -> list[str]:
    """Drop the short lines (axis ticks, legends) that sit right above a figure caption."""
    kept: list[str] = []
    for line in lines:
        if FIGURE_CAPTION.match(line):
            while kept and not kept[-1]:
                kept.pop()
            while kept and _is_label(kept[-1]):
                kept.pop()
        kept.append(line)
    return kept


def clean_text(text: str) -> str:
    """Fix common PDF extraction noise but keep line breaks for the chunker."""
    text = text.replace("\r\n", "\n").translate(LIGATURES)
    # in PDF and some windows files system they use \r\n to end the line instead of \n .
    # "diﬃcult\r\n\x00ﬁle" -> "difficult\nfile".

    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", text)
    # invisible control characters special to PDF format it ruins the text after extraction to TEXT
    # \x00 is null byte (control character) unextractable character

    text = re.sub(r"/((?:[A-Za-z]_)+)(?=[A-Za-z])", lambda m: m[1].replace("_", ""), text)
    # "/H_e_l_l_o" => "Hello"
    # noticed some examples after extraction for this Clean.

    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    # (?<=[a-z]) => Positive lookbehind , it means be sure that the previous is small english letter.
    # (?=[a-z]) => Positive lookahead , it means be sure that the next is small english letter.
    # "retrie-\nval" -> "retrieval" => very common in research papers.
    # < means check before cause the default is checking after.

    text = re.sub(r"[ \t\u00a0]+", " ", text)
    # " " and \t and \u00a0 => non-breaking space its different from normal space programmatically.

    text = re.sub(r" ?\n ?", "\n", text)
    # clean extra spaces might be caused from PDF Margins
    # "End of line \n Start of next" => "End of line\nStart of next"

    text = re.sub(r"\n{3,}", "\n\n", text)
    # catch 3 of \n of more and make it just 2 of \n
    # "Paragraph 1\n\n\n\nParagraph 2" => "Paragraph 1\n\nParagraph 2"

    return text.strip()


def clean_pages(pages: list[Page]) -> list[Page]:
    """Clean each document as a whole. Pages left empty are dropped, numbers never change."""
    result = []
    for _, group in groupby(pages, key=lambda page: page.source):
        document = list(group)
        document = [replace(page, text=clean_text(page.text)) for page in document]
        lines = remove_headers([page.text.split("\n") for page in document])
        lines = remove_references(lines)
        for page, page_lines in zip(document, lines, strict=True):
            page_lines = [line for line in page_lines if not DIVIDER.fullmatch(line)]
            text = "\n".join(remove_figure_labels(page_lines)).strip()
            if text:
                result.append(replace(page, text=text))
    return result
