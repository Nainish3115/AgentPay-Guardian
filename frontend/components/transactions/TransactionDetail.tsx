"use client";

import type { TransactionRecord } from "@/lib/api/types";
import StatusBadge from "@/components/ui/StatusBadge";
import RiskIndicator from "@/components/ui/RiskIndicator";
import DecisionPipeline from "@/components/visualization/DecisionPipeline";
import GlassCard from "@/components/ui/GlassCard";
import {
  formatCurrency,
  formatDateTime,
  truncateHash,
  formatConfidence,
  humanizeReasonCode,
} from "@/lib/utils/format";
import { getDecisionColor } from "@/lib/utils/format";
import { Hash, User, Cpu, Building, ShieldCheck } from "lucide-react";

interface TransactionDetailProps {
  record: TransactionRecord;
}

function DetailRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 py-2">
      <span className="text-xs shrink-0" style={{ color: "#4a6180" }}>
        {label}
      </span>
      <span className="text-xs text-right font-medium" style={{ color: "#e8edf5" }}>
        {value}
      </span>
    </div>
  );
}

export default function TransactionDetail({ record }: TransactionDetailProps) {
  const { transaction: tx, decision: dec } = record;
  const decisionColor = getDecisionColor(dec.decision);

  return (
    <div className="space-y-4">
      {/* Decision Banner */}
      <GlassCard className="overflow-hidden">
        <div
          className="flex items-center gap-4 p-6"
          style={{
            background: `linear-gradient(135deg, ${decisionColor}10 0%, transparent 60%)`,
            borderBottom: `1px solid ${decisionColor}25`,
          }}
        >
          <div
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full"
            style={{
              background: `${decisionColor}15`,
              border: `2px solid ${decisionColor}40`,
            }}
          >
            <ShieldCheck
              className="h-6 w-6"
              style={{ color: decisionColor }}
              aria-hidden="true"
            />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 flex-wrap">
              <StatusBadge variant={dec.decision} size="md" />
              <span
                className="text-xl font-semibold tabular-nums"
                style={{ color: "#e8edf5" }}
              >
                {formatCurrency(tx.amount.amount, tx.amount.currency)}
              </span>
              <RiskIndicator level={dec.risk_level} score={dec.risk_score} />
            </div>
            <p className="mt-1 text-sm" style={{ color: "#8fa3bf" }}>
              {dec.summary}
            </p>
          </div>
          <div className="text-right shrink-0">
            <div className="text-xs" style={{ color: "#4a6180" }}>
              Confidence
            </div>
            <div
              className="text-lg font-semibold"
              style={{ color: decisionColor }}
            >
              {formatConfidence(dec.confidence)}
            </div>
          </div>
        </div>
      </GlassCard>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Transaction Info */}
        <GlassCard className="p-5">
          <h3
            className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#4a6180" }}
          >
            <Building className="h-3.5 w-3.5" aria-hidden="true" />
            Transaction Details
          </h3>
          <div style={{ borderTop: "1px solid #1e2d4a" }}>
            <DetailRow label="ID" value={
              <span className="audit-hash">{truncateHash(tx.request_id)}</span>
            } />
            <DetailRow label="Merchant" value={tx.merchant_name} />
            <DetailRow label="Category" value={tx.merchant_category} />
            <DetailRow label="Country" value={tx.merchant_country} />
            <DetailRow label="Action" value={tx.action} />
            <DetailRow label="Amount" value={formatCurrency(tx.amount.amount, tx.amount.currency)} />
            <DetailRow label="Created" value={formatDateTime(tx.created_at)} />
          </div>

          {tx.items.length > 0 && (
            <div className="mt-4">
              <div className="mb-2 text-xs font-medium" style={{ color: "#4a6180" }}>
                Items
              </div>
              {tx.items.map((item, i) => (
                <div
                  key={i}
                  className="flex items-center justify-between rounded py-1.5 px-2 text-xs"
                  style={{ background: "#0f1629" }}
                >
                  <span style={{ color: "#8fa3bf" }}>{item.name}</span>
                  <span style={{ color: "#e8edf5" }}>
                    {item.quantity} × {formatCurrency(item.unit_price, tx.amount.currency)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </GlassCard>

        {/* Actor Info */}
        <GlassCard className="p-5">
          <h3
            className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#4a6180" }}
          >
            <User className="h-3.5 w-3.5" aria-hidden="true" />
            Actors
          </h3>
          <div style={{ borderTop: "1px solid #1e2d4a" }}>
            <DetailRow label="User" value={tx.user.name} />
            <DetailRow label="User Email" value={tx.user.email} />
            <DetailRow label="User Role" value={tx.user.role} />
          </div>
          <div className="mt-3" style={{ borderTop: "1px solid #1e2d4a" }}>
            <div className="mb-1 mt-2 flex items-center gap-1.5 text-xs font-medium" style={{ color: "#8fa3bf" }}>
              <Cpu className="h-3 w-3" aria-hidden="true" />
              AI Agent
            </div>
            <DetailRow label="Name" value={tx.agent.name} />
            <DetailRow label="Type" value={tx.agent.agent_type} />
            <DetailRow label="Trust Level" value={tx.agent.trust_level} />
          </div>

          {/* Intent */}
          {tx.original_user_intent && (
            <div className="mt-4 rounded p-3" style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}>
              <div className="mb-1 text-xs font-medium" style={{ color: "#4a6180" }}>
                Original User Intent
              </div>
              <p className="text-xs leading-relaxed" style={{ color: "#8fa3bf" }}>
                &ldquo;{tx.original_user_intent}&rdquo;
              </p>
            </div>
          )}
        </GlassCard>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Decision Pipeline */}
        <GlassCard className="p-5">
          <h3
            className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#4a6180" }}
          >
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Decision Pipeline
          </h3>
          <DecisionPipeline result={dec} />
        </GlassCard>

        {/* Evidence & Audit */}
        <div className="space-y-4">
          {/* Audit info */}
          <GlassCard className="p-5">
            <h3
              className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
              style={{ color: "#4a6180" }}
            >
              <Hash className="h-3.5 w-3.5" aria-hidden="true" />
              Audit Integrity
            </h3>
            <div style={{ borderTop: "1px solid #1e2d4a" }}>
              <DetailRow
                label="Audit Hash"
                value={
                  <span className="audit-hash">{truncateHash(dec.audit_hash)}</span>
                }
              />
              <DetailRow label="Decision Engine" value={dec.decision_version} />
              <DetailRow label="Evaluated" value={formatDateTime(dec.created_at)} />
            </div>

            {/* Reason codes */}
            {dec.reason_codes.length > 0 && (
              <div className="mt-4">
                <div className="mb-2 text-xs font-medium" style={{ color: "#4a6180" }}>
                  Reason Codes
                </div>
                <div className="flex flex-wrap gap-1">
                  {dec.reason_codes.map((code) => (
                    <span
                      key={code}
                      className="rounded px-2 py-0.5 text-xs"
                      style={{
                        background: "#0f1629",
                        border: "1px solid #1e2d4a",
                        color: "#8fa3bf",
                      }}
                      title={humanizeReasonCode(code)}
                    >
                      {code}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </GlassCard>

          {/* Evidence */}
          {dec.evidence.length > 0 && (
            <GlassCard className="p-5">
              <h3
                className="mb-3 text-xs font-semibold uppercase tracking-wider"
                style={{ color: "#4a6180" }}
              >
                Policy Evidence
              </h3>
              <div className="space-y-2">
                {dec.evidence.slice(0, 3).map((ev, i) => (
                  <div
                    key={i}
                    className="rounded p-3"
                    style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}
                  >
                    <div className="mb-1 flex items-center justify-between">
                      <span className="text-xs font-medium" style={{ color: "#00b4ff" }}>
                        {ev.metadata?.policy != null ? String(ev.metadata.policy) : ev.evidence_type}
                      </span>
                      <span className="text-xs" style={{ color: "#4a6180" }}>
                        {Math.round(ev.relevance_score * 100)}% match
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed" style={{ color: "#8fa3bf" }}>
                      {ev.source_text}
                    </p>
                  </div>
                ))}
              </div>
            </GlassCard>
          )}
        </div>
      </div>

      {/* Human summary */}
      {dec.human_summary && (
        <GlassCard className="p-5">
          <h3
            className="mb-3 text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#4a6180" }}
          >
            Guardian Explanation
          </h3>
          <p className="text-sm leading-relaxed" style={{ color: "#8fa3bf" }}>
            {dec.human_summary}
          </p>
        </GlassCard>
      )}
    </div>
  );
}
