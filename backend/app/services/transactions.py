from app.domain.models import EvaluationResponse, TransactionRequest


class InMemoryTransactionStore:
    def __init__(self) -> None:
        self._records: dict[str, tuple[TransactionRequest, EvaluationResponse]] = {}

    def save(self, request: TransactionRequest, decision: EvaluationResponse) -> None:
        self._records[request.request_id] = (request, decision)

    def get(self, organization_id: str, request_id: str) -> tuple[TransactionRequest, EvaluationResponse] | None:
        record = self._records.get(request_id)
        if record is None:
            return None
        request, decision = record
        if request.organization_id != organization_id:
            return None
        return request, decision

    def list_for_org(self, organization_id: str) -> list[tuple[TransactionRequest, EvaluationResponse]]:
        return [
            (request, decision)
            for request, decision in self._records.values()
            if request.organization_id == organization_id
        ]


transaction_store = InMemoryTransactionStore()
