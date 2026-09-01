import { Activity, AlertTriangle, CheckCircle2, FileSearch, ShieldCheck, XCircle } from "lucide-react";

const decisions = [
  { id: "tx-1001", merchant: "Example Electronics", amount: "₹72,000", decision: "ALLOW", risk: "LOW" },
  { id: "tx-1002", merchant: "Example Electronics", amount: "₹78,000", decision: "HUMAN_APPROVAL_REQUIRED", risk: "MEDIUM" },
  { id: "tx-1003", merchant: "Unknown Merchant", amount: "₹95,000", decision: "DENY", risk: "CRITICAL" },
];

function decisionStyle(decision: string) {
  if (decision === "ALLOW") return "text-mint bg-emerald-50 border-emerald-200";
  if (decision === "DENY") return "text-rose bg-red-50 border-red-200";
  return "text-amber bg-amber-50 border-amber-200";
}

export default function Dashboard() {
  return (
    <main className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-7 w-7 text-mint" />
            <div>
              <h1 className="text-xl font-semibold tracking-normal">AgentPay Guardian</h1>
              <p className="text-sm text-steel">Security and policy decisions for autonomous financial agents</p>
            </div>
          </div>
          <nav className="hidden items-center gap-5 text-sm text-steel md:flex">
            <a href="/dashboard">Dashboard</a>
            <a href="/transactions">Transactions</a>
            <a href="/approvals">Approvals</a>
            <a href="/audit">Audit</a>
          </nav>
        </div>
      </header>

      <section className="mx-auto grid max-w-7xl gap-5 px-6 py-6 md:grid-cols-4">
        {[
          ["Allowed", "128", CheckCircle2, "text-mint"],
          ["Denied", "19", XCircle, "text-rose"],
          ["Human approval", "31", AlertTriangle, "text-amber"],
          ["Security events", "7", Activity, "text-ink"],
        ].map(([label, value, Icon, color]) => (
          <div key={label as string} className="rounded border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-steel">{label as string}</span>
              <Icon className={`h-5 w-5 ${color as string}`} />
            </div>
            <div className="mt-3 text-2xl font-semibold">{value as string}</div>
          </div>
        ))}
      </section>

      <section className="mx-auto grid max-w-7xl gap-6 px-6 pb-8 lg:grid-cols-[1.4fr_0.8fr]">
        <div className="rounded border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-4">
            <h2 className="text-base font-semibold">Recent Decisions</h2>
          </div>
          <div className="divide-y divide-slate-100">
            {decisions.map((decision) => (
              <div key={decision.id} className="grid gap-3 px-5 py-4 md:grid-cols-[1fr_120px_190px_90px] md:items-center">
                <div>
                  <div className="font-medium">{decision.merchant}</div>
                  <div className="text-sm text-steel">{decision.id}</div>
                </div>
                <div className="font-medium">{decision.amount}</div>
                <span className={`w-fit rounded border px-2 py-1 text-xs font-semibold ${decisionStyle(decision.decision)}`}>
                  {decision.decision}
                </span>
                <div className="text-sm text-steel">{decision.risk}</div>
              </div>
            ))}
          </div>
        </div>

        <aside className="rounded border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-4">
            <h2 className="text-base font-semibold">Evidence Snapshot</h2>
          </div>
          <div className="space-y-4 p-5">
            <div className="flex gap-3">
              <FileSearch className="mt-1 h-5 w-5 text-mint" />
              <div>
                <div className="font-medium">Corporate Purchasing Policy v4.2</div>
                <p className="text-sm leading-6 text-steel">
                  Section 4.1 permits approved work equipment purchases in India up to ₹80,000.
                </p>
              </div>
            </div>
            <div className="border-t border-slate-100 pt-4 text-sm text-steel">
              Final payment execution is blocked unless the decision engine returns ALLOW.
            </div>
          </div>
        </aside>
      </section>
    </main>
  );
}

