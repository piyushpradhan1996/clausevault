from __future__ import annotations

from abc import ABC, abstractmethod

from app.config import get_settings
from app.models import Contract
from app.schemas import AskResponse, ContractAnalysisResult, RetrievedClause


class BaseContractProvider(ABC):
    provider_name: str

    @abstractmethod
    def analyze_contract(self, contract: Contract, retrieved_context: list[RetrievedClause], prompt: str) -> ContractAnalysisResult:
        raise NotImplementedError

    @abstractmethod
    def answer_question(self, contract: Contract, question: str, retrieved_context: list[RetrievedClause], prompt: str) -> str:
        raise NotImplementedError


def get_contract_provider() -> BaseContractProvider:
    settings = get_settings()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        from app.services.openai_provider import OpenAIProvider

        return OpenAIProvider(settings.openai_api_key)
    from app.services.mock_contract_provider import MockContractProvider

    return MockContractProvider()

