from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


RiskLevel = Literal["low", "medium", "high"]
ObligationType = Literal["payment", "deliverable", "renewal", "termination", "confidentiality", "compliance", "other"]


class ContractCreate(BaseModel):
    title: str = Field(..., min_length=1)
    client_name: str = ""
    freelancer_name: str = ""
    source_type: str = "pasted_text"
    content: str = Field(..., min_length=40)
    tags: list[str] = Field(default_factory=list)


class ContractResponse(BaseModel):
    id: int
    title: str
    client_name: str
    freelancer_name: str
    source_type: str
    tags: list[str]
    chunk_count: int
    created_at: datetime


class RetrievedClause(BaseModel):
    chunk_id: str
    contract_id: int
    section: str
    score: float
    text: str
    citation: str


class Obligation(BaseModel):
    id: str
    type: ObligationType
    title: str
    responsible_party: str
    due_date: str = "not specified"
    description: str
    risk_level: RiskLevel
    citation: str


class PaymentTerm(BaseModel):
    title: str
    amount_or_rate: str = "not specified"
    due_date: str = "not specified"
    invoice_trigger: str = "not specified"
    citation: str


class RenewalTerm(BaseModel):
    title: str
    notice_period: str = "not specified"
    renewal_behavior: str
    citation: str


class RiskItem(BaseModel):
    title: str
    severity: RiskLevel
    why_it_matters: str
    suggested_action: str
    citation: str


class ContractAnalysisResult(BaseModel):
    contract_id: int
    title: str
    executive_summary: str
    obligations: list[Obligation]
    payment_terms: list[PaymentTerm]
    renewal_terms: list[RenewalTerm]
    risks: list[RiskItem]
    key_dates: list[str]
    follow_up_questions: list[str]
    citations: list[str]


class GuardrailResult(BaseModel):
    passed: bool
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class ModelMetadata(BaseModel):
    provider: str
    prompt_version: str
    used_rag: bool
    retrieved_context_count: int


class AnalysisResponse(BaseModel):
    id: int
    contract: ContractResponse
    analysis: ContractAnalysisResult
    retrieved_context: list[RetrievedClause]
    guardrail_result: GuardrailResult
    model_metadata: ModelMetadata
    created_at: datetime


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)


class AskResponse(BaseModel):
    answer: str
    citations: list[str]
    retrieved_context: list[RetrievedClause]
    model_metadata: ModelMetadata
    guardrail_result: GuardrailResult


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)


class RetrieveResponse(BaseModel):
    query: str
    results: list[RetrievedClause]

