"use client";

import { useEffect, useState } from "react";
import { api, ORG_ID } from "@/lib/api/client";
import type { AuditTrail, AuditEvent } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import GlassCard from "@/components/ui/GlassCard";
import { formatDateTime, truncateHash } from "@/lib/utils/format";
import { CheckCircle2, XCircle, Search, RefreshCw, Shield, ClipboardList } from "lucide-react";

const EVENT_COLORS: Record<string, string> = {
  DECISION_CREATED: "#00b4ff",
  APPROVAL_CREATED: "#ffa726",
  APPROVAL_RESOLVED: "#00d68f",
  POLICY_INGESTED: "#7c3aed",
};

function AuditEventRow({ event, index, isLast }: { event: AuditEvent; index: number; isLast: boolean }) {
  const color = EVENT_COLORS[event.event_type] ?? "#8fa3bf";

  return (
    <div className="flex gap-3" role="listitem" aria-label={`Audit event ${index + 1}: ${event.event_type}`}>
      {/* Timeline connector */}
      <div className="flex flex-col items-center">
        <div
          className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold"
          style={{
            background: `${color}15`,
            border: `1px solid ${color}40`,
          }}
          aria-hidden="true"
        >
          <span style={{ color, fontSize: 8 }}>{index + 1}</span>
        </div>
        {!isLast && (
          <div
            className="mt-1 w-px flex-1"
            style={{ background: `${color}20`, minHeight: 24 }}
            aria-hidden="true"
          />
        )}
      </div>

      {/* Content */}
      <div className={`flex-1 pb-4 min-w-0 ${isLast ? "pb-0" : ""}`}>
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <div className="flex items-center gap-2">
            <span
              className="text-xs font-semibold"
              style={{ color }}
            >
              {event.event_type}
            </span>
            <span
              className="rounded px-1.5 py-0.5 text-xs"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
                color: "#4a6180",
              }}
            >
              {event.entity_type}
            </span>
          </div>
          <span className="text-xs" style={{ color: "#4a6180" }}>
            {formatDateTime(event.timestamp)}
          </span>
        </div>

        <div className="mt-1.5 grid grid-cols-1 gap-1 sm:grid-cols-2">
          <div className="text-xs">
            <span style={{ color: "#2d4460" }}>Entity: </span>
            <span className="audit-hash">{truncateHash(event.entity_id)}</span>
          </div>
          <div className="text-xs">
            <span style={{ color: "#2d4460" }}>Hash: </span>
            <span className="audit-hash">{truncateHash(event.event_hash)}</span>
          </div>
          <div className="text-xs">
            <span style={{ color: "#2d4460" }}>Prev: </span>
            <span className="audit-hash">
              {event.previous_event_hash ? truncateHash(event.previous_event_hash) : "GENESIS"}
            </span>
          </div>
          <div className="text-xs">
            <span style={{ color: "#2d4460" }}>Payload: </span>
            <span className="audit-hash">{truncateHash(event.payload_hash)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AuditPage() {
  const [audit, setAudit] = useState<AuditTrail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [eventTypeFilter, setEventTypeFilter] = useState<string>("ALL");

  const load = async () => {
    try {
      const data = await api.getAudit(ORG_ID);
      setAudit(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load audit trail");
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

  // Get unique event types
  const eventTypes = audit
    ? ["ALL", ...Array.from(new Set(audit.events.map((e) => e.event_type)))]
    : ["ALL"];

  // Filter events
  const filteredEvents: AuditEvent[] = audit
    ? audit.events
        .filter((e) => {
          if (eventTypeFilter !== "ALL" && e.event_type !== eventTypeFilter) return false;
          if (search.trim()) {
            const q = search.toLowerCase();
            return (
              e.event_type.toLowerCase().includes(q) ||
              e.entity_id.toLowerCase().includes(q) ||
              e.event_hash.toLowerCase().includes(q)
            );
          }
          return true;
        })
        .reverse() // Newest first
    : [];

  return (
    <div className="min-h-screen">
      <TopBar
        title="Audit Trail"
        subtitle="Immutable cryptographic audit log of all Guardian decisions"
      />

      <div className="px-6 py-6 space-y-4">
        {/* Chain integrity banner */}
        {audit && (
          <div
            className="flex items-center justify-between rounded-lg px-5 py-3"
            style={
              audit.chain_verified
                ? {
                    background: "rgba(0,214,143,0.08)",
                    border: "1px solid rgba(0,214,143,0.2)",
                  }
                : {
                    background: "rgba(255,71,87,0.08)",
                    border: "1px solid rgba(255,71,87,0.2)",
                  }
            }
            role="status"
            aria-live="polite"
          >
            <div className="flex items-center gap-3">
              {audit.chain_verified ? (
                <CheckCircle2 className="h-5 w-5 shrink-0" style={{ color: "#00d68f" }} aria-hidden="true" />
              ) : (
                <XCircle className="h-5 w-5 shrink-0" style={{ color: "#ff4757" }} aria-hidden="true" />
              )}
              <div>
                <span
                  className="text-sm font-semibold"
                  style={{ color: audit.chain_verified ? "#00d68f" : "#ff4757" }}
                >
                  AUDIT INTEGRITY{" "}
                  {audit.chain_verified ? "✓ VERIFIED" : "✕ CHAIN BROKEN"}
                </span>
                <p className="text-xs" style={{ color: "#4a6180" }}>
                  {audit.event_count} events in the audit chain for {audit.organization_id}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4" style={{ color: "#4a6180" }} aria-hidden="true" />
              <span className="text-xs" style={{ color: "#4a6180" }}>
                Cryptographically chained
              </span>
            </div>
          </div>
        )}

        {/* Filters */}
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-2 flex-wrap">
            {eventTypes.map((type) => {
              const active = eventTypeFilter === type;
              return (
                <button
                  key={type}
                  id={`filter-audit-${type.toLowerCase()}`}
                  onClick={() => setEventTypeFilter(type)}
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
                  {type === "ALL" ? "All Events" : type.replace(/_/g, " ")}
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            <div className="relative">
              <Search
                className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2"
                style={{ color: "#4a6180" }}
                aria-hidden="true"
              />
              <input
                id="search-audit"
                type="search"
                placeholder="Search by hash, ID…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="guardian-input pl-8"
                style={{ width: 200 }}
                aria-label="Search audit events"
              />
            </div>
            <button
              id="btn-refresh-audit"
              onClick={handleRefresh}
              disabled={refreshing}
              className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
              style={{
                background: "#0f1629",
                border: "1px solid #1e2d4a",
                color: "#8fa3bf",
              }}
              aria-label="Refresh audit trail"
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

        {/* Timeline */}
        <GlassCard className="p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2
              className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
              style={{ color: "#4a6180" }}
            >
              <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" />
              Audit Timeline
            </h2>
            <span className="text-xs" style={{ color: "#4a6180" }}>
              {filteredEvents.length} event{filteredEvents.length !== 1 ? "s" : ""}
            </span>
          </div>

          {loading && (
            <div className="space-y-4" aria-label="Loading audit events">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="flex gap-3" aria-hidden="true">
                  <div className="skeleton h-6 w-6 rounded-full shrink-0" />
                  <div className="flex-1 space-y-2">
                    <div className="skeleton h-4 w-32 rounded" />
                    <div className="skeleton h-3 w-full rounded" />
                  </div>
                </div>
              ))}
            </div>
          )}

          {!loading && filteredEvents.length === 0 && !error && (
            <div className="flex flex-col items-center justify-center py-10 text-center">
              <ClipboardList className="mb-3 h-8 w-8" style={{ color: "#4a6180" }} aria-hidden="true" />
              <p className="text-sm font-medium" style={{ color: "#8fa3bf" }}>
                No audit events yet
              </p>
              <p className="mt-1 text-xs" style={{ color: "#2d4460" }}>
                Evaluate some transactions to generate audit events.
              </p>
            </div>
          )}

          {!loading && filteredEvents.length > 0 && (
            <div role="list" aria-label="Audit events timeline">
              {filteredEvents.map((event, i) => (
                <AuditEventRow
                  key={event.event_hash}
                  event={event}
                  index={audit ? audit.events.length - i : 0}
                  isLast={i === filteredEvents.length - 1}
                />
              ))}
            </div>
          )}
        </GlassCard>

        {/* How it works */}
        <GlassCard className="p-5">
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider" style={{ color: "#4a6180" }}>
            Audit Chain Security
          </h3>
          <div className="grid gap-3 sm:grid-cols-3 text-xs">
            {[
              {
                title: "Cryptographic Chaining",
                desc: "Each event hash includes the previous event hash, creating a tamper-evident chain.",
                color: "#00b4ff",
              },
              {
                title: "Payload Hashing",
                desc: "The payload of each decision is separately hashed so data integrity can be verified independently.",
                color: "#7c3aed",
              },
              {
                title: "Chain Verification",
                desc: "Guardian verifies the entire chain on demand, detecting any insertion, deletion, or modification.",
                color: "#00d68f",
              },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded p-3"
                style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}
              >
                <div className="mb-1 font-semibold" style={{ color: item.color }}>
                  {item.title}
                </div>
                <p style={{ color: "#4a6180" }}>{item.desc}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
