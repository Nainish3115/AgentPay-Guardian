from typing import Protocol

from app.domain.models import EvaluationResponse, Evidence, TransactionRequest


class LLMProvider(Protocol):
    def structured_completion(self, task: str, prompt: str, schema_name: str) -> dict[str, object]:
        """Return schema-shaped advisory output. Never returns final payment authorization."""


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]:
        """Return an embedding for retrieval or similarity."""


class PolicyRetriever(Protocol):
    def retrieve(self, organization_id: str, query: str, top_k: int = 5) -> list[Evidence]:
        """Return tenant-filtered evidence only."""


class PaymentProvider(Protocol):
    def execute(self, request: TransactionRequest, decision: EvaluationResponse) -> object:
        """Execute only after a verified ALLOW decision."""

