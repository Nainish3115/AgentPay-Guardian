"use client";

import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api, ORG_ID } from "@/lib/api/client";
import type { TransactionRecord } from "@/lib/api/types";
import TopBar from "@/components/layout/TopBar";
import TransactionDetail from "@/components/transactions/TransactionDetail";
import { ArrowLeft } from "lucide-react";

export default function TransactionDetailPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const requestId = params.id as string;
  const orgId = searchParams.get("org") ?? ORG_ID;

  const [record, setRecord] = useState<TransactionRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await api.getTransaction(requestId, orgId);
        setRecord(data);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Transaction not found"
        );
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [requestId, orgId]);

  return (
    <div className="min-h-screen">
      <TopBar
        title="Transaction Detail"
        subtitle={requestId}
      />

      <div className="px-6 py-6">
        <Link
          href="/transactions"
          className="mb-4 inline-flex items-center gap-1.5 text-xs transition-colors"
          style={{ color: "#4a6180" }}
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to Transaction Monitor
        </Link>

        {loading && (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="glass-card p-6"
                aria-hidden="true"
              >
                <div className="skeleton mb-3 h-4 w-32 rounded" />
                <div className="skeleton h-12 w-full rounded" />
              </div>
            ))}
          </div>
        )}

        {error && (
          <div
            className="rounded-lg px-5 py-8 text-center"
            style={{
              background: "rgba(255,71,87,0.08)",
              border: "1px solid rgba(255,71,87,0.2)",
            }}
            role="alert"
          >
            <p className="text-sm font-medium" style={{ color: "#ff4757" }}>
              Transaction not found
            </p>
            <p className="mt-1 text-xs" style={{ color: "#4a6180" }}>
              {error}
            </p>
          </div>
        )}

        {record && <TransactionDetail record={record} />}
      </div>
    </div>
  );
}
