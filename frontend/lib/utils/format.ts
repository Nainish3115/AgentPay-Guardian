// ============================================================
// UTILITY FUNCTIONS — formatting and helpers
// ============================================================

import type { Decision, RiskLevel, CheckStatus } from "../api/types";

// --- Currency ---

export function formatCurrency(amount: number, currency = "INR"): string {
  if (currency === "INR") {
    return `₹${amount.toLocaleString("en-IN")}`;
  }
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString()}`;
  }
}

// --- Date/Time ---

export function formatDateTime(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  } catch {
    return iso;
  }
}

export function formatRelativeTime(iso: string): string {
  try {
    const now = Date.now();
    const diff = now - new Date(iso).getTime();
    const seconds = Math.floor(diff / 1000);
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    return formatDateTime(iso);
  } catch {
    return iso;
  }
}

export function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}

// --- Decision ---

export function getDecisionColor(decision: Decision): string {
  switch (decision) {
    case "ALLOW":
      return "#00d68f";
    case "DENY":
      return "#ff4757";
    case "HUMAN_APPROVAL_REQUIRED":
      return "#ffa726";
  }
}

export function getDecisionClass(decision: Decision): string {
  switch (decision) {
    case "ALLOW":
      return "badge-allow";
    case "DENY":
      return "badge-deny";
    case "HUMAN_APPROVAL_REQUIRED":
      return "badge-human";
  }
}

export function getDecisionLabel(decision: Decision): string {
  switch (decision) {
    case "ALLOW":
      return "Allowed";
    case "DENY":
      return "Denied";
    case "HUMAN_APPROVAL_REQUIRED":
      return "Approval Required";
  }
}

export function getDecisionShortLabel(decision: Decision): string {
  switch (decision) {
    case "ALLOW":
      return "ALLOW";
    case "DENY":
      return "DENY";
    case "HUMAN_APPROVAL_REQUIRED":
      return "REVIEW";
  }
}

// --- Risk ---

export function getRiskColor(level: RiskLevel): string {
  switch (level) {
    case "LOW":
      return "#00d68f";
    case "MEDIUM":
      return "#ffa726";
    case "HIGH":
      return "#ff6b35";
    case "CRITICAL":
      return "#ff4757";
  }
}

export function getRiskClass(level: RiskLevel): string {
  switch (level) {
    case "LOW":
      return "risk-low";
    case "MEDIUM":
      return "risk-medium";
    case "HIGH":
      return "risk-high";
    case "CRITICAL":
      return "risk-critical";
  }
}

// --- Check Status ---

export function getStatusIcon(status: CheckStatus | string): string {
  switch (status) {
    case "PASS":
      return "✓";
    case "FAIL":
      return "✕";
    case "AMBIGUOUS":
      return "⚠";
    default:
      return "·";
  }
}

export function getStatusColor(status: CheckStatus | string): string {
  switch (status) {
    case "PASS":
      return "#00d68f";
    case "FAIL":
      return "#ff4757";
    case "AMBIGUOUS":
      return "#ffa726";
    default:
      return "#8fa3bf";
  }
}

// --- Truncation ---

export function truncate(str: string, maxLength = 64): string {
  if (str.length <= maxLength) return str;
  return str.slice(0, maxLength) + "…";
}

export function truncateHash(hash: string, chars = 8): string {
  if (!hash || hash.length <= chars * 2 + 3) return hash;
  return `${hash.slice(0, chars)}…${hash.slice(-chars)}`;
}

// --- Risk Score ---

export function formatRiskScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

// --- Confidence ---

export function formatConfidence(confidence: number): string {
  return `${Math.round(confidence * 100)}%`;
}

// --- Reason codes ---

export function humanizeReasonCode(code: string): string {
  return code
    .toLowerCase()
    .replace(/_/g, " ")
    .replace(/\b\w/g, (l) => l.toUpperCase());
}

// --- Security event type ---

export function getSecurityEventType(codes: string[]): string {
  if (codes.some((c) => c.includes("SSRF"))) return "SSRF Attack";
  if (codes.some((c) => c.includes("INJECTION"))) return "Prompt Injection";
  if (codes.some((c) => c.includes("REPLAY"))) return "Replay Attack";
  if (codes.some((c) => c.includes("VELOCITY"))) return "Velocity Anomaly";
  if (codes.some((c) => c.includes("INTENT"))) return "Intent Tampering";
  if (codes.some((c) => c.includes("HASH_MISMATCH"))) return "Context Tampering";
  if (codes.some((c) => c.includes("CLOCK"))) return "Clock Skew";
  return "Security Event";
}
