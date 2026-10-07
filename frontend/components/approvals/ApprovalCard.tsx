"use client";

import { useState } from "react";
import type { ApprovalRequest } from "@/lib/api/types";
import GlassCard from "@/components/ui/GlassCard";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatDateTime, formatRelativeTime, truncateHash } from "@/lib/utils/format";
import { CheckCircle, XCircle, Clock, AlertTriangle } from "lucide-react";

interface ApprovalCardProps {
  approval: ApprovalRequest;
  onApprove?: (id: string) => Promise<void>;
  onDeny?: (id: string) => Promise<void>;
  expanded?: boolean;
}

export default function ApprovalCard({
  approval,
  onApprove,
  onDeny,
  expanded = false,
}: ApprovalCardProps) {
  const [isExpanded, setIsExpanded] = useState(expanded);
  const [loading, setLoading] = useState<"approve" | "deny" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const isPending = approval.status === "PENDING";

  const handleApprove = async () => {
    if (!onApprove || !isPending) return;
    setLoading("approve");
    setActionError(null);
    try {
      await onApprove(approval.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Approval failed");
    } finally {
      setLoading(null);
    }
  };

  const handleDeny = async () => {
    if (!onDeny || !isPending) return;
    setLoading("deny");
    setActionError(null);
    try {
      await onDeny(approval.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Denial failed");
    } finally {
      setLoading(null);
    }
  };

  const statusColor =
    approval.status === "APPROVED"
      ? "#00d68f"
      : approval.status === "DENIED"
      ? "#ff4757"
      : approval.status === "PENDING"
      ? "#ffa726"
      : "#4a6180";

  return (
    <GlassCard className="overflow-hidden">
      {/* Header */}
      <button
        className="w-full px-5 py-4 text-left transition-colors"
        style={{ background: "transparent" }}
        onClick={() => setIsExpanded(!isExpanded)}
        aria-expanded={isExpanded}
        aria-controls={`approval-body-${approval.id}`}
      >
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            {/* Status icon */}
            {approval.status === "PENDING" && (
              <Clock
                className="h-4 w-4 shrink-0"
                style={{ color: "#ffa726" }}
                aria-hidden="true"
              />
            )}
            {approval.status === "APPROVED" && (
              <CheckCircle
                className="h-4 w-4 shrink-0"
                style={{ color: "#00d68f" }}
                aria-hidden="true"
              />
            )}
            {(approval.status === "DENIED" || approval.status === "CANCELLED") && (
              <XCircle
                className="h-4 w-4 shrink-0"
                style={{ color: "#ff4757" }}
                aria-hidden="true"
              />
            )}
            {approval.status === "EXPIRED" && (
              <AlertTriangle
                className="h-4 w-4 shrink-0"
                style={{ color: "#4a6180" }}
                aria-hidden="true"
              />
            )}

            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span
                  className="text-xs font-medium"
                  style={{ color: "#e8edf5" }}
                >
                  Approval Request
                </span>
                <span className="audit-hash" style={{ color: "#2d4460" }}>
                  {truncateHash(approval.id, 6)}
                </span>
              </div>
              <p
                className="mt-0.5 text-xs truncate"
                style={{ color: "#4a6180", maxWidth: 400 }}
              >
                {approval.required_reason}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <StatusBadge variant={approval.status} />
            <span className="text-xs" style={{ color: "#4a6180" }}>
              {formatRelativeTime(approval.requested_at)}
            </span>
          </div>
        </div>
      </button>

      {/* Expanded body */}
      {isExpanded && (
        <div
          id={`approval-body-${approval.id}`}
          style={{ borderTop: "1px solid #1e2d4a" }}
        >
          <div className="px-5 py-4 space-y-3">
            {/* Details grid */}
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span style={{ color: "#4a6180" }}>Transaction ID</span>
                <div className="audit-hash mt-0.5">
                  {truncateHash(approval.transaction_request_id)}
                </div>
              </div>
              <div>
                <span style={{ color: "#4a6180" }}>Organization</span>
                <div className="mt-0.5 font-medium" style={{ color: "#e8edf5" }}>
                  {approval.organization_id}
                </div>
              </div>
              <div>
                <span style={{ color: "#4a6180" }}>Requested</span>
                <div className="mt-0.5" style={{ color: "#8fa3bf" }}>
                  {formatDateTime(approval.requested_at)}
                </div>
              </div>
              {approval.resolved_at && (
                <div>
                  <span style={{ color: "#4a6180" }}>Resolved</span>
                  <div className="mt-0.5" style={{ color: "#8fa3bf" }}>
                    {formatDateTime(approval.resolved_at)}
                  </div>
                </div>
              )}
              {approval.resolved_by && (
                <div>
                  <span style={{ color: "#4a6180" }}>Resolved By</span>
                  <div className="mt-0.5 font-medium" style={{ color: "#e8edf5" }}>
                    {approval.resolved_by}
                  </div>
                </div>
              )}
              {approval.reviewer_decision && (
                <div>
                  <span style={{ color: "#4a6180" }}>Reviewer Decision</span>
                  <div
                    className="mt-0.5 font-semibold"
                    style={{ color: statusColor }}
                  >
                    {approval.reviewer_decision}
                  </div>
                </div>
              )}
            </div>

            {/* Transaction tamper check */}
            <div
              className="rounded p-3 text-xs"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
              }}
            >
              <div className="mb-1 font-medium" style={{ color: "#4a6180" }}>
                Transaction Integrity
              </div>
              <span className="audit-hash">{truncateHash(approval.frozen_transaction_hash)}</span>
              <p className="mt-1" style={{ color: "#2d4460" }}>
                Hash frozen at approval creation. Changes will cancel this approval.
              </p>
            </div>

            {/* Evidence */}
            {approval.evidence.length > 0 && (
              <div>
                <div className="mb-2 text-xs font-medium" style={{ color: "#4a6180" }}>
                  Supporting Evidence ({approval.evidence.length})
                </div>
                <div className="space-y-2">
                  {approval.evidence.slice(0, 2).map((ev, i) => (
                    <div
                      key={i}
                      className="rounded p-2 text-xs"
                      style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}
                    >
                      <div className="font-medium mb-1" style={{ color: "#8fa3bf" }}>
                        {ev.metadata?.policy != null ? String(ev.metadata.policy) : ev.evidence_type}
                      </div>
                      <p style={{ color: "#4a6180" }}>{ev.source_text}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Error */}
            {actionError && (
              <div
                className="rounded p-2 text-xs"
                style={{
                  background: "rgba(255,71,87,0.1)",
                  border: "1px solid rgba(255,71,87,0.3)",
                  color: "#ff4757",
                }}
                role="alert"
              >
                {actionError}
              </div>
            )}

            {/* Actions */}
            {isPending && (onApprove || onDeny) && (
              <div className="flex gap-2 pt-2">
                {onApprove && (
                  <button
                    id={`btn-approve-${approval.id}`}
                    className="flex items-center gap-1.5 rounded px-3 py-2 text-xs font-semibold transition-all disabled:opacity-50"
                    style={{
                      background: "rgba(0,214,143,0.1)",
                      border: "1px solid rgba(0,214,143,0.3)",
                      color: "#00d68f",
                    }}
                    onClick={handleApprove}
                    disabled={loading !== null}
                    aria-busy={loading === "approve"}
                  >
                    <CheckCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    {loading === "approve" ? "Approving…" : "Approve"}
                  </button>
                )}
                {onDeny && (
                  <button
                    id={`btn-deny-${approval.id}`}
                    className="flex items-center gap-1.5 rounded px-3 py-2 text-xs font-semibold transition-all disabled:opacity-50"
                    style={{
                      background: "rgba(255,71,87,0.1)",
                      border: "1px solid rgba(255,71,87,0.3)",
                      color: "#ff4757",
                    }}
                    onClick={handleDeny}
                    disabled={loading !== null}
                    aria-busy={loading === "deny"}
                  >
                    <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    {loading === "deny" ? "Denying…" : "Reject"}
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </GlassCard>
  );
}
