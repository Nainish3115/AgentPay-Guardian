"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { api } from "@/lib/api/client";
import type { TransactionRecord } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import GlassCard from "@/components/ui/GlassCard";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatCurrency,
  formatRelativeTime,
  getSecurityEventType,
  humanizeReasonCode,
} from "@/lib/utils/format";
import { AlertTriangle, RefreshCw, Shield, ShieldOff, Repeat, Zap } from "lucide-react";

// Lazy 3D security network
const SecurityNetwork = dynamic(
  () => import("@/components/visualization/SecurityNetwork"),
  {
    ssr: false,
    loading: () => (
      <div
        className="flex items-center justify-center"
        style={{ height: 280 }}
        aria-label="Loading security network visualization"
      >
        <div
          className="h-8 w-8 animate-spin rounded-full"
          style={{ border: "2px solid #1e2d4a", borderTopColor: "#ff4757" }}
          aria-hidden="true"
        />
      </div>
    ),
  }
);

const EVENT_ICONS: Record<string, React.ReactNode> = {
  "SSRF Attack": <ShieldOff className="h-4 w-4" style={{ color: "#ff4757" }} />,
  "Prompt Injection": <ShieldOff className="h-4 w-4" style={{ color: "#ff4757" }} />,
  "Replay Attack": <Repeat className="h-4 w-4" style={{ color: "#ff4757" }} />,
  "Velocity Anomaly": <Zap className="h-4 w-4" style={{ color: "#ffa726" }} />,
  "Intent Tampering": <AlertTriangle className="h-4 w-4" style={{ color: "#ffa726" }} />,
  "Context Tampering": <Shield className="h-4 w-4" style={{ color: "#ff6b35" }} />,
  "Clock Skew": <AlertTriangle className="h-4 w-4" style={{ color: "#4a6180" }} />,
  "Security Event": <AlertTriangle className="h-4 w-4" style={{ color: "#ff4757" }} />,
};

export default function SecurityPage() {
  const [records, setRecords] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const txs = await api.listTransactions();
      setRecords(txs);
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load security events"
      );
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

  const handleRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  // Filter to security events
  const securityEvents = records
    .filter((r) =>
      r.decision.reason_codes.some((code) => code.startsWith("SECURITY_"))
    )
    .sort(
      (a, b) =>
        new Date(b.decision.created_at).getTime() -
        new Date(a.decision.created_at).getTime()
    );

  // Group by event type
  const eventTypeCounts: Record<string, number> = {};
  securityEvents.forEach((r) => {
    const type = getSecurityEventType(r.decision.reason_codes);
    eventTypeCounts[type] = (eventTypeCounts[type] || 0) + 1;
  });

  return (
    <div className="min-h-screen">
      <TopBar
        title="Security Center"
        subtitle="Threat intelligence and security event monitoring"
      />

      <div className="px-6 py-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            {securityEvents.length > 0 && (
              <div
                className="flex items-center gap-2 rounded-lg px-4 py-2"
                style={{
                  background: "rgba(255,71,87,0.1)",
                  border: "1px solid rgba(255,71,87,0.25)",
                }}
                role="status"
              >
                <AlertTriangle className="h-4 w-4 animate-pulse" style={{ color: "#ff4757" }} aria-hidden="true" />
                <span className="text-sm font-semibold" style={{ color: "#ff4757" }}>
                  {securityEvents.length} security event{securityEvents.length !== 1 ? "s" : ""} detected
                </span>
              </div>
            )}
            {securityEvents.length === 0 && !loading && (
              <div
                className="flex items-center gap-2 rounded-lg px-4 py-2"
                style={{
                  background: "rgba(0,214,143,0.1)",
                  border: "1px solid rgba(0,214,143,0.25)",
                }}
                role="status"
              >
                <Shield className="h-4 w-4" style={{ color: "#00d68f" }} aria-hidden="true" />
                <span className="text-sm font-medium" style={{ color: "#00d68f" }}>
                  No security threats detected
                </span>
              </div>
            )}
          </div>
          <button
            id="btn-refresh-security"
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
            style={{
              background: "#0f1629",
              border: "1px solid #1e2d4a",
              color: "#8fa3bf",
            }}
            aria-label="Refresh security events"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Refresh
          </button>
        </div>

        <div className="grid gap-4 xl:grid-cols-[380px_1fr]">
          {/* Security Network 3D */}
          <div className="space-y-4">
            <GlassCard className="overflow-hidden">
              <div
                className="flex items-center justify-between px-5 py-3"
                style={{ borderBottom: "1px solid #1e2d4a" }}
              >
                <h2 className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
                  Trust Boundary Monitor
                </h2>
                <span
                  className="h-1.5 w-1.5 rounded-full animate-pulse"
                  style={{ background: securityEvents.length > 0 ? "#ff4757" : "#00d68f" }}
                  aria-hidden="true"
                />
              </div>
              <SecurityNetwork
                height={280}
                hasThreats={securityEvents.length > 0}
              />
              <div
                className="px-5 py-3"
                style={{ borderTop: "1px solid #1e2d4a" }}
              >
                <p className="text-xs" style={{ color: "#2d4460" }}>
                  Guardian monitors the trust boundary between AI agents and financial systems.
                </p>
              </div>
            </GlassCard>

            {/* Event type breakdown */}
            <GlassCard className="p-5">
              <h3
                className="mb-3 text-xs font-semibold uppercase tracking-wider"
                style={{ color: "#4a6180" }}
              >
                Event Types
              </h3>
              {Object.keys(eventTypeCounts).length === 0 && (
                <p className="text-xs" style={{ color: "#2d4460" }}>
                  No events recorded.
                </p>
              )}
              {Object.entries(eventTypeCounts).map(([type, count]) => (
                <div
                  key={type}
                  className="flex items-center justify-between py-2"
                  style={{ borderBottom: "1px solid #1e2d4a" }}
                >
                  <div className="flex items-center gap-2">
                    {EVENT_ICONS[type] ?? <AlertTriangle className="h-4 w-4" style={{ color: "#ff4757" }} />}
                    <span className="text-xs font-medium" style={{ color: "#e8edf5" }}>
                      {type}
                    </span>
                  </div>
                  <span
                    className="rounded px-2 py-0.5 text-xs font-semibold"
                    style={{
                      background: "rgba(255,71,87,0.1)",
                      color: "#ff4757",
                    }}
                  >
                    {count}
                  </span>
                </div>
              ))}
            </GlassCard>
          </div>

          {/* Events list */}
          <div className="space-y-3">
            <GlassCard className="overflow-hidden">
              <div
                className="flex items-center justify-between px-5 py-3"
                style={{ borderBottom: "1px solid #1e2d4a" }}
              >
                <h2 className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
                  Security Events
                </h2>
                <span className="text-xs" style={{ color: "#4a6180" }}>
                  {securityEvents.length} events
                </span>
              </div>

              {error && (
                <div className="px-5 py-4" role="alert">
                  <p className="text-sm" style={{ color: "#ff4757" }}>
                    {error}
                  </p>
                </div>
              )}

              {loading && (
                <div className="px-5 py-4 space-y-3" aria-label="Loading">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <div key={i} aria-hidden="true">
                      <div className="skeleton h-4 w-32 rounded mb-2" />
                      <div className="skeleton h-3 w-full rounded" />
                    </div>
                  ))}
                </div>
              )}

              {!loading && securityEvents.length === 0 && !error && (
                <div className="flex flex-col items-center justify-center py-12 text-center">
                  <Shield
                    className="mb-3 h-8 w-8"
                    style={{ color: "#00d68f" }}
                    aria-hidden="true"
                  />
                  <p className="text-sm font-medium" style={{ color: "#8fa3bf" }}>
                    No security events
                  </p>
                  <p className="mt-1 text-xs" style={{ color: "#2d4460" }}>
                    Guardian hasn&apos;t detected any threats yet.
                    Try evaluating a transaction with injection patterns.
                  </p>
                </div>
              )}

              {securityEvents.map((record) => {
                const tx = record.transaction;
                const dec = record.decision;
                const eventType = getSecurityEventType(dec.reason_codes);
                const securityCodes = dec.reason_codes.filter((c) =>
                  c.startsWith("SECURITY_")
                );
                const securityEvidence = dec.security.evidence;

                return (
                  <div
                    key={tx.request_id}
                    className="border-b px-5 py-4 last:border-b-0"
                    style={{ borderColor: "#1e2d4a" }}
                  >
                    <div className="flex items-start gap-3">
                      {/* Severity indicator */}
                      <div
                        className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded"
                        style={{
                          background: "rgba(255,71,87,0.1)",
                          border: "1px solid rgba(255,71,87,0.2)",
                        }}
                        aria-hidden="true"
                      >
                        {EVENT_ICONS[eventType] ?? <AlertTriangle className="h-4 w-4" style={{ color: "#ff4757" }} />}
                      </div>

                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <div className="flex items-center gap-2">
                            <span
                              className="text-xs font-semibold"
                              style={{ color: "#ff4757" }}
                            >
                              CRITICAL — {eventType}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <StatusBadge variant={dec.decision} />
                            <span className="text-xs" style={{ color: "#4a6180" }}>
                              {formatRelativeTime(dec.created_at)}
                            </span>
                          </div>
                        </div>

                        <div className="mt-1.5 grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
                          <div>
                            <span style={{ color: "#4a6180" }}>Agent: </span>
                            <span style={{ color: "#8fa3bf" }}>{tx.agent.name}</span>
                          </div>
                          <div>
                            <span style={{ color: "#4a6180" }}>Amount: </span>
                            <span style={{ color: "#8fa3bf" }}>
                              {formatCurrency(tx.amount.amount, tx.amount.currency)}
                            </span>
                          </div>
                          <div>
                            <span style={{ color: "#4a6180" }}>Merchant: </span>
                            <span style={{ color: "#8fa3bf" }}>{tx.merchant_name}</span>
                          </div>
                        </div>

                        {/* Security codes */}
                        <div className="mt-2 flex flex-wrap gap-1">
                          {securityCodes.map((code) => (
                            <span
                              key={code}
                              className="rounded px-1.5 py-0.5 text-xs font-medium"
                              style={{
                                background: "rgba(255,71,87,0.1)",
                                border: "1px solid rgba(255,71,87,0.2)",
                                color: "#ff4757",
                              }}
                              title={humanizeReasonCode(code)}
                            >
                              {code}
                            </span>
                          ))}
                        </div>

                        {/* Evidence */}
                        {securityEvidence.length > 0 && (
                          <div className="mt-2 space-y-1">
                            {securityEvidence.map((ev, i) => (
                              <div
                                key={i}
                                className="rounded p-2 text-xs"
                                style={{
                                  background: "rgba(255,71,87,0.05)",
                                  border: "1px solid rgba(255,71,87,0.15)",
                                }}
                              >
                                <div className="mb-0.5 font-medium" style={{ color: "#ff6b35" }}>
                                  Source: {String(ev.metadata?.source_type ?? ev.evidence_type)}
                                  {ev.metadata?.url != null && (
                                    <span style={{ color: "#4a6180" }}>
                                      {" "}— {String(ev.metadata.url)}
                                    </span>
                                  )}
                                </div>
                                <p style={{ color: "#8fa3bf" }}>&ldquo;{ev.source_text}&rdquo;</p>
                                {ev.metadata?.matched_patterns != null && Array.isArray(ev.metadata.matched_patterns) && (
                                  <div className="mt-1">
                                    <span style={{ color: "#4a6180" }}>Matched: </span>
                                    <span style={{ color: "#ff4757" }}>
                                      {(ev.metadata.matched_patterns as string[]).join(", ")}
                                    </span>
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </GlassCard>
          </div>
        </div>
      </div>
    </div>
  );
}
