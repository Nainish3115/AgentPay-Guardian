"use client";

import type { EvaluationResponse, ComponentResult } from "@/lib/api/types";
import { getStatusColor, getStatusIcon } from "@/lib/utils/format";
import clsx from "clsx";

interface DecisionPipelineProps {
  result: EvaluationResponse;
  compact?: boolean;
}

interface StageProps {
  label: string;
  status: string;
  summary: string;
  reason_codes: string[];
  compact?: boolean;
  index: number;
  isLast?: boolean;
}

function PipelineStage({
  label,
  status,
  summary,
  reason_codes,
  compact,
  index,
  isLast,
}: StageProps) {
  const color = getStatusColor(status);
  const icon = getStatusIcon(status);

  return (
    <div
      className="flex gap-3"
      style={{ animationDelay: `${index * 80}ms` }}
    >
      {/* Status icon + connector */}
      <div className="flex flex-col items-center">
        <div
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold"
          style={{
            background: `${color}15`,
            border: `1px solid ${color}40`,
            color,
          }}
          aria-label={`${label}: ${status}`}
        >
          {icon}
        </div>
        {!isLast && (
          <div
            className="mt-1 w-px flex-1"
            style={{ background: `${color}25`, minHeight: 20 }}
            aria-hidden="true"
          />
        )}
      </div>

      {/* Content */}
      <div className={clsx("flex-1", !isLast && "pb-4")}>
        <div className="flex items-center gap-2">
          <span
            className="text-xs font-semibold uppercase tracking-wider"
            style={{ color: "#8fa3bf" }}
          >
            {label}
          </span>
          <span
            className="text-xs font-semibold"
            style={{ color }}
          >
            {status}
          </span>
        </div>
        {!compact && (
          <p className="mt-1 text-xs leading-relaxed" style={{ color: "#4a6180" }}>
            {summary}
          </p>
        )}
        {!compact && reason_codes.length > 0 && (
          <div className="mt-1.5 flex flex-wrap gap-1">
            {reason_codes.map((code) => (
              <span
                key={code}
                className="rounded px-1.5 py-0.5 text-xs font-medium"
                style={{
                  background: `${color}10`,
                  color: `${color}cc`,
                  border: `1px solid ${color}20`,
                }}
              >
                {code}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function DecisionPipeline({
  result,
  compact = false,
}: DecisionPipelineProps) {
  const stages = [
    {
      label: "Authorization",
      component: result.authorization,
      key: "authorization",
    },
    {
      label: "Policy / RAG",
      component: result.policy,
      key: "policy",
    },
    {
      label: "Intent",
      component: result.intent,
      key: "intent",
    },
    {
      label: "Security",
      component: result.security,
      key: "security",
    },
  ];

  const riskColor =
    result.risk_level === "LOW"
      ? "#00d68f"
      : result.risk_level === "MEDIUM"
      ? "#ffa726"
      : result.risk_level === "HIGH"
      ? "#ff6b35"
      : "#ff4757";

  return (
    <div className="space-y-0" role="list" aria-label="Decision pipeline stages">
      {stages.map((stage, i) => (
        <PipelineStage
          key={stage.key}
          index={i}
          label={stage.label}
          status={stage.component.status}
          summary={stage.component.summary}
          reason_codes={stage.component.reason_codes}
          compact={compact}
          isLast={i === stages.length - 1}
        />
      ))}

      {/* Risk assessment */}
      <div className="flex gap-3 pt-1">
        <div className="flex flex-col items-center">
          <div
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold"
            style={{
              background: `${riskColor}15`,
              border: `1px solid ${riskColor}40`,
              color: riskColor,
            }}
          >
            ◈
          </div>
        </div>
        <div className="flex-1 pb-2">
          <div className="flex items-center gap-2">
            <span
              className="text-xs font-semibold uppercase tracking-wider"
              style={{ color: "#8fa3bf" }}
            >
              Risk Assessment
            </span>
            <span className="text-xs font-semibold" style={{ color: riskColor }}>
              {result.risk_level}
            </span>
            <span className="text-xs" style={{ color: "#2d4460" }}>
              ({Math.round(result.risk_score * 100)}%)
            </span>
          </div>
          {!compact && result.risk_signals.length > 0 && (
            <div className="mt-1.5 flex flex-wrap gap-1">
              {result.risk_signals.map((signal, idx) => (
                <span
                  key={idx}
                  className="rounded px-1.5 py-0.5 text-xs"
                  style={{
                    background: `${riskColor}10`,
                    color: `${riskColor}cc`,
                    border: `1px solid ${riskColor}20`,
                  }}
                >
                  {signal.signal_type}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
