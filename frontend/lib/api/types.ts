// ============================================================
// GUARDIAN API TYPES — mirrors backend Pydantic models
// ============================================================

export type Decision = "ALLOW" | "DENY" | "HUMAN_APPROVAL_REQUIRED";
export type CheckStatus = "PASS" | "FAIL" | "AMBIGUOUS";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type ApprovalStatus = "PENDING" | "APPROVED" | "DENIED" | "EXPIRED" | "CANCELLED";
export type SourceTrustLevel = "TRUSTED" | "CONSTRAINED" | "UNTRUSTED";

// --- Sub-models ---

export interface Money {
  amount: number;
  currency: string;
}

export interface Actor {
  id: string;
  organization_id: string;
  name: string;
}

export interface Agent extends Actor {
  agent_type: string;
  trust_level: SourceTrustLevel;
}

export interface User extends Actor {
  email: string;
  role: string;
}

export interface Authorization {
  id: string;
  organization_id: string;
  user_id: string;
  agent_id: string;
  status: string;
  max_transaction_amount: number;
  daily_limit?: number;
  monthly_limit?: number;
  currency: string;
  valid_from: string;
  valid_until: string;
  allowed_categories: string[];
  allowed_merchants: string[];
  allowed_countries: string[];
  allowed_actions: string[];
  require_human_above_amount?: number;
}

export interface TransactionItem {
  name: string;
  description: string;
  quantity: number;
  unit_price: number;
  category: string;
  metadata: Record<string, unknown>;
}

export interface ExternalContext {
  source_type: string;
  trust_level: SourceTrustLevel;
  content: string;
  origin?: string;
  timestamp: string;
  content_hash?: string;
  url?: string;
}

export interface ToolCallSummary {
  tool_name: string;
  tool_call_id?: string;
  input_hash?: string;
  output_hash?: string;
  trust_level: SourceTrustLevel;
  timestamp: string;
}

export interface AgentPlan {
  goal: string;
  selected_item: string;
  reason_summary: string;
  merchant: string;
  price: Money;
  tool_calls: ToolCallSummary[];
  external_sources: string[];
  timestamp: string;
  session_id: string;
  intent_hash: string;
}

// --- Transaction Request ---

export interface TransactionRequest {
  request_id: string;
  organization_id: string;
  user: User;
  agent: Agent;
  authorization: Authorization;
  merchant_name: string;
  merchant_category: string;
  merchant_country: string;
  merchant_risk_level: RiskLevel;
  action: string;
  amount: Money;
  idempotency_key: string;
  external_reference?: string;
  original_user_intent: string;
  agent_plan: string;
  agent_plan_detail?: AgentPlan;
  intent_hash?: string;
  items: TransactionItem[];
  contexts: ExternalContext[];
  transaction_history: Record<string, unknown>[];
  created_at: string;
}

// --- Evaluation Response ---

export interface Evidence {
  evidence_type: string;
  source_id: string;
  source_text: string;
  relevance_score: number;
  metadata: Record<string, unknown>;
}

export interface RiskSignal {
  signal_type: string;
  value: string;
  severity: RiskLevel;
  source: string;
}

export interface ComponentResult {
  status: CheckStatus;
  reason_codes: string[];
  summary: string;
  evidence: Evidence[];
  metadata: Record<string, unknown>;
}

export interface EvaluationResponse {
  request_id: string;
  decision: Decision;
  reason_codes: string[];
  summary: string;
  confidence: number;
  authorization: ComponentResult;
  policy: ComponentResult;
  intent: ComponentResult;
  security: ComponentResult;
  risk_level: RiskLevel;
  risk_score: number;
  risk_signals: RiskSignal[];
  evidence: Evidence[];
  checks: Record<string, string>;
  human_summary?: string;
  decision_version: string;
  audit_hash: string;
  created_at: string;
}

// --- Approval ---

export interface ApprovalRequest {
  id: string;
  transaction_request_id: string;
  organization_id: string;
  status: ApprovalStatus;
  required_reason: string;
  frozen_transaction_hash: string;
  evidence: Evidence[];
  requested_at: string;
  resolved_at?: string;
  resolved_by?: string;
  reviewer_decision?: string;
}

// --- Metrics ---

export interface Metrics {
  organization_id: string;
  total_evaluated: number;
  allowed: number;
  denied: number;
  human_approval_required: number;
  security_events: number;
  high_risk_transactions: number;
  pending_approvals: number;
}

// --- Transactions List ---

export interface TransactionRecord {
  transaction: TransactionRequest;
  decision: EvaluationResponse;
}

// --- Audit ---

export interface AuditEvent {
  event_type: string;
  entity_type: string;
  entity_id: string;
  event_hash: string;
  previous_event_hash: string;
  payload_hash: string;
  timestamp: string;
}

export interface AuditTrail {
  organization_id: string;
  chain_verified: boolean;
  event_count: number;
  events: AuditEvent[];
}

// --- Policies ---

export interface PolicyChunk {
  id: string;
  section: string;
  text: string;
}

export interface PolicyRecord {
  policy_id: string;
  policy_name: string;
  policy_version: string;
  document_id: string;
  access_scope: string;
  effective_from?: string;
  effective_until?: string;
  chunk_count: number;
  chunks: PolicyChunk[];
}

export interface PoliciesResponse {
  organization_id: string;
  policy_count: number;
  policies: PolicyRecord[];
}

// --- Health ---

export interface HealthStatus {
  status: string;
  service: string;
}
