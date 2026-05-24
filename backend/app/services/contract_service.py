from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ClauseChunk, Contract
from app.schemas import ContractCreate, ContractResponse
from app.services.chunking_service import ChunkingService
from app.services.retrieval_service import keywords


class ContractService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def create(self, payload: ContractCreate) -> Contract:
        contract = Contract(
            title=payload.title,
            client_name=payload.client_name,
            freelancer_name=payload.freelancer_name,
            source_type=payload.source_type,
            content=payload.content,
            tags_json=json.dumps(payload.tags),
        )
        self.db.add(contract)
        self.db.commit()
        self.db.refresh(contract)
        self._index(contract)
        self.db.commit()
        self.db.refresh(contract)
        return contract

    def _index(self, contract: Contract) -> None:
        chunks = ChunkingService(self.settings.chunk_size, self.settings.chunk_overlap).chunk_contract(contract.content)
        for index, chunk in enumerate(chunks, start=1):
            self.db.add(
                ClauseChunk(
                    contract_id=contract.id,
                    chunk_id=f"contract-{contract.id}-chunk-{index}",
                    section=chunk.section,
                    text=chunk.text,
                    keywords_json=json.dumps(keywords(chunk.text)),
                    character_start=chunk.character_start,
                    character_end=chunk.character_end,
                )
            )

    @staticmethod
    def to_response(contract: Contract) -> ContractResponse:
        return ContractResponse(
            id=contract.id,
            title=contract.title,
            client_name=contract.client_name,
            freelancer_name=contract.freelancer_name,
            source_type=contract.source_type,
            tags=json.loads(contract.tags_json or "[]"),
            chunk_count=len(contract.chunks),
            created_at=contract.created_at,
        )

