"""Load PDF and plain-text files as clean pages that remember where they came from."""

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class Page:
    text: str
    source: str
    number: int | None = None  # 1-based for PDFs, None for plain text


def load_pdf(path: Path) -> list[Page]:
    pages = []
    for number, pdf_page in enumerate(PdfReader(path).pages, start=1):
        text = pdf_page.extract_text()
        if text and text.strip():
            pages.append(Page(text=text, source=path.name, number=number))
    return pages


def load_text(path: Path) -> list[Page]:
    text = path.read_text(encoding="utf-8")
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
