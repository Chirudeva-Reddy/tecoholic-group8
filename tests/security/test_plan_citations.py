"""Checks that the plan never returns unsupported citation syntax."""

from types import SimpleNamespace

from supplychain_copilot.agent import respond, workflow
from supplychain_copilot.rag.documents import DocumentChunk


def test_plan_retries_invalid_citation_with_same_evidence(monkeypatch):
    monkeypatch.setattr(
        workflow,
        "load_document_chunks",
        lambda: [DocumentChunk("policy.pdf", 2, "Shipment delay requires review.")],
    )
    answers = iter(
        ["Check the shipment [policy.pdf, pp. 2-3].", "Review it [policy.pdf, p. 2]."]
    )
    requests = []

    def generate(*, instructions, input_text, max_output_tokens):
        requests.append((instructions, input_text))
        return SimpleNamespace(status="completed", output_text=next(answers))

    monkeypatch.setattr(respond, "generate_foundry_response", generate)
    answer = respond.answer_disruption(
        question="shipment delay", product="PRD-001", arrival_delay_days=1
    )
    assert "[policy.pdf, p. 2]" in answer
    assert len(requests) == 2
    assert requests[0][1] == requests[1][1]


def test_no_screened_evidence_produces_no_model_call(monkeypatch):
    monkeypatch.setattr(workflow, "load_document_chunks", lambda: [])

    def generate(*, instructions, input_text, max_output_tokens):
        raise AssertionError("The model must not be called without evidence")

    monkeypatch.setattr(respond, "generate_foundry_response", generate)
    answer = respond.answer_disruption(
        question="shipment delay", product="PRD-001", arrival_delay_days=1
    )
    assert "No screened evidence" in answer
