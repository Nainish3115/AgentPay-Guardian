from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.services.rag import PolicyChunk, PolicyRAGService


@dataclass(frozen=True)
class PolicyIngestionInput:
    organization_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    document_id: str | None
    filename: str
    content: bytes
    effective_from: datetime | None = None
    effective_until: datetime | None = None
    access_scope: str = "organization"


class PolicyIngestionService:
    def __init__(self, rag: PolicyRAGService) -> None:
        self.rag = rag

    def ingest(self, request: PolicyIngestionInput) -> list[PolicyChunk]:
        text = self.extract_text(request.filename, request.content)
        cleaned = self.clean_text(text)
        return self.rag.ingest_markdown(
            organization_id=request.organization_id,
            policy_id=request.policy_id,
            policy_name=request.policy_name,
            policy_version=request.policy_version,
            document_id=request.document_id,
            content=cleaned,
            effective_from=request.effective_from,
            effective_until=request.effective_until,
            access_scope=request.access_scope,
        )

    def extract_text(self, filename: str, content: bytes) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix in {".md", ".markdown", ".txt"}:
            return content.decode("utf-8")
        if suffix == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError as exc:
                raise RuntimeError("PDF ingestion requires optional dependency pypdf.") from exc
            import io

            reader = PdfReader(io.BytesIO(content))
            return "\n\n".join(page.extract_text() or "" for page in reader.pages)
        raise ValueError(f"Unsupported policy document type: {suffix or 'unknown'}")

    def clean_text(self, text: str) -> str:
        lines = [" ".join(line.strip().split()) for line in text.replace("\r\n", "\n").split("\n")]
        return "\n".join(line for line in lines if line)
