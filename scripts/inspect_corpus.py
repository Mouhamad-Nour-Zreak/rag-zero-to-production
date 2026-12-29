"""Print a summary of the corpus and one full page to read by eye.

Examples:
    inspect_corpus.py hnsw.pdf 9
    inspect_corpus.py hnsw.pdf 9 --raw   (the same page before cleaning)
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from rag.clean import clean_pages
from rag.load import load_folder

CORPUS_DIR = Path(__file__).resolve().parents[1] / "data" / "corpus"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", default="dpr.pdf")
    parser.add_argument("page", nargs="?", type=int, default=2)
    parser.add_argument("--raw", action="store_true", help="skip the cleaning step")
    args = parser.parse_args()

    pages = load_folder(CORPUS_DIR)
    if not args.raw:
        pages = clean_pages(pages)

    page_count = Counter(page.source for page in pages)
    characters = Counter()
    for page in pages:
        characters[page.source] += len(page.text)

    for name, count in page_count.items():
        print(f"{name:<28}{count:>4} pages{characters[name]:>10,} characters")
    print(f"{'total':<28}{len(pages):>4} pages{characters.total():>10,} characters")

    sample = next((p for p in pages if (p.source, p.number) == (args.source, args.page)), None)
    if sample is None:
        sys.exit(f"No text found for {args.source}, page {args.page}")
    print(f"\n--- {args.source}, page {args.page} ---\n{sample.text}")


if __name__ == "__main__":
    main()
