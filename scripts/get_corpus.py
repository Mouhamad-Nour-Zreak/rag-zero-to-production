"""Download the research papers used as the corpus into data/corpus/."""

import time
import urllib.request
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parents[1] / "data" / "corpus"

# Versions are pinned so that results stay reproducible.
PAPERS = {
    "rag": "2005.11401v4",
    "dpr": "2004.04906v3",
    "colbert": "2004.12832v2",
    "sentence-bert": "1908.10084v1",
    "hnsw": "1603.09320v4",
    "hyde": "2212.10496v1",
    "lost-in-the-middle": "2307.03172v3",
    "matryoshka": "2205.13147v4",
}


def download(arxiv_id: str, target: Path) -> None:
    # export.arxiv.org is the host arXiv sets aside for scripts.
    request = urllib.request.Request(
        f"https://export.arxiv.org/pdf/{arxiv_id}",
        headers={"User-Agent": "corpus-downloader/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read()
    if not content.startswith(b"%PDF"):
        raise RuntimeError(f"{arxiv_id}: the server did not return a PDF")
    target.write_bytes(content)


def main() -> None:
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    for name, arxiv_id in PAPERS.items():
        target = CORPUS_DIR / f"{name}.pdf"
        if target.exists():
            print(f"skip  {target.name}")
            continue
        download(arxiv_id, target)
        print(f"saved {target.name} ({target.stat().st_size / 1e6:.1f} MB)")
        time.sleep(3)


if __name__ == "__main__":
    main()
