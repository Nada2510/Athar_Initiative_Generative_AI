import json
import math
from pathlib import Path

from rag.chunking import chunk_blocks
from rag.document_loader import load_docx
from rag.embeddings import embed


def cosine(a, b):
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def build_index(file, name, path="data/index.json"):
    chunks = chunk_blocks(load_docx(file), name)
    if not chunks:
        raise ValueError("No readable text found in the document.")
    vectors = embed([f"{c['section']}\n{c['text']}" for c in chunks])
    for chunk, vector in zip(chunks, vectors):
        chunk["vector"] = vector
    Path(path).parent.mkdir(exist_ok=True)
    Path(path).write_text(json.dumps(chunks), encoding="utf-8")
    return chunks


def retrieve(query, index, k=4):
    q = embed([query])[0]
    best = sorted(index, key=lambda c: cosine(q, c["vector"]), reverse=True)[:k]
    return [{key: c[key] for key in ("source", "section", "text")} for c in best]
