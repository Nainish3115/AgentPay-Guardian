import TopBar from "@/components/layout/TopBar";
import GlassCard from "@/components/ui/GlassCard";
import { ORG_ID } from "@/lib/api/client";

export default function SettingsPage() {
  return (
    <div className="min-h-screen">
      <TopBar title="Settings" subtitle="System configuration" />
      <div className="px-6 py-6 space-y-4">
        <GlassCard className="p-5">
          <h2 className="mb-4 text-xs font-semibold uppercase tracking-wider" style={{ color: "#4a6180" }}>
            API Configuration
          </h2>
          <div className="space-y-3 text-sm">
            <div className="rounded p-3" style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}>
              <div className="text-xs font-medium mb-1" style={{ color: "#4a6180" }}>
                NEXT_PUBLIC_API_BASE_URL
              </div>
              <div className="audit-hash" style={{ color: "#8fa3bf" }}>
                {process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000 (default)"}
              </div>
            </div>
            <div className="rounded p-3" style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}>
              <div className="text-xs font-medium mb-1" style={{ color: "#4a6180" }}>
                NEXT_PUBLIC_ORG_ID
              </div>
              <div className="audit-hash" style={{ color: "#8fa3bf" }}>
                {ORG_ID}
              </div>
            </div>
          </div>
        </GlassCard>
        <GlassCard className="p-5">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider" style={{ color: "#4a6180" }}>
            Guardian Version
          </h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            {[
              { label: "Frontend", value: "v0.1.0" },
              { label: "Decision Engine", value: "v0.2" },
              { label: "API Version", value: "v1" },
              { label: "Phase", value: "4" },
            ].map(({ label, value }) => (
              <div key={label} className="rounded p-3" style={{ background: "#0f1629", border: "1px solid #1e2d4a" }}>
                <div style={{ color: "#4a6180" }}>{label}</div>
                <div className="mt-0.5 font-semibold" style={{ color: "#e8edf5" }}>{value}</div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
