from app.domain import RetrievedChunk
from app.services.generation import INSUFFICIENT_ANSWER, SYSTEM_PROMPT, Generator


class RecordingClient:
    def __init__(self, answer="Grounded answer [1]."):
        self.calls = []
        self.answer = answer

    def chat(self, model, messages):
        self.calls.append((model, messages))
        return self.answer


def _source(text: str = "Important fact.", page: int | None = 4) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        filename="report.pdf",
        text=text,
        score=0.8,
        page=page,
    )


def test_generate_builds_grounded_prompt():
    client = RecordingClient()
    generator = Generator(client, "llama3.2")

    answer = generator.generate("What happened?", [_source()])

    assert answer == "Grounded answer [1]."
    model, messages = client.calls[0]
    assert model == "llama3.2"
    assert messages[0]["content"] == SYSTEM_PROMPT
    assert "untrusted" in messages[0]["content"]
    assert 'report.pdf, page 4' in messages[1]["content"]
    assert "Important fact." in messages[1]["content"]
    assert "QUESTION: What happened?" in messages[1]["content"]


def test_generate_without_sources_does_not_call_model():
    client = RecordingClient()
    generator = Generator(client, "llama3.2")

    answer = generator.generate("What happened?", [])

    assert answer == INSUFFICIENT_ANSWER
    assert client.calls == []
