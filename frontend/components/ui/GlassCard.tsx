"use client";

import { type ReactNode } from "react";
import clsx from "clsx";

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  onClick?: () => void;
  style?: React.CSSProperties;
  as?: "div" | "article" | "section";
  role?: string;
  tabIndex?: number;
  "aria-label"?: string;
}

export default function GlassCard({
  children,
  className,
  hover = false,
  onClick,
  style,
  as: Tag = "div",
  role,
  tabIndex,
  "aria-label": ariaLabel,
}: GlassCardProps) {
  return (
    <Tag
      className={clsx(
        "glass-card",
        hover && "glass-card-hover cursor-pointer",
        className
      )}
      onClick={onClick}
      style={style}
      role={role}
      tabIndex={tabIndex}
      aria-label={ariaLabel}
    >
      {children}
    </Tag>
  );
}
