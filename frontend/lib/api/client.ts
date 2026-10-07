// ============================================================
// GUARDIAN API CLIENT — centralized fetch layer
// ============================================================

import type {
  ApprovalRequest,
  AuditTrail,
  EvaluationResponse,
  HealthStatus,
  Metrics,
  PoliciesResponse,
  TransactionRecord,
  TransactionRequest,
  Evidence,
} from "./types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const ORG_ID = process.env.NEXT_PUBLIC_ORG_ID ?? "org-demo";

// For demo purposes, allow env-driven credentials. Production would use a real auth flow.
const DEMO_USER = process.env.NEXT_PUBLIC_DEMO_USER ?? "admin@demo.com";
const DEMO_PASS = process.env.NEXT_PUBLIC_DEMO_PASS ?? "password123";

let _cachedToken: string | null = null;

async function getToken(forceRefresh = false): Promise<string> {
  if (_cachedToken && !forceRefresh) return _cachedToken;
  
  const formData = new URLSearchParams();
  formData.append("username", DEMO_USER);
  formData.append("password", DEMO_PASS);

  const url = `${BASE_URL}/api/v1/auth/token`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`Failed to authenticate: ${res.statusText}`);
  }

  const data = await res.json();
  _cachedToken = data.access_token;
  return _cachedToken as string;
}

// --- Generic fetch wrapper ---

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  let token: string | null = null;
  // don't try to fetch token for health check or token endpoint itself
  if (path !== "/health" && path !== "/api/v1/auth/token") {
    token = await getToken();
  }

  const url = `${BASE_URL}${path}`;
  let res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
    ...options,
  });

  // Retry once on 401 Unauthorized
  if (res.status === 401 && path !== "/health" && path !== "/api/v1/auth/token") {
    token = await getToken(true);
    res = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
      ...options,
    });
  }

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err?.error?.message || err?.detail || JSON.stringify(err);
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

// ============================================================
// API FUNCTIONS
// ============================================================

export const api = {
  // --- Health ---
  health(): Promise<HealthStatus> {
    return request<HealthStatus>("/health");
  },

  // --- Evaluate ---
  evaluate(payload: TransactionRequest): Promise<EvaluationResponse> {
    return request<EvaluationResponse>("/api/v1/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  // --- Transactions ---
  listTransactions(
    organizationId: string = ORG_ID
  ): Promise<TransactionRecord[]> {
    return request<TransactionRecord[]>(
      `/api/v1/transactions?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  getTransaction(
    requestId: string,
    organizationId: string = ORG_ID
  ): Promise<TransactionRecord> {
    return request<TransactionRecord>(
      `/api/v1/transactions/${encodeURIComponent(requestId)}?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  // --- Metrics ---
  getMetrics(organizationId: string = ORG_ID): Promise<Metrics> {
    return request<Metrics>(
      `/api/v1/metrics?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  // --- Approvals ---
  listApprovals(organizationId: string = ORG_ID): Promise<ApprovalRequest[]> {
    return request<ApprovalRequest[]>(
      `/api/v1/approvals?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  createApproval(payload: TransactionRequest): Promise<ApprovalRequest> {
    return request<ApprovalRequest>("/api/v1/approvals", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  approveTransaction(
    approvalId: string,
    reviewer: string,
    organizationId: string = ORG_ID,
    transaction?: TransactionRequest
  ): Promise<ApprovalRequest> {
    return request<ApprovalRequest>(
      `/api/v1/approvals/${encodeURIComponent(approvalId)}/approve`,
      {
        method: "POST",
        body: JSON.stringify({
          organization_id: organizationId,
          reviewer,
          transaction,
        }),
      }
    );
  },

  denyApproval(
    approvalId: string,
    reviewer: string,
    organizationId: string = ORG_ID
  ): Promise<ApprovalRequest> {
    return request<ApprovalRequest>(
      `/api/v1/approvals/${encodeURIComponent(approvalId)}/deny`,
      {
        method: "POST",
        body: JSON.stringify({
          organization_id: organizationId,
          reviewer,
        }),
      }
    );
  },

  // --- Audit ---
  getAudit(organizationId: string = ORG_ID): Promise<AuditTrail> {
    return request<AuditTrail>(
      `/api/v1/audit?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  // --- Policies / RAG ---
  listPolicies(organizationId: string = ORG_ID): Promise<PoliciesResponse> {
    return request<PoliciesResponse>(
      `/api/v1/policies?organization_id=${encodeURIComponent(organizationId)}`
    );
  },

  retrievePolicyEvidence(
    query: string,
    organizationId: string = ORG_ID,
    topK = 5
  ): Promise<Evidence[]> {
    return request<Evidence[]>("/api/v1/policies/retrieve", {
      method: "POST",
      body: JSON.stringify({
        organization_id: organizationId,
        query,
        top_k: topK,
      }),
    });
  },

  // --- Demo ---
  runDemo(): Promise<{ scenarios: Record<string, unknown> }> {
    return request<{ scenarios: Record<string, unknown> }>("/v1/demo/run");
  },
};

export { ORG_ID, BASE_URL };
