# RAG: zero to production

A retrieval-augmented generation system built without a framework first,
so every design choice can be explained and measured.

**Status:** loading and cleaning are done, chunking is next. See the [build plan](docs/PLAN.md).

## Pipeline so far

```text
PDF / text files  ->  load.py  ->  clean.py  ->  (next) chunk, embed, search, answer
```

**Corpus:** 8 research papers about retrieval (RAG, DPR, ColBERT, Sentence-BERT, HNSW, HyDE,
Lost in the Middle, Matryoshka). A script downloads them from arXiv, so no PDFs are stored here.

**Load** ([`load.py`](src/rag/load.py)): turns each file into pages that keep their file name and
page number, so that answers can cite their source later.

**Clean** ([`clean.py`](src/rag/clean.py)): removes text that would pollute search.

| Problem found in the PDFs | What the code does |
| --- | --- |
| Words split across lines (`retrie-` / `val`) and broken letters (`li/t_tle`) | Repairs them |
| Page headers, page numbers and arXiv stamps | Removes first or last lines that repeat on 3 or more pages, and the stamps |
| Reference lists, full of paper titles that match many questions but answer none | Removes them, keeps the appendices |
| Axis numbers and legends extracted from charts | Removes the short lines above a figure caption |
| Tables, algorithms and captions | Keeps them, because they carry information |

| | Pages | Characters |
| --- | --- | --- |
| Loaded | 130 | 534,214 |
| After cleaning | 106 | 411,137 (23% less) |

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```bash
uv sync
uv run python scripts/get_corpus.py                      # download the papers
uv run python scripts/inspect_corpus.py hnsw.pdf 9       # read one cleaned page
uv run python scripts/inspect_corpus.py hnsw.pdf 9 --raw # the same page before cleaning
uv run pytest
```

## Known limits

- Joining split words also joins some real hyphens: `fine-` / `tuned` becomes `finetuned`.
- Some chart labels survive when an empty line separates them from the caption.
- Equations lose their layout, and a few symbols are not readable.
