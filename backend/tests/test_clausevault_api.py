from __future__ import annotations

from app.schemas import ContractAnalysisResult
from app.services.contract_provider import get_contract_provider
from app.services.guardrail_service import GuardrailService


def test_create_contract_returns_analysis(client, sample_contract):
    response = client.post("/api/contracts", json=sample_contract)

    assert response.status_code == 200
    payload = response.json()
    assert payload["contract"]["chunk_count"] >= 1
    assert payload["analysis"]["obligations"]
    assert payload["analysis"]["payment_terms"]
    assert payload["analysis"]["renewal_terms"]
    assert payload["guardrail_result"]["passed"] is True
    assert payload["model_metadata"]["provider"] == "mock"


def test_missing_required_contract_content_returns_validation_error(client):
    response = client.post("/api/contracts", json={"title": "Bad", "content": "short"})

    assert response.status_code == 422


def test_retrieve_returns_grounded_clauses(client, sample_contract):
    created = client.post("/api/contracts", json=sample_contract).json()
    contract_id = created["contract"]["id"]
    response = client.post(f"/api/contracts/{contract_id}/retrieve", json={"query": "payment invoice due", "top_k": 3})

    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert "Payment" in results[0]["section"] or "payment" in results[0]["text"].lower()
    assert results[0]["citation"].startswith("[")


def test_contract_qa_returns_answer_with_citations(client, sample_contract):
    created = client.post("/api/contracts", json=sample_contract).json()
    contract_id = created["contract"]["id"]
    response = client.post(f"/api/contracts/{contract_id}/ask", json={"question": "When is payment due?", "top_k": 5})

    assert response.status_code == 200
    payload = response.json()
    assert "15 days" in payload["answer"] or "invoice" in payload["answer"].lower()
    assert payload["citations"]
    assert payload["guardrail_result"]["passed"] is True


def test_markdown_and_pdf_exports(client, sample_contract):
    created = client.post("/api/contracts", json=sample_contract).json()
    contract_id = created["contract"]["id"]

    markdown = client.get(f"/api/contracts/{contract_id}/export.md")
    pdf = client.get(f"/api/contracts/{contract_id}/export.pdf")

    assert markdown.status_code == 200
    assert "# ClauseVault Summary" in markdown.text
    assert "Payment Terms" in markdown.text
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_history_lists_saved_contracts(client, sample_contract):
    client.post("/api/contracts", json=sample_contract)
    response = client.get("/api/contracts")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_mock_provider_is_default():
    assert get_contract_provider().provider_name == "mock"


def test_guardrail_detects_missing_obligations():
    analysis = ContractAnalysisResult(
        contract_id=1,
        title="Empty analysis",
        executive_summary="No analysis.",
        obligations=[],
        payment_terms=[],
        renewal_terms=[],
        risks=[],
        key_dates=[],
        follow_up_questions=[],
        citations=[],
    )

    result = GuardrailService().validate_analysis(analysis, [])

    assert result.passed is False
    assert "Analysis must include at least one obligation." in result.errors

