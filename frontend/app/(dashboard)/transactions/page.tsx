"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import type { TransactionRecord } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import TransactionTable from "@/components/transactions/TransactionTable";
import { RefreshCw, Search } from "lucide-react";

export default function TransactionsPage() {
  const [records, setRecords] = useState<TransactionRecord[]>([]);
  const [filtered, setFiltered] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [decisionFilter, setDecisionFilter] = useState<string>("ALL");
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const txs = await api.listTransactions();
      // Sort newest first
      const sorted = [...txs].sort(
        (a, b) =>
          new Date(b.decision.created_at).getTime() -
          new Date(a.decision.created_at).getTime()
      );
      setRecords(sorted);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 15000);
    return () => clearInterval(interval);
  }, []);

  // Apply filters
  useEffect(() => {
    let result = records;
    if (decisionFilter !== "ALL") {
      result = result.filter((r) => r.decision.decision === decisionFilter);
    }
    if (search.trim()) {
      const q = search.toLowerCase();
      result = result.filter(
        (r) =>
          r.transaction.request_id.toLowerCase().includes(q) ||
          r.transaction.merchant_name.toLowerCase().includes(q) ||
          r.transaction.agent.name.toLowerCase().includes(q) ||
          r.transaction.user.name.toLowerCase().includes(q)
      );
    }
    setFiltered(result);
  }, [records, decisionFilter, search]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  const FILTER_TABS = [
    { label: "All", value: "ALL" },
    { label: "Allowed", value: "ALLOW" },
    { label: "Denied", value: "DENY" },
    { label: "Review", value: "HUMAN_APPROVAL_REQUIRED" },
  ];

  return (
    <div className="min-h-screen">
      <TopBar
        title="Transaction Monitor"
        subtitle="Live feed of all evaluated transactions"
      />

      <div className="px-6 py-6 space-y-4">
        {/* Filters */}
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-2">
            {FILTER_TABS.map((tab) => {
              const active = decisionFilter === tab.value;
              const counts = {
                ALL: records.length,
                ALLOW: records.filter((r) => r.decision.decision === "ALLOW").length,
                DENY: records.filter((r) => r.decision.decision === "DENY").length,
                HUMAN_APPROVAL_REQUIRED: records.filter(
                  (r) => r.decision.decision === "HUMAN_APPROVAL_REQUIRED"
                ).length,
              };
              return (
                <button
                  key={tab.value}
                  id={`filter-${tab.value.toLowerCase()}`}
                  onClick={() => setDecisionFilter(tab.value)}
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
                  {" "}
                  <span
                    className="ml-1 rounded px-1.5 py-0.5 text-xs"
                    style={{
                      background: active ? "rgba(0,180,255,0.2)" : "#1e2d4a",
                      color: active ? "#00b4ff" : "#4a6180",
                    }}
                  >
                    {counts[tab.value as keyof typeof counts]}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            {/* Search */}
            <div className="relative">
              <Search
                className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2"
                style={{ color: "#4a6180" }}
                aria-hidden="true"
              />
              <input
                id="search-transactions"
                type="search"
                placeholder="Search transactions…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="guardian-input pl-8"
                style={{ width: 220 }}
                aria-label="Search transactions by ID, merchant, or agent"
              />
            </div>

            <button
              id="btn-refresh-transactions"
              onClick={handleRefresh}
              disabled={refreshing}
              className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
                color: "#8fa3bf",
              }}
              aria-label="Refresh transactions"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Refresh
            </button>
          </div>
        </div>

        {/* Error state */}
        {error && (
          <div
            className="rounded-lg px-5 py-4"
            style={{
              background: "rgba(255,71,87,0.08)",
              border: "1px solid rgba(255,71,87,0.2)",
            }}
            role="alert"
          >
            <p className="text-sm font-medium" style={{ color: "#ff4757" }}>
              {error}
            </p>
          </div>
        )}

        {/* Table */}
        <div className="glass-card overflow-hidden">
          <div
            className="flex items-center justify-between px-5 py-3"
            style={{ borderBottom: "1px solid #1e2d4a" }}
          >
            <h2 className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
              {decisionFilter === "ALL" ? "All Transactions" : decisionFilter}
            </h2>
            <span className="text-xs" style={{ color: "#4a6180" }}>
              {filtered.length} result{filtered.length !== 1 ? "s" : ""}
            </span>
          </div>
          <TransactionTable records={filtered} loading={loading && !error} />
        </div>
      </div>
    </div>
  );
}
