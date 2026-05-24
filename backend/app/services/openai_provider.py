from __future__ import annotations

import json

from app.models import Contract
from app.schemas import ContractAnalysisResult, RetrievedClause
from app.services.mock_contract_provider import MockContractProvider


class OpenAIProvider(MockContractProvider):
    provider_name = "openai"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def analyze_contract(self, contract: Contract, retrieved_context: list[RetrievedClause], prompt: str) -> ContractAnalysisResult:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            context = "\n\n".join(f"{chunk.citation}\n{chunk.text}" for chunk in retrieved_context)
            response = client.responses.create(
                model="gpt-4.1-mini",
                input=[
                    {"role": "system", "content": prompt},
                    {
                        "role": "user",
                        "content": (
                            f"Contract title: {contract.title}\n"
                            f"Client: {contract.client_name}\n"
                            f"Freelancer: {contract.freelancer_name}\n"
                            f"Retrieved clauses:\n{context}\n\n"
                            "Return valid JSON matching ContractAnalysisResult."
                        ),
                    },
                ],
            )
            payload = json.loads(response.output_text)
            payload["contract_id"] = contract.id
            payload["title"] = contract.title
            return ContractAnalysisResult.model_validate(payload)
        except Exception:
            return super().analyze_contract(contract, retrieved_context, prompt)

