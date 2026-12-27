"""Print a summary of the loaded corpus and one full page to read by eye.

Usage: inspect_corpus.py [file name] [page number]
"""

import sys
from collections import Counter
from pathlib import Path

from rag.load import load_folder

CORPUS_DIR = Path(__file__).resolve().parents[1] / "data" / "corpus"


def main() -> None:
    source = sys.argv[1] if len(sys.argv) > 1 else "dpr.pdf"
    number = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    pages = load_folder(CORPUS_DIR)

    page_count = Counter(page.source for page in pages)
    characters = Counter()
    for page in pages:
        characters[page.source] += len(page.text)

    for name, count in page_count.items():
        print(f"{name:<28}{count:>4} pages{characters[name]:>10,} characters")
    print(f"{'total':<28}{len(pages):>4} pages{characters.total():>10,} characters")

    sample = next((p for p in pages if (p.source, p.page) == (source, number)), None)
    if sample is None:
        sys.exit(f"No text found for {source}, page {number}")
    print(f"\n--- {source}, page {number} ---\n{sample.text}")


if __name__ == "__main__":
    main()
