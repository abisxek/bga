"use client";
import Card from "./Card";

interface RiskData {
  var_95_pct: number;
  var_99_pct: number;
  daily_pnl_pct: number;
  circuit_breaker: { blocked: boolean; reason: string };
  correlation_risk: { warnings: string[]; has_warnings: boolean };
  kelly_position_sizes: Record<string, number>;
  open_positions: number;
  max_positions: number;
}

function Gauge({ value, max, color, label }: { value: number; max: number; color: string; label: string }) {
  const pct = Math.min(Math.abs(value) / max, 1) * 100;
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span style={{ color: "var(--text-muted)" }}>{label}</span>
        <span style={{ color }}>{value.toFixed(2)}%</span>
      </div>
      <div className="h-2 rounded-full overflow-hidden" style={{ backgroundColor: "var(--bg-secondary)" }}>
        <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, backgroundColor: color }} />
      </div>
    </div>
  );
}

export default function RiskMonitor({ risk }: { risk: RiskData | null }) {
  if (!risk) return (
    <Card>
      <h2 className="font-semibold mb-2" style={{ color: "var(--text-primary)" }}>Risk Monitor</h2>
      <p className="text-sm" style={{ color: "var(--text-muted)" }}>Loading…</p>
    </Card>
  );

  const pnlColor = risk.daily_pnl_pct >= 0 ? "var(--green)" : "var(--red)";

  return (
    <Card>
      <h2 className="font-semibold mb-3" style={{ color: "var(--text-primary)" }}>Risk Monitor</h2>

      {risk.circuit_breaker.blocked && (
        <div className="mb-3 p-2 rounded-lg text-xs" style={{ backgroundColor: "#2a0d0d", color: "var(--red)", border: "1px solid #4a1a1a" }}>
          🛑 CIRCUIT BREAKER: {risk.circuit_breaker.reason}
        </div>
      )}

      {risk.correlation_risk.has_warnings && risk.correlation_risk.warnings.map((w, i) => (
        <div key={i} className="mb-3 p-2 rounded-lg text-xs" style={{ backgroundColor: "#2a1f0d", color: "var(--yellow)", border: "1px solid #4a3a1a" }}>
          ⚠ {w}
        </div>
      ))}

      <div className="space-y-3">
        <Gauge value={risk.var_95_pct} max={10} color="#f59e0b" label="VaR 95% (daily)" />
        <Gauge value={risk.var_99_pct} max={10} color="#ef4444" label="VaR 99% (daily)" />

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span style={{ color: "var(--text-muted)" }}>Daily P&L</span>
            <span style={{ color: pnlColor }}>{risk.daily_pnl_pct >= 0 ? "+" : ""}{risk.daily_pnl_pct.toFixed(2)}%</span>
          </div>
          <div className="h-2 rounded-full overflow-hidden" style={{ backgroundColor: "var(--bg-secondary)" }}>
            <div className="h-full rounded-full transition-all"
              style={{ width: `${Math.min(Math.abs(risk.daily_pnl_pct) / 2, 1) * 100}%`, backgroundColor: pnlColor }} />
          </div>
          <div className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>Circuit breaker at −2%</div>
        </div>

        <div className="pt-2" style={{ borderTop: "1px solid var(--border)" }}>
          <p className="text-xs font-semibold mb-2" style={{ color: "var(--text-muted)" }}>KELLY POSITION SIZES (USDT)</p>
          <div className="grid grid-cols-2 gap-1">
            {Object.entries(risk.kelly_position_sizes).map(([sym, size]) => (
              <div key={sym} className="flex justify-between text-xs px-2 py-1 rounded" style={{ backgroundColor: "var(--bg-secondary)" }}>
                <span style={{ color: "var(--text-muted)" }}>{sym.replace("USDT", "")}</span>
                <span style={{ color: "var(--blue)" }}>${size.toFixed(0)}</span>
              </div>
            ))}
          </div>
          <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>Fractional Kelly (25%) · max 10% portfolio</p>
        </div>

        <div className="flex items-center justify-between text-xs pt-1">
          <span style={{ color: "var(--text-muted)" }}>Open positions</span>
          <span style={{ color: "var(--text-primary)" }}>{risk.open_positions}/{risk.max_positions}</span>
        </div>
      </div>
    </Card>
  );
}
