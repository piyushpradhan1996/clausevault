from __future__ import annotations

import json

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, init_db
from app.models import Contract, ContractAnalysis
from app.schemas import (
    AnalysisResponse,
    AskRequest,
    AskResponse,
    ContractAnalysisResult,
    ContractCreate,
    ContractResponse,
    GuardrailResult,
    ModelMetadata,
    RetrieveRequest,
    RetrieveResponse,
)
from app.services.contract_provider import get_contract_provider
from app.services.contract_service import ContractService
from app.services.export_service import render_markdown, render_pdf
from app.services.guardrail_service import GuardrailService
from app.services.prompt_loader import load_prompt
from app.services.retrieval_service import RetrievalService

settings = get_settings()

app = FastAPI(
    title="ClauseVault",
    description="Contract obligation tracker with RAG-grounded clause retrieval and exports.",
    version="0.1.0",
    contact={"name": "piyushpradhan1996", "url": "https://github.com/piyushpradhan1996"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def _metadata(provider: str, context_count: int) -> ModelMetadata:
    return ModelMetadata(
        provider=provider,
        prompt_version=settings.prompt_version,
        used_rag=context_count > 0,
        retrieved_context_count=context_count,
    )


def _analysis_response(db_analysis: ContractAnalysis, db: Session) -> AnalysisResponse:
    contract = db_analysis.contract
    analysis = ContractAnalysisResult.model_validate_json(db_analysis.analysis_json)
    metadata = ModelMetadata.model_validate_json(db_analysis.model_metadata_json)
    guardrail = GuardrailResult.model_validate_json(db_analysis.guardrail_json)
    retrieved = RetrievalService(db).retrieve(contract.id, contract.title + " " + analysis.executive_summary, metadata.retrieved_context_count)
    return AnalysisResponse(
        id=db_analysis.id,
        contract=ContractService.to_response(contract),
        analysis=analysis,
        retrieved_context=retrieved,
        guardrail_result=guardrail,
        model_metadata=metadata,
        created_at=db_analysis.created_at,
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "provider": get_contract_provider().provider_name}


@app.post("/api/contracts", response_model=AnalysisResponse)
def create_contract(payload: ContractCreate, db: Session = Depends(get_db)) -> AnalysisResponse:
    contract = ContractService(db).create(payload)
    return analyze_contract(contract.id, db)


@app.get("/api/contracts", response_model=list[ContractResponse])
def list_contracts(db: Session = Depends(get_db)) -> list[ContractResponse]:
    contracts = db.query(Contract).order_by(Contract.created_at.desc()).all()
    return [ContractService.to_response(contract) for contract in contracts]


@app.get("/api/contracts/{contract_id}", response_model=AnalysisResponse)
def get_contract(contract_id: int, db: Session = Depends(get_db)) -> AnalysisResponse:
    contract = db.get(Contract, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    analysis = (
        db.query(ContractAnalysis)
        .filter(ContractAnalysis.contract_id == contract_id)
        .order_by(ContractAnalysis.created_at.desc())
        .first()
    )
    if not analysis:
        return analyze_contract(contract_id, db)
    return _analysis_response(analysis, db)


@app.post("/api/contracts/{contract_id}/analyze", response_model=AnalysisResponse)
def analyze_contract(contract_id: int, db: Session = Depends(get_db)) -> AnalysisResponse:
    contract = db.get(Contract, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")

    query = " ".join(
        [
            contract.title,
            "payment invoice deliverable renewal termination confidentiality risk obligation notice deadline",
            contract.content[:1200],
        ]
    )
    retrieved = RetrievalService(db).retrieve(contract.id, query, settings.rag_top_k)
    provider = get_contract_provider()
    analysis = provider.analyze_contract(contract, retrieved, load_prompt("contract_analysis_v1.txt"))
    guardrail = GuardrailService().validate_analysis(analysis, [chunk.citation for chunk in retrieved])
    metadata = _metadata(provider.provider_name, len(retrieved))
    db_analysis = ContractAnalysis(
        contract_id=contract.id,
        analysis_json=analysis.model_dump_json(),
        guardrail_json=guardrail.model_dump_json(),
        model_metadata_json=metadata.model_dump_json(),
    )
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    return AnalysisResponse(
        id=db_analysis.id,
        contract=ContractService.to_response(contract),
        analysis=analysis,
        retrieved_context=retrieved,
        guardrail_result=guardrail,
        model_metadata=metadata,
        created_at=db_analysis.created_at,
    )


@app.post("/api/contracts/{contract_id}/retrieve", response_model=RetrieveResponse)
def retrieve_clauses(contract_id: int, payload: RetrieveRequest, db: Session = Depends(get_db)) -> RetrieveResponse:
    if not db.get(Contract, contract_id):
        raise HTTPException(status_code=404, detail="Contract not found")
    return RetrieveResponse(
        query=payload.query,
        results=RetrievalService(db).retrieve(contract_id, payload.query, payload.top_k),
    )


@app.post("/api/contracts/{contract_id}/ask", response_model=AskResponse)
def ask_contract(contract_id: int, payload: AskRequest, db: Session = Depends(get_db)) -> AskResponse:
    contract = db.get(Contract, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    retrieved = RetrievalService(db).retrieve(contract.id, payload.question, payload.top_k)
    provider = get_contract_provider()
    answer = provider.answer_question(contract, payload.question, retrieved, load_prompt("contract_qa_v1.txt"))
    citations = [chunk.citation for chunk in retrieved if chunk.citation in answer] or ([retrieved[0].citation] if retrieved else [])
    guardrail = GuardrailService().validate_answer(answer, citations, bool(retrieved))
    return AskResponse(
        answer=answer,
        citations=citations,
        retrieved_context=retrieved,
        model_metadata=_metadata(provider.provider_name, len(retrieved)),
        guardrail_result=guardrail,
    )


@app.get("/api/contracts/{contract_id}/export.md", response_class=PlainTextResponse)
def export_markdown(contract_id: int, db: Session = Depends(get_db)) -> str:
    return render_markdown(get_contract(contract_id, db))


@app.get("/api/contracts/{contract_id}/export.pdf")
def export_pdf(contract_id: int, db: Session = Depends(get_db)) -> Response:
    pdf = render_pdf(get_contract(contract_id, db))
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=clausevault-contract-{contract_id}.pdf"},
    )

