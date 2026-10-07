"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { api } from "@/lib/api/client";
import type { Metrics, TransactionRecord } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import MetricCard from "@/components/ui/MetricCard";
import TransactionTable from "@/components/transactions/TransactionTable";
import {
  CheckCircle2,
  XCircle,
  Users,
  AlertTriangle,
  Activity,
  ShieldAlert,
  Zap,
  RefreshCw,
} from "lucide-react";

// Lazy load heavy 3D component
const GuardianCore = dynamic(
  () => import("@/components/visualization/GuardianCore"),
  {
    ssr: false,
    loading: () => (
      <div
        className="flex items-center justify-center"
        style={{ height: 340 }}
        aria-label="Loading Guardian Core visualization"
      >
        <div className="text-center">
          <div
            className="mx-auto mb-3 h-12 w-12 animate-spin rounded-full"
            style={{ border: "2px solid #1e2d4a", borderTopColor: "#00b4ff" }}
            aria-hidden="true"
          />
          <span className="text-xs" style={{ color: "#4a6180" }}>
            Loading Guardian Core…
          </span>
        </div>
      </div>
    ),
  }
);

export default function OverviewPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const [m, txs] = await Promise.all([
        api.getMetrics(),
        api.listTransactions(),
      ]);
      setMetrics(m);
      setTransactions(txs);
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to connect to Guardian backend"
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  const METRIC_CARDS = metrics
    ? [
        {
          label: "Total Evaluated",
          value: metrics.total_evaluated,
          icon: <Activity className="h-4 w-4" />,
          color: "#00b4ff",
          description: "Transactions processed by Guardian",
        },
        {
          label: "Allowed",
          value: metrics.allowed,
          icon: <CheckCircle2 className="h-4 w-4" />,
          color: "#00d68f",
          description: "Cleared by all security checks",
        },
        {
          label: "Denied",
          value: metrics.denied,
          icon: <XCircle className="h-4 w-4" />,
          color: "#ff4757",
          description: "Blocked by Guardian",
        },
        {
          label: "Approval Required",
          value: metrics.human_approval_required,
          icon: <Users className="h-4 w-4" />,
          color: "#ffa726",
          description: "Pending human review",
        },
        {
          label: "Security Events",
          value: metrics.security_events,
          icon: <AlertTriangle className="h-4 w-4" />,
          color: "#ff4757",
          description: "Injections, replays, tampering",
        },
        {
          label: "High Risk",
          value: metrics.high_risk_transactions,
          icon: <ShieldAlert className="h-4 w-4" />,
          color: "#ff6b35",
          description: "HIGH or CRITICAL risk level",
        },
      ]
    : [];

  return (
    <div className="min-h-screen">
      <TopBar
        title="Overview"
        subtitle="AgentPay Guardian Control Plane"
      />

      <div className="px-6 py-6 space-y-6">
        {/* Hero */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold" style={{ color: "#e8edf5" }}>
              Secure every AI-agent financial action before money moves.
            </h2>
            <p className="mt-0.5 text-sm" style={{ color: "#4a6180" }}>
              Every transaction passes through Guardian&rsquo;s authorization, policy, intent, and security pipeline.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              id="btn-refresh-overview"
              onClick={handleRefresh}
              disabled={refreshing}
              className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
                color: "#8fa3bf",
              }}
              aria-label="Refresh dashboard data"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              {refreshing ? "Refreshing…" : "Refresh"}
            </button>
            <Link
              href="/evaluate"
              id="btn-evaluate-transaction"
              className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-semibold transition-all"
              style={{
                background: "rgba(0,180,255,0.1)",
                border: "1px solid rgba(0,180,255,0.3)",
                color: "#00b4ff",
              }}
            >
              <Zap className="h-3.5 w-3.5" aria-hidden="true" />
              Evaluate Transaction
            </Link>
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
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium" style={{ color: "#ff4757" }}>
                  Guardian backend unavailable
                </p>
                <p className="mt-0.5 text-xs" style={{ color: "#4a6180" }}>
                  {error}
                </p>
              </div>
              <button
                onClick={handleRefresh}
                className="text-xs font-medium px-3 py-1.5 rounded transition-all"
                style={{
                  background: "rgba(255,71,87,0.1)",
                  border: "1px solid rgba(255,71,87,0.2)",
                  color: "#ff4757",
                }}
                aria-label="Retry connection to Guardian backend"
              >
                Retry
              </button>
            </div>
          </div>
        )}

        {/* Guardian Core + Metrics */}
        <div className="grid gap-6 xl:grid-cols-[380px_1fr]">
          {/* Guardian Core 3D */}
          <div
            className="glass-card overflow-hidden"
            aria-label="Guardian Core visualization"
          >
            {/* Header */}
            <div
              className="flex items-center justify-between px-5 py-3"
              style={{ borderBottom: "1px solid #1e2d4a" }}
            >
              <div>
                <h2 className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
                  Guardian Core
                </h2>
                <p className="text-xs" style={{ color: "#4a6180" }}>
                  AI-agent payment security pipeline
                </p>
              </div>
              <div
                className="h-1.5 w-1.5 rounded-full animate-pulse"
                style={{ background: "#00d68f" }}
                aria-label="System operational"
              />
            </div>

            {/* 3D Scene */}
            <GuardianCore height={320} />

            {/* Pipeline labels */}
            <div
              className="flex flex-wrap gap-x-4 gap-y-1 px-5 pb-4 pt-2"
              style={{ borderTop: "1px solid #1e2d4a" }}
            >
              {[
                { label: "Intent", color: "#00b4ff" },
                { label: "Authorization", color: "#7c3aed" },
                { label: "Policy/RAG", color: "#00d68f" },
                { label: "Security", color: "#ff4757" },
                { label: "Risk", color: "#ffa726" },
                { label: "Payment", color: "#00d68f" },
              ].map((node) => (
                <div
                  key={node.label}
                  className="flex items-center gap-1 text-xs"
                  style={{ color: "#4a6180" }}
                >
                  <span
                    className="h-1.5 w-1.5 rounded-full shrink-0"
                    style={{ background: node.color }}
                    aria-hidden="true"
                  />
                  {node.label}
                </div>
              ))}
            </div>
          </div>

          {/* Metrics Grid */}
          <div>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {loading &&
                Array.from({ length: 6 }).map((_, i) => (
                  <div
                    key={i}
                    className="glass-card p-5"
                    aria-hidden="true"
                  >
                    <div className="skeleton h-4 w-24 rounded mb-3" />
                    <div className="skeleton h-8 w-16 rounded" />
                  </div>
                ))}
              {!loading &&
                METRIC_CARDS.map((card) => (
                  <MetricCard key={card.label} {...card} />
                ))}
            </div>

            {/* Quick actions */}
            {!loading && metrics && (
              <div
                className="mt-4 grid grid-cols-2 gap-3"
              >
                <Link
                  href="/approvals"
                  className="glass-card glass-card-hover flex items-center justify-between p-4 text-sm font-medium transition-all"
                  style={{ color: "#ffa726" }}
                  id="link-pending-approvals"
                >
                  <div>
                    <span className="text-xs" style={{ color: "#4a6180" }}>
                      Pending Approvals
                    </span>
                    <div className="mt-0.5 text-xl font-semibold">
                      {metrics.pending_approvals}
                    </div>
                  </div>
                  <Users className="h-6 w-6 opacity-50" aria-hidden="true" />
                </Link>
                <Link
                  href="/security"
                  className="glass-card glass-card-hover flex items-center justify-between p-4 text-sm font-medium transition-all"
                  style={{ color: "#ff4757" }}
                  id="link-security-center"
                >
                  <div>
                    <span className="text-xs" style={{ color: "#4a6180" }}>
                      Security Events
                    </span>
                    <div className="mt-0.5 text-xl font-semibold">
                      {metrics.security_events}
                    </div>
                  </div>
                  <ShieldAlert className="h-6 w-6 opacity-50" aria-hidden="true" />
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Recent transactions */}
        <div className="glass-card overflow-hidden">
          <div
            className="flex items-center justify-between px-5 py-3"
            style={{ borderBottom: "1px solid #1e2d4a" }}
          >
            <h2 className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
              Recent Transactions
            </h2>
            <Link
              href="/transactions"
              className="text-xs transition-colors hover:opacity-80"
              style={{ color: "#00b4ff" }}
            >
              View all →
            </Link>
          </div>
          <TransactionTable
            records={transactions}
            loading={loading && !error}
            limit={8}
            showViewAll
          />
        </div>
      </div>
    </div>
  );
}
