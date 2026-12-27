# Build plan

One repo that grows in four stages. Each stage ends with a tagged release, so the commit history tells the story.

| Stage | What gets added | Release | Done when |
| --- | --- | --- | --- |
| 1. RAG from scratch | The full pipeline without a framework, then a LlamaIndex rewrite | `v0.1` | The README explains the chunk size and what breaks when it doubles |
| 2. Agentic RAG | Router, relevance grader, query rewriting, web fallback, capped retries | `v0.2` | A question the documents can't answer gets an honest "I don't know" |
| 3. Evaluation | 50 to 100 question golden set, retrieval and answer metrics, tracing, CI | `v0.3` | Changing the chunk size gives a measured difference, and CI fails on a regression |
| 4. Production | FastAPI streaming, Docker, caching, auth, rate limits, live URL, load test | `v1.0` | Anyone can `curl` the public endpoint and get an answer |

## Stage 1: RAG from scratch

| Step | Build | Files | Check before moving on |
| --- | --- | --- | --- |
| 1 | Project setup | `pyproject.toml`, `src/rag/`, `tests/` | Tests and lint pass, first push is on GitHub |
| 2 | Corpus script and document loader (PDF and plain text) | `scripts/get_corpus.py`, `src/rag/load.py` | Text from one PDF page reads correctly, with file name and page number kept |
| 3 | Fixed-size and recursive chunking behind one flag | `src/rag/chunk.py` | Tests cover overlap, short text and empty text |
| 4 | Local embeddings | `src/rag/embed.py` | Two similar sentences score higher than two unrelated ones |
| 5 | Vector store and top-k cosine search in plain NumPy | `src/rag/store.py`, `src/rag/cli.py` | `rag search "..."` prints chunks with scores and sources |
| 6 | Prompt assembly and cited answers from a local model | `src/rag/prompt.py`, `src/rag/answer.py` | `rag ask "..."` cites file and page, and declines when the context has no answer |
| 7 | Chunk-size experiment on about 20 labelled questions | `experiments/chunk_size.py` | A table shows recall@k and MRR at size N and 2N |
| 8 | BM25, rank fusion (RRF) and a reranker | `src/rag/bm25.py`, `src/rag/hybrid.py`, `src/rag/rerank.py` | The same 20 questions show whether each one helps |
| 9 | Qdrant behind the same store interface | `src/rag/store_qdrant.py` | Same top results as the NumPy store on the test questions |
| 10 | Small Streamlit page, LlamaIndex rewrite, final README | `app.py`, `src/rag_llamaindex/` | README compares both versions and `v0.1` is tagged |

## Design choices

- **Corpus:** a small set of public research papers about retrieval (RAG, DPR, HNSW, ColBERT, HyDE and similar). A script downloads them, so the repo contains no PDFs and anyone can reproduce the results. Two-column PDFs are also an honest test for the loader.
- **Embedding model:** `BAAI/bge-small-en-v1.5` to start. It runs on a CPU and gives 384-dimension vectors. It reads at most 512 tokens, so longer chunks are cut off. Step 7 has to account for that.
- **Answer model:** a local model through Ollama, called with the `openai` client. Moving to a hosted model later only changes the base URL, key and model name.
- **Dependencies:** each one is added in the step that first needs it.
- **Left for later:** query rewriting and agents belong to stage 2, and tracing belongs to stage 3.

## How each step works

1. Write the smallest version that runs.
2. Add a test for the behaviour that is easy to get wrong.
3. Commit with a message that says what changed and why.
4. Write down any number or surprise for the README.
