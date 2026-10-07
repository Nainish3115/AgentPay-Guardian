"use client";

import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import GlassCard from "./GlassCard";

interface MetricCardProps {
  label: string;
  value: number | string;
  icon: ReactNode;
  color?: string;
  trend?: "up" | "down" | "neutral";
  loading?: boolean;
  description?: string;
}

export default function MetricCard({
  label,
  value,
  icon,
  color = "#00b4ff",
  loading = false,
  description,
}: MetricCardProps) {
  const [displayed, setDisplayed] = useState(0);
  const target = typeof value === "number" ? value : 0;
  const isNumeric = typeof value === "number";
  const frameRef = useRef<number>(0);

  useEffect(() => {
    if (!isNumeric || loading) return;
    const duration = 800;
    const start = performance.now();
    const startVal = 0;

    const animate = (now: number) => {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      // ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplayed(Math.round(startVal + (target - startVal) * eased));
      if (progress < 1) {
        frameRef.current = requestAnimationFrame(animate);
      }
    };

    frameRef.current = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frameRef.current);
  }, [target, isNumeric, loading]);

  return (
    <GlassCard className="p-5 transition-all duration-200">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium" style={{ color: "#4a6180" }}>
            {label}
          </p>
          <div className="mt-2">
            {loading ? (
              <div
                className="skeleton h-8 w-16 rounded"
                aria-hidden="true"
              />
            ) : (
              <span
                className="text-2xl font-semibold counter-animate tabular-nums"
                style={{ color: "#e8edf5" }}
                aria-label={`${label}: ${isNumeric ? displayed : value}`}
              >
                {isNumeric ? displayed.toLocaleString() : value}
              </span>
            )}
          </div>
          {description && (
            <p className="mt-1 text-xs" style={{ color: "#2d4460" }}>
              {description}
            </p>
          )}
        </div>
        <div
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg"
          style={{
            background: `${color}15`,
            border: `1px solid ${color}30`,
          }}
          aria-hidden="true"
        >
          <span style={{ color }}>{icon}</span>
        </div>
      </div>

      {/* Subtle accent line */}
      <div
        className="mt-4 h-px"
        style={{
          background: `linear-gradient(90deg, ${color}40, transparent)`,
        }}
        aria-hidden="true"
      />
    </GlassCard>
  );
}
