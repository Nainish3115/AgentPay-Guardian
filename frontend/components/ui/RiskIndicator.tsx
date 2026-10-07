"use client";

import type { RiskLevel } from "@/lib/api/types";
import { getRiskColor } from "@/lib/utils/format";

interface RiskIndicatorProps {
  level: RiskLevel;
  score?: number;
  showLabel?: boolean;
  size?: "sm" | "md" | "lg";
}

export default function RiskIndicator({
  level,
  score,
  showLabel = true,
  size = "sm",
}: RiskIndicatorProps) {
  const color = getRiskColor(level);
  const barWidth = score !== undefined ? `${Math.round(score * 100)}%` : undefined;

  const dotSize =
    size === "sm" ? "h-1.5 w-1.5" : size === "md" ? "h-2 w-2" : "h-2.5 w-2.5";
  const textSize =
    size === "sm" ? "text-xs" : size === "md" ? "text-sm" : "text-base";

  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        <span
          className={`inline-block rounded-full ${dotSize} shrink-0`}
          style={{ background: color }}
          aria-hidden="true"
        />
        {showLabel && (
          <span
            className={`font-semibold ${textSize} tabular-nums`}
            style={{ color }}
          >
            {level}
          </span>
        )}
        {score !== undefined && (
          <span className={`${textSize}`} style={{ color: "#4a6180" }}>
            ({Math.round(score * 100)}%)
          </span>
        )}
      </div>
      {barWidth && (
        <div
          className="h-0.5 w-full rounded-full overflow-hidden"
          style={{ background: "#1e2d4a" }}
          aria-hidden="true"
        >
          <div
            className="h-full rounded-full transition-all duration-700"
            style={{ width: barWidth, background: color }}
          />
        </div>
      )}
    </div>
  );
}
