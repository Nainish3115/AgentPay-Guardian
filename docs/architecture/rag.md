# RAG Architecture

The target RAG pipeline is:

```text
document -> parser -> cleaning -> chunking -> metadata -> embedding -> pgvector -> filtered retrieval -> evidence -> structured policy interpretation
```

Metadata must include organization, policy, policy version, category, effective dates, document type, section, and access scope.

Cross-tenant retrieval is forbidden. Retrieval must filter by `organization_id` before returning evidence. LLM-generated citations are not accepted unless they map to stored policy chunks.

The current code includes an in-memory Markdown policy ingestion/retrieval service with local zero-cost hashed embeddings and strict tenant filtering. The next phase should persist chunks in PostgreSQL `policy_chunks` with pgvector indexes and add PDF ingestion.
