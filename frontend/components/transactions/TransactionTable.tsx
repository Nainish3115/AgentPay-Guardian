"use client";

import Link from "next/link";
import type { TransactionRecord } from "@/lib/api/types";
import StatusBadge from "@/components/ui/StatusBadge";
import RiskIndicator from "@/components/ui/RiskIndicator";
import {
  formatCurrency,
  formatRelativeTime,
  truncate,
} from "@/lib/utils/format";
import { ExternalLink } from "lucide-react";

interface TransactionTableProps {
  records: TransactionRecord[];
  loading?: boolean;
  limit?: number;
  showViewAll?: boolean;
}

function SkeletonRow() {
  return (
    <tr aria-hidden="true">
      {[1, 2, 3, 4, 5, 6, 7].map((i) => (
        <td key={i} className="px-4 py-3">
          <div className="skeleton h-4 rounded" style={{ width: `${60 + i * 8}%` }} />
        </td>
      ))}
    </tr>
  );
}

export default function TransactionTable({
  records,
  loading = false,
  limit,
  showViewAll = false,
}: TransactionTableProps) {
  const displayed = limit ? records.slice(0, limit) : records;

  return (
    <div className="overflow-hidden rounded-lg" style={{ border: "1px solid #1e2d4a" }}>
      <table
        className="w-full border-collapse"
        role="table"
        aria-label="Transaction records"
      >
        <thead>
          <tr style={{ background: "#0f1629", borderBottom: "1px solid #1e2d4a" }}>
            {[
              "Transaction",
              "Agent",
              "Merchant",
              "Amount",
              "Risk",
              "Decision",
              "Time",
            ].map((col) => (
              <th
                key={col}
                scope="col"
                className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider"
                style={{ color: "#4a6180" }}
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loading &&
            Array.from({ length: 5 }).map((_, i) => <SkeletonRow key={i} />)}

          {!loading && displayed.length === 0 && (
            <tr>
              <td colSpan={7} className="px-4 py-8 text-center">
                <p className="text-sm" style={{ color: "#4a6180" }}>
                  No transactions yet. Evaluate a transaction to get started.
                </p>
              </td>
            </tr>
          )}

          {!loading &&
            displayed.map((record) => {
              const tx = record.transaction;
              const dec = record.decision;
              return (
                <tr
                  key={tx.request_id}
                  className="transition-colors"
                  style={{ borderBottom: "1px solid #1e2d4a" }}
                  onMouseEnter={(e) =>
                    ((e.currentTarget as HTMLElement).style.background =
                      "#0f1629")
                  }
                  onMouseLeave={(e) =>
                    ((e.currentTarget as HTMLElement).style.background =
                      "transparent")
                  }
                >
                  {/* Transaction ID */}
                  <td className="px-4 py-3">
                    <div>
                      <Link
                        href={`/transactions/${tx.request_id}?org=${tx.organization_id}`}
                        className="flex items-center gap-1 text-xs font-medium transition-colors hover:text-blue-400"
                        style={{ color: "#00b4ff" }}
                        aria-label={`View transaction ${tx.request_id}`}
                      >
                        {truncate(tx.request_id, 12)}
                        <ExternalLink className="h-3 w-3 opacity-50" aria-hidden="true" />
                      </Link>
                      <span className="text-xs" style={{ color: "#2d4460" }}>
                        {tx.action}
                      </span>
                    </div>
                  </td>

                  {/* Agent */}
                  <td className="px-4 py-3">
                    <span className="text-xs" style={{ color: "#8fa3bf" }}>
                      {truncate(tx.agent.name, 18)}
                    </span>
                  </td>

                  {/* Merchant */}
                  <td className="px-4 py-3">
                    <div>
                      <span className="text-xs font-medium" style={{ color: "#e8edf5" }}>
                        {truncate(tx.merchant_name, 20)}
                      </span>
                      <div className="text-xs" style={{ color: "#2d4460" }}>
                        {tx.merchant_category}
                      </div>
                    </div>
                  </td>

                  {/* Amount */}
                  <td className="px-4 py-3">
                    <span
                      className="text-xs font-semibold tabular-nums"
                      style={{ color: "#e8edf5" }}
                    >
                      {formatCurrency(tx.amount.amount, tx.amount.currency)}
                    </span>
                  </td>

                  {/* Risk */}
                  <td className="px-4 py-3">
                    <RiskIndicator level={dec.risk_level} size="sm" />
                  </td>

                  {/* Decision */}
                  <td className="px-4 py-3">
                    <StatusBadge variant={dec.decision} />
                  </td>

                  {/* Time */}
                  <td className="px-4 py-3">
                    <span className="text-xs" style={{ color: "#4a6180" }}>
                      {formatRelativeTime(dec.created_at)}
                    </span>
                  </td>
                </tr>
              );
            })}
        </tbody>
      </table>

      {showViewAll && records.length > (limit ?? 0) && (
        <div
          className="flex items-center justify-center px-4 py-3"
          style={{ borderTop: "1px solid #1e2d4a", background: "#0a0f1e" }}
        >
          <Link
            href="/transactions"
            className="text-xs font-medium transition-colors hover:text-blue-300"
            style={{ color: "#00b4ff" }}
          >
            View all {records.length} transactions →
          </Link>
        </div>
      )}
    </div>
  );
}
