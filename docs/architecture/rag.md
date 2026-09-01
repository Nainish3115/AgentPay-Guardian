# RAG Architecture

The target RAG pipeline is:

```text
document -> parser -> cleaning -> chunking -> metadata -> embedding -> pgvector -> filtered retrieval -> evidence -> structured policy interpretation
```

Metadata must include organization, policy, policy version, category, effective dates, document type, section, and access scope.

Cross-tenant retrieval is forbidden. Retrieval must filter by `organization_id` before returning evidence. LLM-generated citations are not accepted unless they map to stored policy chunks.

The first code slice includes policy evidence as stored snippets. The next phase should implement Markdown/PDF ingestion and pgvector-backed retrieval.

