import hashlib
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.domain.models import Evidence


TOKEN_RE = re.compile(r"[a-zA-Z0-9_₹]+")


@dataclass(frozen=True)
class PolicyChunk:
    id: str
    organization_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    document_id: str
    section: str
    text: str
    effective_from: datetime | None
    effective_until: datetime | None
    access_scope: str
    metadata: dict[str, str | float | int | None]
    vector: dict[str, float]
    dense_vector: list[float]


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

    def cosine(self, left: dict[str, float], right: dict[str, float]) -> float:
        if len(left) > len(right):
            left, right = right, left
        return sum(value * right.get(token, 0.0) for token, value in left.items())


class PolicyChunkStore:
    def upsert_chunks(self, chunks: list[PolicyChunk]) -> None:
        raise NotImplementedError

    def retrieve(
        self,
        organization_id: str,
        query_vector: dict[str, float],
        dense_query_vector: list[float],
        top_k: int,
        as_of: datetime | None = None,
    ) -> list[tuple[float, PolicyChunk]]:
        raise NotImplementedError


class InMemoryPolicyChunkStore(PolicyChunkStore):
    def __init__(self, embedding_provider: LocalHashEmbeddingProvider) -> None:
        self.embedding_provider = embedding_provider
        self._chunks: list[PolicyChunk] = []

    def upsert_chunks(self, chunks: list[PolicyChunk]) -> None:
        replacement_keys = {
            (chunk.organization_id, chunk.policy_id, chunk.policy_version, chunk.document_id)
            for chunk in chunks
        }
        self._chunks = [
            chunk
            for chunk in self._chunks
            if (chunk.organization_id, chunk.policy_id, chunk.policy_version, chunk.document_id)
            not in replacement_keys
        ] + chunks

    def retrieve(
        self,
        organization_id: str,
        query_vector: dict[str, float],
        dense_query_vector: list[float],
        top_k: int,
        as_of: datetime | None = None,
    ) -> list[tuple[float, PolicyChunk]]:
        as_of = as_of or datetime.now(UTC)
        ranked = []
        for chunk in self._chunks:
            if chunk.organization_id != organization_id:
                continue
            if chunk.effective_from and chunk.effective_from > as_of:
                continue
            if chunk.effective_until and chunk.effective_until <= as_of:
                continue
            score = self.embedding_provider.cosine(query_vector, chunk.vector)
            if score > 0:
                ranked.append((score, chunk))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return ranked[:top_k]


class PostgresPolicyChunkStore(PolicyChunkStore):
    def __init__(self, database_url: str, embedding_provider: LocalHashEmbeddingProvider) -> None:
        self.engine: Engine = create_engine(database_url, pool_pre_ping=True)
        self.embedding_provider = embedding_provider
        self.ensure_schema()

    def ensure_schema(self) -> None:
        ddl = """
        CREATE EXTENSION IF NOT EXISTS vector;
        CREATE TABLE IF NOT EXISTS policy_chunks (
          id TEXT PRIMARY KEY,
          organization_id TEXT NOT NULL,
          policy_id TEXT NOT NULL,
          policy_name TEXT NOT NULL,
          policy_version TEXT NOT NULL,
          document_id TEXT NOT NULL,
          section TEXT NOT NULL,
          chunk_text TEXT NOT NULL,
          embedding vector(64),
          sparse_embedding JSONB NOT NULL DEFAULT '{}',
          metadata JSONB NOT NULL DEFAULT '{}',
          effective_from TIMESTAMPTZ,
          effective_until TIMESTAMPTZ,
          access_scope TEXT NOT NULL DEFAULT 'organization',
          created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX IF NOT EXISTS idx_policy_chunks_tenant_effective
          ON policy_chunks (organization_id, policy_id, policy_version, effective_from, effective_until);
        CREATE INDEX IF NOT EXISTS idx_policy_chunks_metadata ON policy_chunks USING gin (metadata);
        CREATE INDEX IF NOT EXISTS idx_policy_chunks_embedding
          ON policy_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 32);
        """
        with self.engine.begin() as connection:
            for statement in [item.strip() for item in ddl.split(";") if item.strip()]:
                connection.execute(text(statement))

    def upsert_chunks(self, chunks: list[PolicyChunk]) -> None:
        sql = text(
            """
            INSERT INTO policy_chunks (
              id, organization_id, policy_id, policy_name, policy_version, document_id,
              section, chunk_text, embedding, sparse_embedding, metadata, effective_from,
              effective_until, access_scope
            )
            VALUES (
              :id, :organization_id, :policy_id, :policy_name, :policy_version, :document_id,
              :section, :chunk_text, CAST(:embedding AS vector), CAST(:sparse_embedding AS jsonb),
              CAST(:metadata AS jsonb), :effective_from, :effective_until, :access_scope
            )
            ON CONFLICT (id) DO UPDATE SET
              chunk_text = EXCLUDED.chunk_text,
              embedding = EXCLUDED.embedding,
              sparse_embedding = EXCLUDED.sparse_embedding,
              metadata = EXCLUDED.metadata,
              effective_from = EXCLUDED.effective_from,
              effective_until = EXCLUDED.effective_until,
              access_scope = EXCLUDED.access_scope
            """
        )
        with self.engine.begin() as connection:
            for chunk in chunks:
                connection.execute(
                    sql,
                    {
                        "id": chunk.id,
                        "organization_id": chunk.organization_id,
                        "policy_id": chunk.policy_id,
                        "policy_name": chunk.policy_name,
                        "policy_version": chunk.policy_version,
                        "document_id": chunk.document_id,
                        "section": chunk.section,
                        "chunk_text": chunk.text,
                        "embedding": _pgvector_literal(chunk.dense_vector),
                        "sparse_embedding": _json_literal(chunk.vector),
                        "metadata": _json_literal(chunk.metadata),
                        "effective_from": chunk.effective_from,
                        "effective_until": chunk.effective_until,
                        "access_scope": chunk.access_scope,
                    },
                )

    def retrieve(
        self,
        organization_id: str,
        query_vector: dict[str, float],
        dense_query_vector: list[float],
        top_k: int,
        as_of: datetime | None = None,
    ) -> list[tuple[float, PolicyChunk]]:
        as_of = as_of or datetime.now(UTC)
        sql = text(
            """
            SELECT id, organization_id, policy_id, policy_name, policy_version, document_id,
                   section, chunk_text, sparse_embedding, metadata, effective_from,
                   effective_until, access_scope,
                   1 - (embedding <=> CAST(:query_embedding AS vector)) AS score
            FROM policy_chunks
            WHERE organization_id = :organization_id
              AND (effective_from IS NULL OR effective_from <= :as_of)
              AND (effective_until IS NULL OR effective_until > :as_of)
            ORDER BY embedding <=> CAST(:query_embedding AS vector)
            LIMIT :top_k
            """
        )
        rows = []
        with self.engine.begin() as connection:
            rows = connection.execute(
                sql,
                {
                    "organization_id": organization_id,
                    "query_embedding": _pgvector_literal(dense_query_vector),
                    "as_of": as_of,
                    "top_k": top_k,
                },
            ).mappings().all()
        return [
            (
                float(row["score"] or 0),
                PolicyChunk(
                    id=row["id"],
                    organization_id=row["organization_id"],
                    policy_id=row["policy_id"],
                    policy_name=row["policy_name"],
                    policy_version=row["policy_version"],
                    document_id=row["document_id"],
                    section=row["section"],
                    text=row["chunk_text"],
                    effective_from=row["effective_from"],
                    effective_until=row["effective_until"],
                    access_scope=row["access_scope"],
                    metadata=dict(row["metadata"] or {}),
                    vector=dict(row["sparse_embedding"] or {}),
                    dense_vector=[],
                ),
            )
            for row in rows
        ]


class PolicyRAGService:
    def __init__(
        self,
        embedding_provider: LocalHashEmbeddingProvider | None = None,
        store: PolicyChunkStore | None = None,
        database_url: str | None = None,
    ) -> None:
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
        if store is not None:
            self.store = store
        elif database_url and database_url.startswith("postgres"):
            self.store = PostgresPolicyChunkStore(database_url, self.embedding_provider)
        else:
            self.store = InMemoryPolicyChunkStore(self.embedding_provider)

    def ingest_markdown(
        self,
        organization_id: str,
        policy_id: str,
        policy_name: str,
        policy_version: str,
        content: str,
        document_id: str | None = None,
        effective_from: datetime | None = None,
        effective_until: datetime | None = None,
        access_scope: str = "organization",
    ) -> list[PolicyChunk]:
        document_id = document_id or str(uuid4())
        chunks = []
        for index, (section, text) in enumerate(self._split_sections(content)):
            chunk_id = hashlib.sha256(
                f"{organization_id}:{policy_id}:{policy_version}:{document_id}:{section}:{text}".encode("utf-8")
            ).hexdigest()[:24]
            chunk = PolicyChunk(
                id=chunk_id,
                organization_id=organization_id,
                policy_id=policy_id,
                policy_name=policy_name,
                policy_version=policy_version,
                document_id=document_id,
                section=section or f"chunk-{index + 1}",
                text=text,
                effective_from=effective_from,
                effective_until=effective_until,
                access_scope=access_scope,
                metadata={
                    "document_type": "policy",
                    "section": section or f"chunk-{index + 1}",
                    "effective_from": effective_from.isoformat() if effective_from else None,
                    "effective_until": effective_until.isoformat() if effective_until else None,
                    "access_scope": access_scope,
                },
                vector=self.embedding_provider.sparse_embed(text),
                dense_vector=self.embedding_provider.embed(text),
            )
            chunks.append(chunk)
        self.store.upsert_chunks(chunks)
        return chunks

    def retrieve(
        self,
        organization_id: str,
        query: str,
        top_k: int = 5,
        as_of: datetime | None = None,
    ) -> list[Evidence]:
        query_vector = self.embedding_provider.sparse_embed(query)
        dense_query_vector = self.embedding_provider.embed(query)
        ranked = self.store.retrieve(organization_id, query_vector, dense_query_vector, top_k, as_of)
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
                    "document_id": chunk.document_id,
                    "effective_from": chunk.effective_from.isoformat() if chunk.effective_from else None,
                    "effective_until": chunk.effective_until.isoformat() if chunk.effective_until else None,
                    "access_scope": chunk.access_scope,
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


rag_service = PolicyRAGService()


def _pgvector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def _json_literal(value: object) -> str:
    import json

    return json.dumps(value, sort_keys=True, default=str)
