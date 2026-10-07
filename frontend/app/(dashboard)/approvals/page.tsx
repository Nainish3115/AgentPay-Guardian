"use client";

import { useEffect, useState, useCallback } from "react";
import { api, ORG_ID } from "@/lib/api/client";
import type { ApprovalRequest } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import ApprovalCard from "@/components/approvals/ApprovalCard";
import { RefreshCw, CheckSquare, Clock } from "lucide-react";

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("PENDING");
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const data = await api.listApprovals(ORG_ID);
      const sorted = [...data].sort(
        (a, b) =>
          new Date(b.requested_at).getTime() - new Date(a.requested_at).getTime()
      );
      setApprovals(sorted);
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load approvals"
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
    const interval = setInterval(load, 15000);
    return () => clearInterval(interval);
  }, [load]);

  const handleApprove = async (approvalId: string) => {
    const approval = approvals.find((a) => a.id === approvalId);
    if (!approval) throw new Error("Approval not found in state");
    const reviewer = process.env.NEXT_PUBLIC_DEMO_USER ?? "admin@demo.com";
    const txData = await api.getTransaction(approval.transaction_request_id, ORG_ID);
    await api.approveTransaction(approvalId, reviewer, ORG_ID, txData.transaction);
    await load();
  };

  const handleDeny = async (approvalId: string) => {
    const reviewer = process.env.NEXT_PUBLIC_DEMO_USER ?? "admin@demo.com";
    await api.denyApproval(approvalId, reviewer, ORG_ID);
    await load();
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  const filtered =
    filter === "ALL"
      ? approvals
      : approvals.filter((a) => a.status === filter);

  const pendingCount = approvals.filter((a) => a.status === "PENDING").length;

  const TABS = [
    { label: "Pending", value: "PENDING" },
    { label: "Approved", value: "APPROVED" },
    { label: "Denied", value: "DENIED" },
    { label: "All", value: "ALL" },
  ];

  return (
    <div className="min-h-screen">
      <TopBar
        title="Approval Center"
        subtitle="Human review queue for transactions requiring authorization"
      />

      <div className="px-6 py-6 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            {pendingCount > 0 && (
              <div
                className="flex items-center gap-2 rounded-lg px-4 py-2"
                style={{
                  background: "rgba(255,167,38,0.1)",
                  border: "1px solid rgba(255,167,38,0.25)",
                }}
                role="status"
                aria-live="polite"
              >
                <Clock className="h-4 w-4" style={{ color: "#ffa726" }} aria-hidden="true" />
                <span className="text-sm font-semibold" style={{ color: "#ffa726" }}>
                  {pendingCount} pending
                </span>
              </div>
            )}
            {pendingCount === 0 && !loading && (
              <div
                className="flex items-center gap-2 rounded-lg px-4 py-2"
                style={{
                  background: "rgba(0,214,143,0.1)",
                  border: "1px solid rgba(0,214,143,0.25)",
                }}
                role="status"
              >
                <CheckSquare className="h-4 w-4" style={{ color: "#00d68f" }} aria-hidden="true" />
                <span className="text-sm font-medium" style={{ color: "#00d68f" }}>
                  Queue clear
                </span>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            {/* Filter tabs */}
            {TABS.map((tab) => {
              const active = filter === tab.value;
              const count =
                tab.value === "ALL"
                  ? approvals.length
                  : approvals.filter((a) => a.status === tab.value).length;
              return (
                <button
                  key={tab.value}
                  id={`filter-approval-${tab.value.toLowerCase()}`}
                  onClick={() => setFilter(tab.value)}
                  className="rounded px-3 py-1.5 text-xs font-medium transition-all"
                  style={
                    active
                      ? {
                          background: "rgba(0,180,255,0.1)",
                          border: "1px solid rgba(0,180,255,0.3)",
                          color: "#00b4ff",
                        }
                      : {
                          background: "#0f1629",
                          border: "1px solid #1e2d4a",
                          color: "#8fa3bf",
                        }
                  }
                  aria-pressed={active}
                >
                  {tab.label}
                  <span
                    className="ml-1.5 rounded px-1 py-0.5"
                    style={{
                      background: active ? "rgba(0,180,255,0.2)" : "#1e2d4a",
                      color: active ? "#00b4ff" : "#4a6180",
                      fontSize: "10px",
                    }}
                  >
                    {count}
                  </span>
                </button>
              );
            })}

            <button
              id="btn-refresh-approvals"
              onClick={handleRefresh}
              disabled={refreshing}
              className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
                color: "#8fa3bf",
              }}
              aria-label="Refresh approvals"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Refresh
            </button>
          </div>
        </div>

        {/* Error */}
        {error && (
          <div
            className="rounded-lg px-5 py-4"
            style={{
              background: "rgba(255,71,87,0.08)",
              border: "1px solid rgba(255,71,87,0.2)",
            }}
            role="alert"
          >
            <p className="text-sm" style={{ color: "#ff4757" }}>
              {error}
            </p>
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="space-y-3" aria-label="Loading approvals">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="glass-card p-5" aria-hidden="true">
                <div className="skeleton h-4 w-48 rounded mb-2" />
                <div className="skeleton h-3 w-80 rounded" />
              </div>
            ))}
          </div>
        )}

        {/* Approvals list */}
        {!loading && (
          <div className="space-y-3" role="list" aria-label="Approval requests">
            {filtered.length === 0 && (
              <div
                className="glass-card flex flex-col items-center justify-center py-12 text-center"
              >
                <CheckSquare
                  className="mb-3 h-8 w-8"
                  style={{ color: "#4a6180" }}
                  aria-hidden="true"
                />
                <p className="text-sm font-medium" style={{ color: "#8fa3bf" }}>
                  No {filter.toLowerCase()} approvals
                </p>
                <p className="mt-1 text-xs" style={{ color: "#2d4460" }}>
                  Transactions requiring human review will appear here.
                </p>
              </div>
            )}

            {filtered.map((approval) => (
              <div key={approval.id} role="listitem">
                <ApprovalCard
                  approval={approval}
                  onApprove={approval.status === "PENDING" ? handleApprove : undefined}
                  onDeny={approval.status === "PENDING" ? handleDeny : undefined}
                  expanded={approval.status === "PENDING"}
                />
              </div>
            ))}
          </div>
        )}

        {/* Info about approval security */}
        <div
          className="rounded-lg px-5 py-4"
          style={{
            background: "#0f1629",
            border: "1px solid #1e2d4a",
          }}
        >
          <p className="text-xs" style={{ color: "#4a6180" }}>
            <span className="font-medium" style={{ color: "#8fa3bf" }}>
              Security note:
            </span>{" "}
            Guardian freezes a cryptographic hash of each transaction at approval creation time. If the transaction is modified before approval, the hash will not match and the approval will be automatically cancelled.
          </p>
        </div>
      </div>
    </div>
  );
}
