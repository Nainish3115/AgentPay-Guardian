"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import { Shield, Wifi, WifiOff } from "lucide-react";

interface TopBarProps {
  title: string;
  subtitle?: string;
}

export default function TopBar({ title, subtitle }: TopBarProps) {
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let mounted = true;
    const check = async () => {
      try {
        await api.health();
        if (mounted) setOnline(true);
      } catch {
        if (mounted) setOnline(false);
      }
    };
    check();
    const interval = setInterval(check, 30000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <header
      className="sticky top-0 z-30 flex h-14 items-center justify-between px-6"
      style={{
        background: "rgba(10, 15, 30, 0.9)",
        borderBottom: "1px solid #1e2d4a",
        backdropFilter: "blur(12px)",
      }}
    >
      <div>
        <h1
          className="text-sm font-semibold"
          style={{ color: "#e8edf5" }}
        >
          {title}
        </h1>
        {subtitle && (
          <p className="text-xs" style={{ color: "#4a6180" }}>
            {subtitle}
          </p>
        )}
      </div>

      <div className="flex items-center gap-4">
        {/* System status */}
        <div className="flex items-center gap-2">
          {online === null ? (
            <span className="text-xs" style={{ color: "#4a6180" }}>
              Connecting…
            </span>
          ) : online ? (
            <>
              <span
                className="inline-block h-1.5 w-1.5 rounded-full animate-pulse"
                style={{ background: "#00d68f" }}
                aria-hidden="true"
              />
              <span className="text-xs font-medium" style={{ color: "#00d68f" }}>
                SYSTEM OPERATIONAL
              </span>
              <Wifi className="h-3.5 w-3.5" style={{ color: "#4a6180" }} aria-hidden="true" />
            </>
          ) : (
            <>
              <span
                className="inline-block h-1.5 w-1.5 rounded-full"
                style={{ background: "#ff4757" }}
                aria-hidden="true"
              />
              <span className="text-xs font-medium" style={{ color: "#ff4757" }}>
                BACKEND UNAVAILABLE
              </span>
              <WifiOff className="h-3.5 w-3.5" style={{ color: "#ff4757" }} aria-hidden="true" />
            </>
          )}
        </div>

        {/* User context */}
        <div
          className="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold"
          style={{
            background: "rgba(0,180,255,0.1)",
            border: "1px solid rgba(0,180,255,0.25)",
            color: "#00b4ff",
          }}
          title="Guardian Admin"
          aria-label="User: Guardian Admin"
        >
          GA
        </div>
      </div>
    </header>
  );
}
