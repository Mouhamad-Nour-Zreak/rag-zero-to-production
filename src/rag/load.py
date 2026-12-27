"""Load PDF and plain-text files as clean pages that remember where they came from."""

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


@dataclass(frozen=True)
class Page:
    text: str
    source: str
    page: int | None = None  # 1-based for PDFs, None for plain text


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


def load_pdf(path: Path) -> list[Page]:
    pages = []
    for number, pdf_page in enumerate(PdfReader(path).pages, start=1):
        text = clean_text(pdf_page.extract_text())
        if text:
            pages.append(Page(text=text, source=path.name, page=number))
    return pages


def load_text(path: Path) -> list[Page]:
    text = clean_text(path.read_text(encoding="utf-8"))
    return [Page(text=text, source=path.name)] if text else []


LOADERS = {".pdf": load_pdf, ".txt": load_text, ".md": load_text}


def load_file(path: Path) -> list[Page]:
    loader = LOADERS.get(path.suffix.lower())
    if loader is None:
        raise ValueError(f"Unsupported file type: {path.name}")
    return loader(path)


def load_folder(folder: Path) -> list[Page]:
    """Load every supported file, in a stable order. Other file types are skipped."""
    if not folder.is_dir():
        raise NotADirectoryError(folder)
    pages = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() in LOADERS:
            pages.extend(load_file(path))
    return pages
