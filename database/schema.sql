CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS organizations (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  email TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (organization_id, email)
);

CREATE TABLE IF NOT EXISTS agents (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  name TEXT NOT NULL,
  agent_type TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  trust_level TEXT NOT NULL DEFAULT 'CONSTRAINED',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS authorizations (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  user_id UUID NOT NULL REFERENCES users(id),
  agent_id UUID NOT NULL REFERENCES agents(id),
  authorization_type TEXT NOT NULL DEFAULT 'PURCHASE',
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  max_transaction_amount NUMERIC(14,2) NOT NULL CHECK (max_transaction_amount >= 0),
  daily_limit NUMERIC(14,2) CHECK (daily_limit >= 0),
  monthly_limit NUMERIC(14,2) CHECK (monthly_limit >= 0),
  currency CHAR(3) NOT NULL,
  valid_from TIMESTAMPTZ NOT NULL,
  valid_until TIMESTAMPTZ NOT NULL,
  allowed_categories JSONB NOT NULL DEFAULT '[]',
  allowed_merchants JSONB NOT NULL DEFAULT '[]',
  allowed_countries JSONB NOT NULL DEFAULT '[]',
  allowed_actions JSONB NOT NULL DEFAULT '[]',
  require_human_above_amount NUMERIC(14,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (valid_until > valid_from)
);

CREATE TABLE IF NOT EXISTS policies (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  name TEXT NOT NULL,
  description TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  priority INTEGER NOT NULL DEFAULT 100,
  effective_from TIMESTAMPTZ NOT NULL,
  effective_until TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS policy_versions (
  id UUID PRIMARY KEY,
  policy_id UUID NOT NULL REFERENCES policies(id),
  version TEXT NOT NULL,
  content TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  structured_rules JSONB NOT NULL DEFAULT '[]',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by UUID REFERENCES users(id),
  UNIQUE (policy_id, version)
);

CREATE TABLE IF NOT EXISTS policy_documents (
  id TEXT PRIMARY KEY,
  organization_id TEXT NOT NULL,
  policy_id TEXT NOT NULL,
  policy_name TEXT NOT NULL,
  policy_version TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  document_type TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}',
  effective_from TIMESTAMPTZ,
  effective_until TIMESTAMPTZ,
  access_scope TEXT NOT NULL DEFAULT 'organization',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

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

CREATE TABLE IF NOT EXISTS merchants (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  country CHAR(2) NOT NULL,
  risk_level TEXT NOT NULL DEFAULT 'LOW',
  trust_level TEXT NOT NULL DEFAULT 'CONSTRAINED',
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS transactions (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  user_id UUID NOT NULL REFERENCES users(id),
  agent_id UUID NOT NULL REFERENCES agents(id),
  authorization_id UUID NOT NULL REFERENCES authorizations(id),
  merchant_id UUID REFERENCES merchants(id),
  amount NUMERIC(14,2) NOT NULL CHECK (amount >= 0),
  currency CHAR(3) NOT NULL,
  category TEXT NOT NULL,
  status TEXT NOT NULL,
  idempotency_key TEXT NOT NULL,
  external_reference TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ,
  UNIQUE (organization_id, authorization_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS decisions (
  id UUID PRIMARY KEY,
  transaction_id UUID NOT NULL REFERENCES transactions(id),
  decision TEXT NOT NULL CHECK (decision IN ('ALLOW', 'DENY', 'HUMAN_APPROVAL_REQUIRED')),
  decision_version TEXT NOT NULL,
  reason_code TEXT NOT NULL,
  summary TEXT NOT NULL,
  confidence NUMERIC(5,4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS decision_evidence (
  id UUID PRIMARY KEY,
  decision_id UUID NOT NULL REFERENCES decisions(id),
  evidence_type TEXT NOT NULL,
  source_id TEXT NOT NULL,
  source_text TEXT NOT NULL,
  relevance_score NUMERIC(5,4) NOT NULL CHECK (relevance_score >= 0 AND relevance_score <= 1),
  metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id UUID PRIMARY KEY,
  organization_id UUID NOT NULL REFERENCES organizations(id),
  event_type TEXT NOT NULL,
  actor_type TEXT NOT NULL,
  actor_id TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  event_hash TEXT NOT NULL,
  previous_event_hash TEXT NOT NULL,
  payload_hash TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_transactions_org_created ON transactions (organization_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_agent_created ON transactions (agent_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_authorization ON transactions (authorization_id);
CREATE INDEX IF NOT EXISTS idx_transactions_merchant ON transactions (merchant_id);
CREATE INDEX IF NOT EXISTS idx_decisions_decision_created ON decisions (decision, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_logs (organization_id, entity_type, entity_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_policy_documents_tenant ON policy_documents (organization_id, policy_id, policy_version);
CREATE INDEX IF NOT EXISTS idx_policy_chunks_tenant_effective ON policy_chunks (organization_id, policy_id, policy_version, effective_from, effective_until);
CREATE INDEX IF NOT EXISTS idx_policy_chunks_metadata ON policy_chunks USING gin (metadata);
CREATE INDEX IF NOT EXISTS idx_policy_chunks_embedding ON policy_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 32);
