"use client";
import { useState } from "react";
import Card from "./Card";

interface ShapEntry {
  feature: string;
  value: number;
  shap_impact: number;
  impact_direction: string;
  plain_english: string;
}

interface Signal {
  symbol: string;
  direction: "BUY" | "SELL" | "HOLD";
  confidence: number;
  regime: string;
  shap: ShapEntry[];
  timestamp: string;
  data_hash?: string;
}

const REGIME_COLOR: Record<string, string> = { Bull: "#10b981", Bear: "#ef4444", Sideways: "#f59e0b", Unknown: "#718096" };
const DIR_COLOR = { BUY: "#10b981", SELL: "#ef4444", HOLD: "#f59e0b" };
const DIR_BG = { BUY: "#0d2a1a", SELL: "#2a0d0d", HOLD: "#2a1f0d" };

export default function AISignals({ signals }: { signals: Signal[] }) {
  const [expanded, setExpanded] = useState<string | null>(null);

  if (!signals.length) {
    return (
      <Card>
        <h2 className="font-semibold mb-3" style={{ color: "var(--text-primary)" }}>AI Signals</h2>
        <p style={{ color: "var(--text-muted)" }} className="text-sm">Waiting for first signal generation…</p>
      </Card>
    );
  }

  return (
    <div>
      <h2 className="font-semibold text-sm mb-2" style={{ color: "var(--text-muted)" }}>LIVE AI SIGNALS</h2>
      <div className="grid grid-cols-1 gap-3">
        {signals.map((sig) => (
          <Card key={sig.symbol} className="cursor-pointer" onClick={() => setExpanded(expanded === sig.symbol ? null : sig.symbol)}>
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-bold text-sm" style={{ color: "var(--text-primary)" }}>
                    {sig.symbol.replace("USDT", "/USDT")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-xs font-bold"
                    style={{ color: DIR_COLOR[sig.direction], backgroundColor: DIR_BG[sig.direction] }}>
                    {sig.direction}
                  </span>
                  <span className="text-xs px-1.5 py-0.5 rounded"
                    style={{ color: REGIME_COLOR[sig.regime] || "#718096", backgroundColor: "var(--bg-secondary)" }}>
                    {sig.regime}
                  </span>
                </div>
                <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                  {sig.shap[0]?.plain_english || "Analysing…"}
                </p>
              </div>
              <div className="text-right ml-3 flex-shrink-0">
                <div className="text-lg font-bold" style={{ color: DIR_COLOR[sig.direction] }}>
                  {sig.confidence.toFixed(0)}%
                </div>
                <div className="text-xs" style={{ color: "var(--text-muted)" }}>confidence</div>
                <div className="mt-1 h-1.5 w-16 rounded-full overflow-hidden" style={{ backgroundColor: "var(--bg-secondary)" }}>
                  <div className="h-full rounded-full transition-all"
                    style={{ width: `${sig.confidence}%`, backgroundColor: DIR_COLOR[sig.direction] }} />
                </div>
              </div>
            </div>

            {expanded === sig.symbol && (
              <div className="mt-3 pt-3" style={{ borderTop: "1px solid var(--border)" }}>
                <p className="text-xs font-semibold mb-2" style={{ color: "var(--text-muted)" }}>WHY DID THE AI MAKE THIS CALL?</p>
                <div className="space-y-2">
                  {sig.shap.map((s, i) => (
                    <div key={i} className="flex items-start gap-2">
                      <span className="text-xs mt-0.5" style={{ color: s.impact_direction === "bullish" ? "var(--green)" : "var(--red)" }}>
                        {s.impact_direction === "bullish" ? "▲" : "▼"}
                      </span>
                      <div>
                        <span className="text-xs font-medium" style={{ color: "var(--text-primary)" }}>
                          {s.feature.replace(/_/g, " ").toUpperCase()}
                        </span>
                        <p className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>{s.plain_english}</p>
                      </div>
                    </div>
                  ))}
                </div>
                {sig.data_hash && (
                  <p className="text-xs mt-2 font-mono" style={{ color: "var(--text-muted)" }}>
                    Hash: {sig.data_hash.slice(0, 20)}…
                  </p>
                )}
                <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                  {new Date(sig.timestamp).toLocaleTimeString()}
                </p>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
