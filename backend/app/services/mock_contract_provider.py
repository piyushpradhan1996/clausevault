from __future__ import annotations

import re

from app.models import Contract
from app.schemas import ContractAnalysisResult, Obligation, PaymentTerm, RenewalTerm, RetrievedClause, RiskItem
from app.services.contract_provider import BaseContractProvider


class MockContractProvider(BaseContractProvider):
    provider_name = "mock"

    def analyze_contract(self, contract: Contract, retrieved_context: list[RetrievedClause], prompt: str) -> ContractAnalysisResult:
        chunks = retrieved_context or []
        text = " ".join(chunk.text for chunk in chunks) or contract.content
        sentences = self._sentences(text)
        citations = [chunk.citation for chunk in chunks[:6]] or ["[Contract, source text]"]

        obligations = self._obligations(sentences, chunks, citations)
        payment_terms = self._payment_terms(sentences, chunks, citations)
        renewal_terms = self._renewal_terms(sentences, chunks, citations)
        risks = self._risks(sentences, chunks, citations)
        key_dates = sorted(set(re.findall(r"\b(?:\d{1,2}\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}|\b\d{1,2}/\d{1,2}/\d{2,4}\b|within\s+\d+\s+days|at least\s+\d+\s+days", text, flags=re.I)))

        return ContractAnalysisResult(
            contract_id=contract.id,
            title=contract.title,
            executive_summary=(
                f"{contract.title} contains {len(obligations)} tracked obligations, "
                f"{len(payment_terms)} payment-related terms, {len(renewal_terms)} renewal/termination terms, "
                f"and {len(risks)} practical risk flags for review."
            ),
            obligations=obligations,
            payment_terms=payment_terms,
            renewal_terms=renewal_terms,
            risks=risks,
            key_dates=key_dates[:8],
            follow_up_questions=[
                "Is the payment due date tied to invoice receipt, milestone acceptance, or delivery date?",
                "Does the contract define late payment consequences clearly?",
                "Who owns renewal notice tracking before the contract term ends?",
                "Are deliverables and acceptance criteria specific enough to avoid disputes?",
            ],
            citations=citations,
        )

    def answer_question(self, contract: Contract, question: str, retrieved_context: list[RetrievedClause], prompt: str) -> str:
        if not retrieved_context:
            return "I could not find enough information in the uploaded contract to answer this."

        question_terms = set(question.lower().split())
        relevant_lines: list[str] = []
        for chunk in retrieved_context:
            for sentence in self._sentences(chunk.text):
                lower = sentence.lower()
                if any(term in lower for term in question_terms if len(term) > 3):
                    relevant_lines.append(f"{sentence} {chunk.citation}")
            if relevant_lines:
                break

        if not relevant_lines:
            first = retrieved_context[0]
            return f"The closest matching clause says: {first.text[:450]} {first.citation}"
        return " ".join(relevant_lines[:3])

    def _sentences(self, text: str) -> list[str]:
        normalized = re.sub(r"\s+", " ", text).strip()
        return [item.strip() for item in re.split(r"(?<=[.;!?])\s+", normalized) if len(item.strip()) > 20]

    def _citation_for(self, sentence: str, chunks: list[RetrievedClause], citations: list[str]) -> str:
        sentence_terms = set(re.findall(r"[a-zA-Z0-9_/-]+", sentence.lower()))
        best: tuple[int, str] = (0, citations[0])
        for chunk in chunks:
            overlap = len(sentence_terms & set(re.findall(r"[a-zA-Z0-9_/-]+", chunk.text.lower())))
            if overlap > best[0]:
                best = (overlap, chunk.citation)
        return best[1]

    def _obligations(self, sentences: list[str], chunks: list[RetrievedClause], citations: list[str]) -> list[Obligation]:
        signals = ["shall", "must", "agrees to", "responsible for", "deliver", "provide", "pay", "invoice", "maintain", "confidential"]
        obligations: list[Obligation] = []
        for sentence in sentences:
            lower = sentence.lower()
            if not any(signal in lower for signal in signals):
                continue
            obligation_type = "other"
            if any(term in lower for term in ["pay", "invoice", "fee", "payment"]):
                obligation_type = "payment"
            elif any(term in lower for term in ["deliver", "milestone", "acceptance", "provide"]):
                obligation_type = "deliverable"
            elif "confidential" in lower:
                obligation_type = "confidentiality"
            elif any(term in lower for term in ["renew", "term"]):
                obligation_type = "renewal"
            elif any(term in lower for term in ["terminate", "cancellation", "cancel"]):
                obligation_type = "termination"
            due = self._due_date(sentence)
            obligations.append(
                Obligation(
                    id=f"OBL-{len(obligations) + 1:03d}",
                    type=obligation_type,
                    title=self._title(sentence),
                    responsible_party=self._party(sentence),
                    due_date=due,
                    description=sentence,
                    risk_level="medium" if obligation_type in {"payment", "termination", "confidentiality"} else "low",
                    citation=self._citation_for(sentence, chunks, citations),
                )
            )
            if len(obligations) >= 8:
                break
        return obligations or [
            Obligation(
                id="OBL-001",
                type="other",
                title="Review general contractual obligations",
                responsible_party="parties",
                description="The contract text should be reviewed for party obligations and acceptance criteria.",
                risk_level="medium",
                citation=citations[0],
            )
        ]

    def _payment_terms(self, sentences: list[str], chunks: list[RetrievedClause], citations: list[str]) -> list[PaymentTerm]:
        terms: list[PaymentTerm] = []
        for sentence in sentences:
            lower = sentence.lower()
            if not any(term in lower for term in ["payment", "pay", "invoice", "fee", "compensation", "rate", "amount"]):
                continue
            amount = self._amount(sentence)
            terms.append(
                PaymentTerm(
                    title=self._title(sentence),
                    amount_or_rate=amount,
                    due_date=self._due_date(sentence),
                    invoice_trigger="invoice receipt" if "invoice" in lower else "contract milestone or agreed delivery",
                    citation=self._citation_for(sentence, chunks, citations),
                )
            )
            if len(terms) >= 4:
                break
        return terms

    def _renewal_terms(self, sentences: list[str], chunks: list[RetrievedClause], citations: list[str]) -> list[RenewalTerm]:
        terms: list[RenewalTerm] = []
        for sentence in sentences:
            lower = sentence.lower()
            if not any(term in lower for term in ["renew", "termination", "terminate", "notice", "expiration", "cancel"]):
                continue
            notice = self._due_date(sentence)
            terms.append(
                RenewalTerm(
                    title=self._title(sentence),
                    notice_period=notice,
                    renewal_behavior=sentence,
                    citation=self._citation_for(sentence, chunks, citations),
                )
            )
            if len(terms) >= 4:
                break
        return terms

    def _risks(self, sentences: list[str], chunks: list[RetrievedClause], citations: list[str]) -> list[RiskItem]:
        risks: list[RiskItem] = []
        risk_terms = ["late", "penalty", "terminate", "liability", "indemn", "confidential", "non-refundable", "breach", "dispute", "sole discretion"]
        for sentence in sentences:
            lower = sentence.lower()
            if not any(term in lower for term in risk_terms):
                continue
            severity = "high" if any(term in lower for term in ["liability", "indemn", "breach", "terminate"]) else "medium"
            risks.append(
                RiskItem(
                    title=self._title(sentence),
                    severity=severity,
                    why_it_matters=sentence,
                    suggested_action="Review this clause with the responsible party and clarify ambiguous terms before signing.",
                    citation=self._citation_for(sentence, chunks, citations),
                )
            )
            if len(risks) >= 5:
                break
        return risks

    def _title(self, sentence: str) -> str:
        clean = re.sub(r"\s+", " ", sentence).strip()
        return clean[:90].rstrip(" ,.;") + ("..." if len(clean) > 90 else "")

    def _party(self, sentence: str) -> str:
        lower = sentence.lower()
        if "client" in lower:
            return "client"
        if "contractor" in lower or "freelancer" in lower or "consultant" in lower:
            return "freelancer"
        return "parties"

    def _amount(self, sentence: str) -> str:
        match = re.search(r"(\$|USD|NPR|Rs\.?|EUR|GBP)\s?[\d,]+(?:\.\d+)?|[\d,]+(?:\.\d+)?\s?(?:USD|NPR|EUR|GBP)", sentence, flags=re.I)
        return match.group(0) if match else "not specified"

    def _due_date(self, sentence: str) -> str:
        patterns = [
            r"within\s+\d+\s+(?:business\s+)?days",
            r"at least\s+\d+\s+days",
            r"\d+\s+days'\s+notice",
            r"by\s+[A-Z][a-z]+\s+\d{1,2},?\s+\d{4}",
            r"on or before\s+[A-Z][a-z]+\s+\d{1,2},?\s+\d{4}",
            r"monthly|quarterly|annually|upon receipt|upon acceptance",
        ]
        for pattern in patterns:
            match = re.search(pattern, sentence, flags=re.I)
            if match:
                return match.group(0)
        return "not specified"

