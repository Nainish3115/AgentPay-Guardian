import hashlib
import math
import re
from dataclasses import dataclass
from typing import Iterable

from app.domain.models import Evidence


TOKEN_RE = re.compile(r"[a-zA-Z0-9_₹]+")


@dataclass(frozen=True)
class PolicyChunk:
    id: str
    organization_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    section: str
    text: str
    metadata: dict[str, str]
    vector: dict[str, float]


class LocalHashEmbeddingProvider:
    def tokenize(self, text: str) -> list[str]:
        return [token.lower() for token in TOKEN_RE.findall(text)]

    def sparse_embed(self, text: str) -> dict[str, float]:
        counts: dict[str, float] = {}
        for token in self.tokenize(text):
            counts[token] = counts.get(token, 0.0) + 1.0
        norm = math.sqrt(sum(value * value for value in counts.values())) or 1.0
        return {key: value / norm for key, value in counts.items()}

    def embed(self, text: str) -> list[float]:
        sparse = self.sparse_embed(text)
        buckets = [0.0] * 64
        for token, value in sparse.items():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            buckets[digest[0] % len(buckets)] += value
        norm = math.sqrt(sum(value * value for value in buckets)) or 1.0
        return [value / norm for value in buckets]


class PolicyRAGService:
    def __init__(self, embedding_provider: LocalHashEmbeddingProvider | None = None) -> None:
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
        self._chunks: list[PolicyChunk] = []

    def ingest_markdown(
        self,
        organization_id: str,
        policy_id: str,
        policy_name: str,
        policy_version: str,
        content: str,
    ) -> list[PolicyChunk]:
        chunks = []
        for index, (section, text) in enumerate(self._split_sections(content)):
            chunk_id = hashlib.sha256(
                f"{organization_id}:{policy_id}:{policy_version}:{section}:{text}".encode("utf-8")
            ).hexdigest()[:24]
            chunk = PolicyChunk(
                id=chunk_id,
                organization_id=organization_id,
                policy_id=policy_id,
                policy_name=policy_name,
                policy_version=policy_version,
                section=section or f"chunk-{index + 1}",
                text=text,
                metadata={"document_type": "policy", "section": section or f"chunk-{index + 1}"},
                vector=self.embedding_provider.sparse_embed(text),
            )
            chunks.append(chunk)
        self._chunks = [chunk for chunk in self._chunks if not (
            chunk.organization_id == organization_id
            and chunk.policy_id == policy_id
            and chunk.policy_version == policy_version
        )] + chunks
        return chunks

    def retrieve(self, organization_id: str, query: str, top_k: int = 5) -> list[Evidence]:
        query_vector = self.embedding_provider.sparse_embed(query)
        ranked = []
        for chunk in self._chunks:
            if chunk.organization_id != organization_id:
                continue
            score = self._cosine(query_vector, chunk.vector)
            if score > 0:
                ranked.append((score, chunk))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [
            Evidence(
                evidence_type="policy_chunk",
                source_id=chunk.id,
                source_text=chunk.text,
                relevance_score=min(score, 1.0),
                metadata={
                    "policy_id": chunk.policy_id,
                    "policy": chunk.policy_name,
                    "version": chunk.policy_version,
                    "section": chunk.section,
                    **chunk.metadata,
                },
            )
            for score, chunk in ranked[:top_k]
        ]

    def _split_sections(self, content: str) -> Iterable[tuple[str, str]]:
        current_section = "Introduction"
        lines: list[str] = []
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if line.startswith("#"):
                if lines:
                    yield current_section, "\n".join(lines).strip()
                    lines = []
                current_section = line.lstrip("#").strip() or current_section
            elif line:
                lines.append(line)
        if lines:
            yield current_section, "\n".join(lines).strip()

    def _cosine(self, left: dict[str, float], right: dict[str, float]) -> float:
        if len(left) > len(right):
            left, right = right, left
        return sum(value * right.get(token, 0.0) for token, value in left.items())


rag_service = PolicyRAGService()

