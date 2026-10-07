"use client";

import { useEffect, useState } from "react";
import { api, ORG_ID } from "@/lib/api/client";
import type { PoliciesResponse, Evidence } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import GlassCard from "@/components/ui/GlassCard";
import EvidenceCard from "@/components/policies/EvidenceCard";
import { FileText, Search, RefreshCw, ChevronDown, ChevronRight } from "lucide-react";
import { formatDate } from "@/lib/utils/format";

export default function PoliciesPage() {
  const [policies, setPolicies] = useState<PoliciesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Evidence[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [expandedPolicy, setExpandedPolicy] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const data = await api.listPolicies(ORG_ID);
      setPolicies(data);
      setError(null);
      if (data.policies.length > 0) {
        setExpandedPolicy(`${data.policies[0].policy_id}:${data.policies[0].policy_version}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load policies");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    setSearchError(null);
    try {
      const results = await api.retrievePolicyEvidence(query, ORG_ID, 5);
      setSearchResults(results);
    } catch (err) {
      setSearchError(
        err instanceof Error ? err.message : "Search failed"
      );
    } finally {
      setSearching(false);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  return (
    <div className="min-h-screen">
      <TopBar
        title="Policy / RAG Explorer"
        subtitle="Explore the policy knowledge base used for transaction decisions"
      />

      <div className="px-6 py-6 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div>
            <p className="text-xs" style={{ color: "#4a6180" }}>
              Policies are retrieved via RAG (Retrieval-Augmented Generation) for each transaction evaluation.
            </p>
          </div>
          <button
            id="btn-refresh-policies"
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-50"
            style={{
              background: "#0f1629",
              border: "1px solid #1e2d4a",
              color: "#8fa3bf",
            }}
            aria-label="Refresh policies"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Refresh
          </button>
        </div>

        {/* RAG Search */}
        <GlassCard className="p-5">
          <h2 className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider" style={{ color: "#4a6180" }}>
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
            Retrieval Search (RAG)
          </h2>

          {/* Retrieval flow diagram */}
          <div
            className="mb-4 flex items-center gap-2 overflow-x-auto pb-1"
            aria-label="RAG retrieval pipeline"
          >
            {["Query", "→", "Policy Knowledge Base", "→", "Ranked Chunks", "→", "Evidence"].map((step, i) => (
              <span
                key={i}
                className="shrink-0 text-xs"
                style={{
                  color: step === "→" ? "#2d4460" : "#00b4ff",
                  fontWeight: step !== "→" ? 500 : 400,
                  background: step !== "→" ? "rgba(0,180,255,0.08)" : "transparent",
                  border: step !== "→" ? "1px solid rgba(0,180,255,0.15)" : "none",
                  padding: step !== "→" ? "2px 8px" : "0 2px",
                  borderRadius: step !== "→" ? "4px" : 0,
                }}
              >
                {step}
              </span>
            ))}
          </div>

          <div className="flex gap-2">
            <input
              id="policy-search-query"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="e.g., laptop purchase limit India"
              className="guardian-input flex-1"
              aria-label="Policy search query"
            />
            <button
              id="btn-search-policies"
              onClick={handleSearch}
              disabled={searching || !query.trim()}
              className="flex items-center gap-1.5 rounded px-4 py-2 text-xs font-semibold transition-all disabled:opacity-50"
              style={{
                background: "rgba(0,180,255,0.1)",
                border: "1px solid rgba(0,180,255,0.3)",
                color: "#00b4ff",
              }}
              aria-busy={searching}
              aria-label="Search policy knowledge base"
            >
              {searching ? (
                <div
                  className="h-3.5 w-3.5 animate-spin rounded-full"
                  style={{ border: "1.5px solid #1e2d4a", borderTopColor: "#00b4ff" }}
                  aria-hidden="true"
                />
              ) : (
                <Search className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {searching ? "Searching…" : "Search"}
            </button>
          </div>

          {searchError && (
            <p className="mt-2 text-xs" style={{ color: "#ff4757" }} role="alert">
              {searchError}
            </p>
          )}

          {searchResults !== null && (
            <div className="mt-4 space-y-2" aria-label="Search results" aria-live="polite">
              <div className="text-xs font-medium" style={{ color: "#4a6180" }}>
                {searchResults.length} evidence chunk{searchResults.length !== 1 ? "s" : ""} retrieved for: &ldquo;{query}&rdquo;
              </div>
              {searchResults.length === 0 ? (
                <p className="text-xs" style={{ color: "#2d4460" }}>
                  No policy chunks matched this query.
                </p>
              ) : (
                searchResults.map((ev, i) => (
                  <EvidenceCard key={i} evidence={ev} index={i} highlighted />
                ))
              )}
            </div>
          )}
        </GlassCard>

        {/* Policies list */}
        <div>
          <h2
            className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#4a6180" }}
          >
            <FileText className="h-3.5 w-3.5" aria-hidden="true" />
            Ingested Policies
            {policies && (
              <span
                className="rounded px-1.5 py-0.5 text-xs font-medium"
                style={{
                  background: "rgba(0,180,255,0.1)",
                  color: "#00b4ff",
                }}
              >
                {policies.policy_count}
              </span>
            )}
          </h2>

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

          {loading && (
            <div className="space-y-3" aria-label="Loading policies">
              {[1, 2].map((i) => (
                <div key={i} className="glass-card p-5" aria-hidden="true">
                  <div className="skeleton h-4 w-48 rounded mb-3" />
                  <div className="skeleton h-3 w-full rounded mb-2" />
                  <div className="skeleton h-3 w-3/4 rounded" />
                </div>
              ))}
            </div>
          )}

          {!loading && policies && policies.policies.length === 0 && (
            <GlassCard className="p-8 text-center">
              <FileText className="mx-auto mb-3 h-8 w-8" style={{ color: "#4a6180" }} aria-hidden="true" />
              <p className="text-sm" style={{ color: "#8fa3bf" }}>
                No policies ingested yet.
              </p>
            </GlassCard>
          )}

          {!loading && policies && (
            <div className="space-y-2" role="list" aria-label="Policy documents">
              {policies.policies.map((policy) => {
                const key = `${policy.policy_id}:${policy.policy_version}`;
                const expanded = expandedPolicy === key;
                return (
                  <GlassCard key={key} className="overflow-hidden" role="listitem">
                    {/* Policy header */}
                    <button
                      className="w-full px-5 py-4 text-left transition-colors"
                      onClick={() => setExpandedPolicy(expanded ? null : key)}
                      aria-expanded={expanded}
                      aria-controls={`policy-chunks-${key}`}
                    >
                      <div className="flex items-center justify-between gap-4">
                        <div className="flex items-center gap-3 min-w-0">
                          <div
                            className="flex h-8 w-8 shrink-0 items-center justify-center rounded"
                            style={{
                              background: "rgba(0,180,255,0.1)",
                              border: "1px solid rgba(0,180,255,0.2)",
                            }}
                            aria-hidden="true"
                          >
                            <FileText className="h-4 w-4" style={{ color: "#00b4ff" }} />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-semibold" style={{ color: "#e8edf5" }}>
                                {policy.policy_name}
                              </span>
                              <span
                                className="rounded px-1.5 py-0.5 text-xs font-medium"
                                style={{
                                  background: "rgba(0,180,255,0.1)",
                                  color: "#00b4ff",
                                }}
                              >
                                v{policy.policy_version}
                              </span>
                            </div>
                            <div className="mt-0.5 flex items-center gap-3 text-xs" style={{ color: "#4a6180" }}>
                              <span>{policy.chunk_count} chunk{policy.chunk_count !== 1 ? "s" : ""}</span>
                              <span>Scope: {policy.access_scope}</span>
                              {policy.effective_from && (
                                <span>From: {formatDate(policy.effective_from)}</span>
                              )}
                            </div>
                          </div>
                        </div>
                        {expanded ? (
                          <ChevronDown className="h-4 w-4 shrink-0" style={{ color: "#4a6180" }} aria-hidden="true" />
                        ) : (
                          <ChevronRight className="h-4 w-4 shrink-0" style={{ color: "#4a6180" }} aria-hidden="true" />
                        )}
                      </div>
                    </button>

                    {/* Chunks */}
                    {expanded && (
                      <div
                        id={`policy-chunks-${key}`}
                        className="px-5 pb-4 space-y-2"
                        style={{ borderTop: "1px solid #1e2d4a" }}
                      >
                        <div className="pt-3 text-xs font-medium" style={{ color: "#4a6180" }}>
                          Policy Chunks
                        </div>
                        {policy.chunks.map((chunk, i) => (
                          <div
                            key={chunk.id}
                            className="rounded p-3"
                            style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}
                          >
                            <div className="mb-1 flex items-center gap-2 text-xs">
                              <span
                                className="font-medium"
                                style={{ color: "#00b4ff" }}
                              >
                                § {chunk.section}
                              </span>
                              <span className="audit-hash" style={{ color: "#2d4460" }}>
                                {chunk.id.slice(0, 8)}
                              </span>
                            </div>
                            <p className="text-xs leading-relaxed" style={{ color: "#8fa3bf" }}>
                              {chunk.text}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </GlassCard>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
