# RAG Architecture

The target RAG pipeline is:

```text
document -> parser -> cleaning -> chunking -> metadata -> embedding -> pgvector -> filtered retrieval -> evidence -> structured policy interpretation
```

Metadata must include organization, policy, policy version, category, effective dates, document type, section, and access scope.

Cross-tenant retrieval is forbidden. Retrieval must filter by `organization_id` before returning evidence. LLM-generated citations are not accepted unless they map to stored policy chunks.

The current code includes:

- Markdown/TXT ingestion with text cleaning and section-preserving chunking.
- Optional PDF extraction when `pypdf` is installed.
- Local zero-cost hashed embeddings.
- Strict tenant filtering in the retrieval store.
- A PostgreSQL/pgvector store path using `policy_chunks.embedding vector(64)`.
- An in-memory store for fast tests and local zero-dependency demos.

The pgvector path is implemented but was not live-verified in this environment because Docker/PostgreSQL is not available on PATH.
