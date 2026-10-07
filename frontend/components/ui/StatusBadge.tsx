"use client";

import type { Decision, ApprovalStatus } from "@/lib/api/types";
import clsx from "clsx";

type BadgeVariant =
  | Decision
  | ApprovalStatus
  | "PASS"
  | "FAIL"
  | "AMBIGUOUS"
  | "INFO"
  | "SECURITY";

interface StatusBadgeProps {
  variant: BadgeVariant;
  label?: string;
  size?: "sm" | "md";
  className?: string;
}

const VARIANT_CONFIG: Record<
  BadgeVariant,
  { className: string; label: string }
> = {
  ALLOW: { className: "badge-allow", label: "ALLOW" },
  DENY: { className: "badge-deny", label: "DENY" },
  HUMAN_APPROVAL_REQUIRED: { className: "badge-human", label: "REVIEW" },
  PENDING: { className: "badge-pending", label: "PENDING" },
  APPROVED: { className: "badge-allow", label: "APPROVED" },
  DENIED: { className: "badge-deny", label: "DENIED" },
  EXPIRED: { className: "badge-info", label: "EXPIRED" },
  CANCELLED: { className: "badge-deny", label: "CANCELLED" },
  PASS: { className: "badge-allow", label: "PASS" },
  FAIL: { className: "badge-deny", label: "FAIL" },
  AMBIGUOUS: { className: "badge-pending", label: "AMBIGUOUS" },
  INFO: { className: "badge-info", label: "INFO" },
  SECURITY: { className: "badge-deny", label: "SECURITY" },
};

export default function StatusBadge({
  variant,
  label,
  size = "sm",
  className,
}: StatusBadgeProps) {
  const config = VARIANT_CONFIG[variant] ?? {
    className: "badge-info",
    label: variant,
  };

  return (
    <span
      className={clsx(
        config.className,
        "inline-flex items-center font-semibold rounded tracking-wide",
        size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm",
        className
      )}
      role="status"
      aria-label={label ?? config.label}
    >
      {label ?? config.label}
    </span>
  );
}
