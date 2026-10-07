"use client";

import type { Evidence } from "@/lib/api/types";
import GlassCard from "@/components/ui/GlassCard";
import { FileText } from "lucide-react";

interface EvidenceCardProps {
  evidence: Evidence;
  index?: number;
  highlighted?: boolean;
}

export default function EvidenceCard({
  evidence,
  index = 0,
  highlighted = false,
}: EvidenceCardProps) {
  const meta = evidence.metadata;
  const relevancePercent = Math.round(evidence.relevance_score * 100);

  // Safely extract string values from unknown metadata
  const policyName = meta?.policy != null ? String(meta.policy) : null;
  const policyVersion = meta?.version != null ? String(meta.version) : null;
  const section = meta?.section != null ? String(meta.section) : null;
  const accessScope = meta?.access_scope != null ? String(meta.access_scope) : null;

  return (
    <GlassCard
      className="p-4 transition-all duration-200"
      style={
        highlighted
          ? {
              border: "1px solid rgba(0,180,255,0.3)",
              background: "rgba(0,180,255,0.05)",
            }
          : {}
      }
      aria-label={`Evidence ${index + 1}: ${evidence.evidence_type}`}
    >
      <div className="flex items-start gap-3">
        <div
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded"
          style={{
            background: "rgba(0,180,255,0.1)",
            border: "1px solid rgba(0,180,255,0.2)",
          }}
          aria-hidden="true"
        >
          <FileText className="h-3.5 w-3.5" style={{ color: "#00b4ff" }} />
        </div>

        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-center justify-between gap-2 mb-1">
            <div>
              {policyName && (
                <span
                  className="text-xs font-semibold"
                  style={{ color: "#00b4ff" }}
                >
                  {policyName}
                </span>
              )}
              {policyVersion && (
                <span
                  className="ml-1.5 text-xs"
                  style={{ color: "#4a6180" }}
                >
                  v{policyVersion}
                </span>
              )}
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              {/* Relevance bar */}
              <div
                className="h-1 w-16 overflow-hidden rounded-full"
                style={{ background: "#1e2d4a" }}
                aria-label={`Relevance: ${relevancePercent}%`}
                title={`${relevancePercent}% relevance`}
              >
                <div
                  className="h-full rounded-full transition-all duration-700"
                  style={{
                    width: `${relevancePercent}%`,
                    background:
                      relevancePercent >= 70
                        ? "#00b4ff"
                        : relevancePercent >= 40
                        ? "#ffa726"
                        : "#4a6180",
                  }}
                />
              </div>
              <span className="text-xs tabular-nums" style={{ color: "#4a6180" }}>
                {relevancePercent}%
              </span>
            </div>
          </div>

          {/* Section */}
          {section && (
            <div className="mb-1.5 text-xs font-medium" style={{ color: "#8fa3bf" }}>
              § {section}
            </div>
          )}

          {/* Evidence text */}
          <p
            className="text-xs leading-relaxed"
            style={{ color: "#6b8aab" }}
          >
            {evidence.source_text}
          </p>

          {/* Footer */}
          <div className="mt-2 flex items-center gap-3 text-xs" style={{ color: "#2d4460" }}>
            <span>Type: {evidence.evidence_type}</span>
            {accessScope && (
              <span>Scope: {accessScope}</span>
            )}
          </div>
        </div>
      </div>
    </GlassCard>
  );
}
