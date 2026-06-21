"use client";
import Card from "./Card";

interface Position {
  symbol: string;
  side: string;
  qty: number;
  entry_price: number;
  current_price: number;
  unrealized_pnl: number;
}

interface PortfolioData {
  balance: number;
  total_value: number;
  daily_realized_pnl: number;
  unrealized_pnl: number;
  total_pnl: number;
  positions: Position[];
  circuit_breaker: { blocked: boolean; reason: string };
}

export default function Portfolio({ portfolio }: { portfolio: PortfolioData | null }) {
  if (!portfolio) return (
    <Card>
      <h2 className="font-semibold mb-2" style={{ color: "var(--text-primary)" }}>Portfolio</h2>
      <p className="text-sm" style={{ color: "var(--text-muted)" }}>Loading…</p>
    </Card>
  );

  const totalPnlColor = portfolio.total_pnl >= 0 ? "var(--green)" : "var(--red)";
  const dailyPnlColor = portfolio.daily_realized_pnl >= 0 ? "var(--green)" : "var(--red)";

  return (
    <Card>
      <h2 className="font-semibold mb-3" style={{ color: "var(--text-primary)" }}>Portfolio</h2>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Total Value</div>
          <div className="text-xl font-bold" style={{ color: "var(--text-primary)" }}>
            ${portfolio.total_value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
          </div>
        </div>
        <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Available Balance</div>
          <div className="text-xl font-bold" style={{ color: "var(--blue)" }}>
            ${portfolio.balance.toLocaleString(undefined, { maximumFractionDigits: 2 })}
          </div>
        </div>
        <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Daily Realized P&L</div>
          <div className="text-lg font-bold" style={{ color: dailyPnlColor }}>
            {portfolio.daily_realized_pnl >= 0 ? "+" : ""}${portfolio.daily_realized_pnl.toFixed(2)}
          </div>
        </div>
        <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Unrealized P&L</div>
          <div className="text-lg font-bold" style={{ color: portfolio.unrealized_pnl >= 0 ? "var(--green)" : "var(--red)" }}>
            {portfolio.unrealized_pnl >= 0 ? "+" : ""}${portfolio.unrealized_pnl.toFixed(2)}
          </div>
        </div>
        <div className="col-span-2 p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Total P&L (Realized + Unrealized)</div>
          <div className="text-lg font-bold" style={{ color: totalPnlColor }}>
            {portfolio.total_pnl >= 0 ? "+" : ""}${portfolio.total_pnl.toFixed(2)}
          </div>
        </div>
      </div>

      {portfolio.positions.length > 0 ? (
        <div>
          <p className="text-xs font-semibold mb-2" style={{ color: "var(--text-muted)" }}>OPEN POSITIONS</p>
          <div className="space-y-2">
            {portfolio.positions.map((pos) => {
              const pnlPct = ((pos.current_price - pos.entry_price) / pos.entry_price) * 100 * (pos.side === "short" ? -1 : 1);
              return (
                <div key={pos.symbol} className="flex items-center justify-between p-2 rounded-lg"
                  style={{ backgroundColor: "var(--bg-secondary)" }}>
                  <div>
                    <span className="text-sm font-medium" style={{ color: "var(--text-primary)" }}>
                      {pos.symbol.replace("USDT", "/USDT")}
                    </span>
                    <span className="ml-2 text-xs px-1.5 py-0.5 rounded"
                      style={{ color: pos.side === "long" ? "var(--green)" : "var(--red)", backgroundColor: pos.side === "long" ? "#0d2a1a" : "#2a0d0d" }}>
                      {pos.side.toUpperCase()}
                    </span>
                    <div className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>
                      Qty: {pos.qty.toFixed(4)} · Entry: ${pos.entry_price.toFixed(2)}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-bold" style={{ color: pnlPct >= 0 ? "var(--green)" : "var(--red)" }}>
                      {pnlPct >= 0 ? "+" : ""}{pnlPct.toFixed(2)}%
                    </div>
                    <div className="text-xs" style={{ color: "var(--text-muted)" }}>
                      ${pos.current_price.toFixed(2)}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <p className="text-sm" style={{ color: "var(--text-muted)" }}>No open positions · paper trading on Bybit testnet</p>
      )}
    </Card>
  );
}
