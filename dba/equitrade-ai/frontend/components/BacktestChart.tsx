"use client";
import { useState } from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import Card from "./Card";
import { api } from "@/lib/api";

const SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"];

interface BacktestResult {
  total_return_pct: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  win_rate_pct: number;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  avg_win_usdt: number;
  avg_loss_usdt: number;
  final_capital: number;
  equity_curve: number[];
}

function MetricCard({ label, value, color = "var(--text-primary)", sub = "" }: { label: string; value: string; color?: string; sub?: string }) {
  return (
    <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-secondary)" }}>
      <div className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>{label}</div>
      <div className="text-lg font-bold" style={{ color }}>{value}</div>
      {sub && <div className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>{sub}</div>}
    </div>
  );
}

export default function BacktestChart() {
  const [symbol, setSymbol] = useState("BTCUSDT");
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    setLoading(true); setError(""); setResult(null);
    try {
      const data = await api.backtest(symbol);
      if (data.error) { setError(data.error); } else { setResult(data); }
    } catch (e) {
      setError("Backend not reachable — start the FastAPI server first.");
    } finally {
      setLoading(false);
    }
  }

  const chartData = result?.equity_curve.map((v, i) => ({ i, value: v })) ?? [];

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold" style={{ color: "var(--text-primary)" }}>Backtesting Engine</h1>
          <p className="text-sm mt-0.5" style={{ color: "var(--text-muted)" }}>
            Walk-forward simulation on 500 bars of Bybit historical data
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select value={symbol} onChange={(e) => setSymbol(e.target.value)}
            className="text-sm px-3 py-1.5 rounded-lg"
            style={{ backgroundColor: "var(--bg-card)", color: "var(--text-primary)", border: "1px solid var(--border)" }}>
            {SYMBOLS.map((s) => <option key={s} value={s}>{s.replace("USDT", "/USDT")}</option>)}
          </select>
          <button onClick={run} disabled={loading}
            className="px-4 py-1.5 rounded-lg text-sm font-medium transition-all"
            style={{ backgroundColor: loading ? "var(--border)" : "var(--blue)", color: "#fff" }}>
            {loading ? "Running…" : "Run Backtest"}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg mb-4 text-sm" style={{ backgroundColor: "#2a0d0d", color: "var(--red)", border: "1px solid #4a1a1a" }}>
          {error}
        </div>
      )}

      {result && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <MetricCard label="Total Return" value={`${result.total_return_pct >= 0 ? "+" : ""}${result.total_return_pct.toFixed(2)}%`}
              color={result.total_return_pct >= 0 ? "var(--green)" : "var(--red)"} />
            <MetricCard label="Sharpe Ratio" value={result.sharpe_ratio.toFixed(3)}
              color={result.sharpe_ratio > 1 ? "var(--green)" : result.sharpe_ratio > 0 ? "var(--yellow)" : "var(--red)"}
              sub="risk-adjusted return" />
            <MetricCard label="Sortino Ratio" value={result.sortino_ratio.toFixed(3)} sub="downside risk adjusted" />
            <MetricCard label="Max Drawdown" value={`${result.max_drawdown_pct.toFixed(2)}%`}
              color={Math.abs(result.max_drawdown_pct) < 10 ? "var(--green)" : "var(--red)"} />
            <MetricCard label="Win Rate" value={`${result.win_rate_pct.toFixed(1)}%`}
              color={result.win_rate_pct > 50 ? "var(--green)" : "var(--red)"}
              sub={`${result.winning_trades}W / ${result.losing_trades}L`} />
            <MetricCard label="Total Trades" value={result.total_trades.toString()} />
            <MetricCard label="Avg Win" value={`$${result.avg_win_usdt.toFixed(2)}`} color="var(--green)" />
            <MetricCard label="Final Capital" value={`$${result.final_capital.toFixed(2)}`}
              color={result.final_capital >= 10000 ? "var(--green)" : "var(--red)"}
              sub="started with $10,000" />
          </div>

          <Card>
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--text-muted)" }}>EQUITY CURVE</h3>
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={chartData} margin={{ left: 0, right: 0 }}>
                <defs>
                  <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
                <XAxis dataKey="i" stroke="var(--text-muted)" tick={{ fontSize: 10 }} />
                <YAxis stroke="var(--text-muted)" tick={{ fontSize: 10 }} tickFormatter={(v) => `$${v.toFixed(0)}`} />
                <Tooltip
                  contentStyle={{ backgroundColor: "var(--bg-card)", border: "1px solid var(--border)", color: "var(--text-primary)", fontSize: 12 }}
                  formatter={(v) => [`$${Number(v).toFixed(2)}`, "Portfolio"]}
                />
                <Area type="monotone" dataKey="value" stroke="#3b82f6" fill="url(#eq)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </Card>
        </>
      )}

      {!result && !loading && !error && (
        <Card>
          <div className="py-12 text-center">
            <div className="text-4xl mb-3">📊</div>
            <p className="font-medium mb-1" style={{ color: "var(--text-primary)" }}>Select a symbol and run the backtest</p>
            <p className="text-sm" style={{ color: "var(--text-muted)" }}>
              Walk-forward validation on 500 bars · prevents overfitting · shows real strategy performance
            </p>
          </div>
        </Card>
      )}
    </div>
  );
}
