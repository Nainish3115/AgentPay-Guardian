"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ORG_ID } from "@/lib/api/client";
import {
  Shield,
  LayoutDashboard,
  Activity,
  Zap,
  CheckSquare,
  AlertTriangle,
  FileText,
  ClipboardList,
  Settings,
  ChevronRight,
} from "lucide-react";

const NAV_ITEMS = [
  {
    label: "Overview",
    href: "/overview",
    icon: LayoutDashboard,
    description: "Dashboard & metrics",
  },
  {
    label: "Transaction Monitor",
    href: "/transactions",
    icon: Activity,
    description: "Live transaction feed",
  },
  {
    label: "Evaluate",
    href: "/evaluate",
    icon: Zap,
    description: "Test a transaction",
  },
  {
    label: "Approvals",
    href: "/approvals",
    icon: CheckSquare,
    description: "Human review queue",
  },
  {
    label: "Security Center",
    href: "/security",
    icon: AlertTriangle,
    description: "Threat intelligence",
  },
  {
    label: "Policy / RAG",
    href: "/policies",
    icon: FileText,
    description: "Policy knowledge base",
  },
  {
    label: "Audit Trail",
    href: "/audit",
    icon: ClipboardList,
    description: "Immutable audit log",
  },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside
      className="fixed left-0 top-0 z-40 flex h-screen w-56 flex-col"
      style={{
        background: "rgba(10, 15, 30, 0.95)",
        borderRight: "1px solid #1e2d4a",
        backdropFilter: "blur(12px)",
      }}
      aria-label="Main navigation"
    >
      {/* Logo */}
      <div
        className="flex items-center gap-3 px-4 py-5"
        style={{ borderBottom: "1px solid #1e2d4a" }}
      >
        <div
          className="flex h-8 w-8 items-center justify-center rounded-lg"
          style={{
            background: "linear-gradient(135deg, #00b4ff22, #7c3aed22)",
            border: "1px solid rgba(0,180,255,0.3)",
          }}
        >
          <Shield className="h-4 w-4" style={{ color: "#00b4ff" }} />
        </div>
        <div>
          <div
            className="text-sm font-semibold leading-tight"
            style={{ color: "#e8edf5" }}
          >
            AgentPay
          </div>
          <div
            className="text-xs font-medium"
            style={{ color: "#00b4ff", letterSpacing: "0.05em" }}
          >
            GUARDIAN
          </div>
        </div>
      </div>

      {/* Tenant context */}
      <div
        className="px-4 py-3"
        style={{ borderBottom: "1px solid #1e2d4a" }}
      >
        <div className="text-xs" style={{ color: "#4a6180" }}>
          Organization
        </div>
        <div
          className="mt-0.5 flex items-center gap-1.5 text-xs font-medium"
          style={{ color: "#8fa3bf" }}
        >
          <span
            className="inline-block h-1.5 w-1.5 rounded-full"
            style={{ background: "#00d68f" }}
          />
          {ORG_ID}
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-3" aria-label="Sidebar navigation">
        <ul className="space-y-0.5" role="list">
          {NAV_ITEMS.map((item) => {
            const active =
              pathname === item.href ||
              (item.href !== "/overview" && pathname.startsWith(item.href));
            const Icon = item.icon;

            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="nav-item"
                  style={
                    active
                      ? {
                          background: "rgba(0,180,255,0.1)",
                          color: "#00b4ff",
                          border: "1px solid rgba(0,180,255,0.2)",
                        }
                      : {}
                  }
                  aria-current={active ? "page" : undefined}
                  title={item.description}
                >
                  <Icon
                    className="h-4 w-4 shrink-0"
                    aria-hidden="true"
                  />
                  <span className="flex-1">{item.label}</span>
                  {active && (
                    <ChevronRight
                      className="h-3 w-3 opacity-50"
                      aria-hidden="true"
                    />
                  )}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Footer */}
      <div
        className="px-3 py-3"
        style={{ borderTop: "1px solid #1e2d4a" }}
      >
        <Link
          href="/settings"
          className="nav-item"
          title="Settings"
        >
          <Settings className="h-4 w-4" aria-hidden="true" />
          Settings
        </Link>
        <div
          className="mt-3 px-2 text-xs"
          style={{ color: "#2d4460" }}
        >
          v0.1.0 · Decision Engine v0.2
        </div>
      </div>
    </aside>
  );
}
