from __future__ import annotations

from app.schemas import AskResponse, ContractAnalysisResult, GuardrailResult


class GuardrailService:
    def validate_analysis(self, analysis: ContractAnalysisResult, allowed_citations: list[str]) -> GuardrailResult:
        warnings: list[str] = []
        errors: list[str] = []

        if not analysis.obligations:
            errors.append("Analysis must include at least one obligation.")
        if not analysis.citations:
            errors.append("Analysis must include source citations.")
        if not analysis.follow_up_questions:
            warnings.append("Follow-up questions are useful for unresolved contract ambiguity.")

        allowed = set(allowed_citations)
        used = set(analysis.citations)
        for item in [*analysis.obligations, *analysis.payment_terms, *analysis.renewal_terms, *analysis.risks]:
            used.add(item.citation)
        unsupported = sorted(citation for citation in used if allowed and citation not in allowed)
        if unsupported:
            warnings.append(f"Unsupported citation labels found: {', '.join(unsupported)}")

        titles = [item.title.lower() for item in analysis.obligations]
        if len(titles) != len(set(titles)):
            warnings.append("Duplicate obligation titles detected.")

        return GuardrailResult(passed=not errors, warnings=warnings, errors=errors)

    def validate_answer(self, answer: str, citations: list[str], has_context: bool) -> GuardrailResult:
        errors: list[str] = []
        warnings: list[str] = []
        if has_context and not citations:
            errors.append("Grounded answers must include citations.")
        if not has_context and "could not find enough information" not in answer.lower():
            errors.append("Answer must refuse when no supporting context is retrieved.")
        if len(answer.strip()) < 20:
            warnings.append("Answer is very short and may not be useful.")
        return GuardrailResult(passed=not errors, warnings=warnings, errors=errors)

