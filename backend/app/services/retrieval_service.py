from __future__ import annotations

import json
import re
from collections import Counter

from sqlalchemy.orm import Session

from app.models import ClauseChunk
from app.schemas import RetrievedClause

STOPWORDS = {
    "the",
    "and",
    "or",
    "for",
    "with",
    "shall",
    "must",
    "this",
    "that",
    "from",
    "into",
    "within",
    "upon",
    "contract",
    "agreement",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9_/-]+", text.lower())
    return [token for token in tokens if len(token) > 2 and token not in STOPWORDS]


def keywords(text: str) -> list[str]:
    counts = Counter(tokenize(text))
    return [token for token, _ in counts.most_common(50)]


class RetrievalService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def retrieve(self, contract_id: int, query: str, top_k: int = 5) -> list[RetrievedClause]:
        query_terms = set(tokenize(query))
        if not query_terms:
            return []

        scored: list[tuple[float, ClauseChunk]] = []
        chunks = self.db.query(ClauseChunk).filter(ClauseChunk.contract_id == contract_id).all()
        for chunk in chunks:
            chunk_terms = set(json.loads(chunk.keywords_json or "[]")) or set(tokenize(chunk.text))
            overlap = query_terms & chunk_terms
            if not overlap:
                continue
            score = len(overlap) / max(len(query_terms), 1)
            if any(term in chunk.section.lower() for term in query_terms):
                score += 0.12
            scored.append((round(min(score, 1.0), 3), chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            RetrievedClause(
                chunk_id=chunk.chunk_id,
                contract_id=chunk.contract_id,
                section=chunk.section,
                score=score,
                text=chunk.text,
                citation=f"[{chunk.section}, {chunk.chunk_id}]",
            )
            for score, chunk in scored[:top_k]
        ]

