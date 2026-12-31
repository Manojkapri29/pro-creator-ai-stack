"""Local Hybrid RAG engine: Markdown ingestion, overlapping chunking, BM25 + TF-IDF RRF."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_TOKEN_RE = re.compile(r"[a-zA-Z0-9_@.-]+")


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    source: str
    section: str
    text: str


@dataclass(frozen=True)
class RetrievalResult:
    chunk: DocumentChunk
    score: float
    bm25_rank: int | None
    vector_rank: int | None

    def to_dict(self) -> dict[str, object]:
        return {
            "chunk_id": self.chunk.chunk_id,
            "source": self.chunk.source,
            "section": self.chunk.section,
            "text": self.chunk.text,
            "score": round(self.score, 6),
            "bm25_rank": self.bm25_rank,
            "vector_rank": self.vector_rank,
        }


def tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in _TOKEN_RE.findall(text)]


def chunk_markdown(
    content: str,
    source: str,
    chunk_words: int = 120,
    overlap_words: int = 20,
) -> list[DocumentChunk]:
    """Split markdown respecting `##` section headings with word-level overlap."""
    if chunk_words <= 0:
        raise ValueError("chunk_words must be positive")
    if overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("overlap_words must satisfy 0 <= overlap_words < chunk_words")

    sections: list[tuple[str, str]] = []
    current_heading = "Overview"
    buf: list[str] = []

    for line in content.splitlines():
        if line.startswith("#"):
            if buf:
                body = "\n".join(buf).strip()
                if body:
                    sections.append((current_heading, body))
                buf = []
            current_heading = line.lstrip("#").strip() or "Overview"
        else:
            buf.append(line)

    if buf:
        body = "\n".join(buf).strip()
        if body:
            sections.append((current_heading, body))

    chunks: list[DocumentChunk] = []
    step = chunk_words - overlap_words
    for heading, body in sections:
        words = body.split()
        if not words:
            continue
        if len(words) <= chunk_words:
            cid = f"{source}#c{len(chunks) + 1}"
            chunks.append(DocumentChunk(chunk_id=cid, source=source, section=heading, text=body))
            continue

        for start in range(0, len(words), step):
            slice_words = words[start : start + chunk_words]
            if not slice_words:
                break
            cid = f"{source}#c{len(chunks) + 1}"
            chunks.append(
                DocumentChunk(
                    chunk_id=cid,
                    source=source,
                    section=heading,
                    text=" ".join(slice_words),
                )
            )
            if start + chunk_words >= len(words):
                break
    return chunks


def load_file_as_markdown(path: str | Path) -> str:
    """Read Markdown/text directly or convert PDF/DOCX/PPTX/XLSX via MarkItDown."""
    p = Path(path)
    if p.suffix.lower() in {".md", ".txt", ".markdown"}:
        return p.read_text(encoding="utf-8")
    from markitdown import MarkItDown

    converter = MarkItDown()
    result = converter.convert(str(p))
    return result.text_content


class HybridRAGIndex:
    """Hybrid retriever fusing BM25 lexical ranks and TF-IDF cosine ranks via RRF."""

    def __init__(self, rrf_k: int = 60) -> None:
        self.rrf_k = rrf_k
        self.chunks: list[DocumentChunk] = []
        self._bm25: BM25Okapi | None = None
        self._vectorizer: TfidfVectorizer | None = None
        self._tfidf_matrix = None

    def add_markdown(self, content: str, source: str) -> int:
        new_chunks = chunk_markdown(content, source=source)
        if not new_chunks:
            return 0
        self.chunks.extend(new_chunks)
        self._rebuild()
        return len(new_chunks)

    def add_file(self, path: str | Path) -> int:
        p = Path(path)
        md = load_file_as_markdown(p)
        return self.add_markdown(md, source=p.name)

    def _rebuild(self) -> None:
        tokenized = [tokenize(f"{c.section} {c.text}") for c in self.chunks]
        self._bm25 = BM25Okapi(tokenized)
        texts = [f"{c.section}\n{c.text}" for c in self.chunks]
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self._tfidf_matrix = self._vectorizer.fit_transform(texts)

    def search(self, query: str, top_k: int = 3) -> list[RetrievalResult]:
        if not self.chunks or self._bm25 is None or self._vectorizer is None:
            return []
        q = query.strip()
        if not q:
            return []

        top_k = max(1, min(top_k, len(self.chunks)))
        q_tokens = tokenize(q)
        bm25_scores = np.asarray(self._bm25.get_scores(q_tokens), dtype=float)
        q_vec = self._vectorizer.transform([q])
        vec_scores = cosine_similarity(q_vec, self._tfidf_matrix).ravel()

        bm25_order = np.argsort(-bm25_scores)
        vec_order = np.argsort(-vec_scores)

        bm25_ranks = {int(idx): rank + 1 for rank, idx in enumerate(bm25_order) if bm25_scores[idx] > 0}
        vec_ranks = {int(idx): rank + 1 for rank, idx in enumerate(vec_order) if vec_scores[idx] > 0}

        candidate_ids = set(bm25_ranks.keys()) | set(vec_ranks.keys())
        if not candidate_ids:
            return []

        scored: list[RetrievalResult] = []
        for idx in candidate_ids:
            score = 0.0
            b_rank = bm25_ranks.get(idx)
            v_rank = vec_ranks.get(idx)
            if b_rank is not None:
                score += 1.0 / (self.rrf_k + b_rank)
            if v_rank is not None:
                score += 1.0 / (self.rrf_k + v_rank)
            scored.append(
                RetrievalResult(
                    chunk=self.chunks[idx],
                    score=score,
                    bm25_rank=b_rank,
                    vector_rank=v_rank,
                )
            )

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]


def build_default_index() -> HybridRAGIndex:
    kb_path = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.md"
    index = HybridRAGIndex()
    if kb_path.exists():
        index.add_file(kb_path)
    return index
