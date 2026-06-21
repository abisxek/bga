"use client";
import { useState } from "react";

interface AuditEntry {
  id: number;
  timestamp: string;
  symbol: string;
  direction: string;
  confidence: number;
  regime: string;
  top_reason: string;
  data_hash: string;
  on_chain_tx: string | null;
  etherscan_url: string | null;
}

const DIR_COLOR: Record<string, string> = { BUY: "#10b981", SELL: "#ef4444", HOLD: "#f59e0b" };

export default function AuditLog({ entries, total, chainEnabled }: {
  entries: AuditEntry[];
  total: number;
  chainEnabled: boolean;
}) {
  const [verifying, setVerifying] = useState<string | null>(null);
  const [verified, setVerified] = useState<Record<string, boolean>>({});

  async function verifyHash(hash: string) {
    setVerifying(hash);
    try {
      // Client-side: check against contract via ethers
      const { ethers } = await import("ethers");
      const CONTRACT_ADDRESS = process.env.NEXT_PUBLIC_CONTRACT_ADDRESS;
      const RPC_URL = process.env.NEXT_PUBLIC_SEPOLIA_RPC || "https://rpc.sepolia.org";
      if (!CONTRACT_ADDRESS) { setVerified((v) => ({ ...v, [hash]: false })); return; }
      const abi = ["function verifySignal(bytes32) view returns (bool)"];
      const provider = new ethers.JsonRpcProvider(RPC_URL);
      const contract = new ethers.Contract(CONTRACT_ADDRESS, abi, provider);
      const result = await contract.verifySignal("0x" + hash);
      setVerified((v) => ({ ...v, [hash]: result }));
    } catch {
      setVerified((v) => ({ ...v, [hash]: false }));
    } finally {
      setVerifying(null);
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold" style={{ color: "var(--text-primary)" }}>Audit Log</h1>
          <p className="text-sm mt-0.5" style={{ color: "var(--text-muted)" }}>
            {total} total signals · every decision is recorded and verifiable
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full" style={{ backgroundColor: chainEnabled ? "var(--green)" : "var(--text-muted)" }} />
          <span className="text-xs" style={{ color: "var(--text-muted)" }}>
            {chainEnabled ? "On-chain audit active (Sepolia)" : "Off-chain audit only"}
          </span>
        </div>
      </div>

      <div className="rounded-xl overflow-hidden" style={{ border: "1px solid var(--border)" }}>
        <table className="w-full text-sm">
          <thead>
            <tr style={{ backgroundColor: "var(--bg-card)", borderBottom: "1px solid var(--border)" }}>
              {["Time", "Symbol", "Signal", "Confidence", "Regime", "AI Reasoning", "On-chain", "Verify"].map((h) => (
                <th key={h} className="px-3 py-2 text-left text-xs font-semibold" style={{ color: "var(--text-muted)" }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {entries.map((e, i) => (
              <tr key={e.id} style={{ backgroundColor: i % 2 === 0 ? "var(--bg-secondary)" : "var(--bg-card)", borderBottom: "1px solid var(--border)" }}>
                <td className="px-3 py-2 text-xs" style={{ color: "var(--text-muted)" }}>
                  {new Date(e.timestamp).toLocaleString()}
                </td>
                <td className="px-3 py-2 font-medium text-xs" style={{ color: "var(--text-primary)" }}>
                  {e.symbol.replace("USDT", "/USDT")}
                </td>
                <td className="px-3 py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-bold"
                    style={{ color: DIR_COLOR[e.direction] || "#718096", backgroundColor: DIR_COLOR[e.direction] + "20" }}>
                    {e.direction}
                  </span>
                </td>
                <td className="px-3 py-2 text-xs" style={{ color: "var(--text-primary)" }}>
                  {e.confidence.toFixed(0)}%
                </td>
                <td className="px-3 py-2 text-xs" style={{ color: "var(--text-muted)" }}>{e.regime}</td>
                <td className="px-3 py-2 text-xs max-w-48 truncate" style={{ color: "var(--text-muted)" }} title={e.top_reason}>
                  {e.top_reason || "—"}
                </td>
                <td className="px-3 py-2">
                  {e.etherscan_url ? (
                    <a href={e.etherscan_url} target="_blank" rel="noopener noreferrer"
                      className="text-xs underline" style={{ color: "var(--blue)" }}>
                      View ↗
                    </a>
                  ) : (
                    <span className="text-xs" style={{ color: "var(--text-muted)" }}>—</span>
                  )}
                </td>
                <td className="px-3 py-2">
                  {e.data_hash ? (
                    <button onClick={() => verifyHash(e.data_hash)}
                      disabled={verifying === e.data_hash}
                      className="text-xs px-2 py-0.5 rounded transition-colors"
                      style={{
                        backgroundColor: verified[e.data_hash] === true ? "#0d2a1a" : verified[e.data_hash] === false ? "#2a0d0d" : "var(--bg-secondary)",
                        color: verified[e.data_hash] === true ? "var(--green)" : verified[e.data_hash] === false ? "var(--red)" : "var(--blue)",
                        border: `1px solid ${verified[e.data_hash] === true ? "var(--green)" : verified[e.data_hash] === false ? "var(--red)" : "var(--border)"}`,
                      }}>
                      {verifying === e.data_hash ? "…" : verified[e.data_hash] === true ? "✓ Valid" : verified[e.data_hash] === false ? "✗ Invalid" : "Verify"}
                    </button>
                  ) : (
                    <span className="text-xs" style={{ color: "var(--text-muted)" }}>—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
