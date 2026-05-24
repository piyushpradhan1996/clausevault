from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Chunk:
    section: str
    text: str
    character_start: int
    character_end: int


class ChunkingService:
    def __init__(self, chunk_size: int = 900, chunk_overlap: int = 120) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = min(chunk_overlap, max(1, chunk_size // 3))

    def chunk_contract(self, content: str) -> list[Chunk]:
        sections = self._sections(content)
        chunks: list[Chunk] = []
        cursor = 0
        for section, text in sections:
            clean = re.sub(r"\s+", " ", text).strip()
            if not clean:
                continue
            start = 0
            while start < len(clean):
                end = min(start + self.chunk_size, len(clean))
                chunk_text = clean[start:end].strip()
                if chunk_text:
                    chunks.append(Chunk(section, chunk_text, cursor + start, cursor + end))
                if end >= len(clean):
                    break
                start = max(start + 1, end - self.chunk_overlap)
            cursor += len(clean) + 1
        return chunks

    def _sections(self, content: str) -> list[tuple[str, str]]:
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        sections: list[tuple[str, list[str]]] = []
        current_title = "Contract"
        current_lines: list[str] = []

        heading_pattern = re.compile(r"^(\d+[\).\s-]+)?([A-Z][A-Za-z /&-]{3,80})(:)?$")
        for line in lines:
            is_heading = bool(heading_pattern.match(line)) and len(line.split()) <= 10
            if is_heading and current_lines:
                sections.append((current_title, current_lines))
                current_title = line.rstrip(":")
                current_lines = []
            else:
                if is_heading:
                    current_title = line.rstrip(":")
                else:
                    current_lines.append(line)
        if current_lines:
            sections.append((current_title, current_lines))

        if not sections:
            return [("Contract", content)]
        return [(title, "\n".join(parts)) for title, parts in sections]

