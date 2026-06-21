"use client";
import { useEffect, useState } from "react";
import AuditLog from "@/components/AuditLog";
import { api } from "@/lib/api";

export default function AuditPage() {
  const [data, setData] = useState<{ entries: unknown[]; total: number; chain_enabled: boolean } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.audit(100).then((d) => { setData(d); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="py-20 text-center" style={{ color: "var(--text-muted)" }}>Loading audit log…</div>
  );

  if (!data) return (
    <div className="py-20 text-center" style={{ color: "var(--red)" }}>
      Could not load audit log — is the backend running?
    </div>
  );

  return (
    <AuditLog
      entries={data.entries as Parameters<typeof AuditLog>[0]["entries"]}
      total={data.total}
      chainEnabled={data.chain_enabled}
    />
  );
}
