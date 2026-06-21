"use client";
import { useState, useCallback } from "react";
import PriceChart from "@/components/PriceChart";
import AISignals from "@/components/AISignals";
import RiskMonitor from "@/components/RiskMonitor";
import Portfolio from "@/components/Portfolio";
import { useWebSocket, type LiveCandle, type WSMessage } from "@/lib/websocket";
import { api } from "@/lib/api";
import { useEffect } from "react";

export default function Dashboard() {
  const [prices, setPrices] = useState<Record<string, { price: number; change_pct: number }>>({});
  const [signals, setSignals] = useState<Record<string, unknown>>({});
  const [portfolio, setPortfolio] = useState<unknown>(null);
  const [risk, setRisk] = useState<unknown>(null);
  const [livePrice, setLivePrice] = useState<{ symbol: string; price: number; change_pct: number } | undefined>();
  const [liveCandle, setLiveCandle] = useState<LiveCandle | undefined>();

  // Load initial data
  useEffect(() => {
    api.latestSignals().then((d) => {
      const map: Record<string, unknown> = {};
      d.signals.forEach((s: { symbol: string }) => { map[s.symbol] = s; });
      setSignals(map);
    }).catch(() => {});
    api.portfolio().then(setPortfolio).catch(() => {});
    api.risk().then(setRisk).catch(() => {});
  }, []);

  // Auto-refresh risk + portfolio every 30s
  useEffect(() => {
    const id = setInterval(() => {
      api.portfolio().then(setPortfolio).catch(() => {});
      api.risk().then(setRisk).catch(() => {});
    }, 30000);
    return () => clearInterval(id);
  }, []);

  const onMessage = useCallback((msg: WSMessage) => {
    if (msg.type === "price") {
      const update = { price: msg.price, change_pct: msg.change_pct };
      setPrices((p) => ({ ...p, [msg.symbol]: update }));
      setLivePrice({ symbol: msg.symbol, ...update });
    } else if (msg.type === "candle") {
      setLiveCandle({ symbol: msg.symbol, time: msg.time, open: msg.open, high: msg.high, low: msg.low, close: msg.close });
    } else if (msg.type === "signal") {
      setSignals((s) => ({ ...s, [msg.symbol]: msg }));
    } else if (msg.type === "portfolio") {
      setPortfolio(msg);
    }
  }, []);

  useWebSocket(onMessage);

  const signalList = Object.values(signals) as Parameters<typeof AISignals>[0]["signals"];

  return (
    <div>
      {/* Info Parity Banner */}
      <div className="mb-4 px-4 py-2.5 rounded-xl flex items-center justify-between"
        style={{ background: "linear-gradient(135deg, #1a2a4a, #1a3a2a)", border: "1px solid #2d4a6a" }}>
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium" style={{ color: "#60a5fa" }}>
            EquiTrade AI — Information Parity Initiative
          </span>
          <span className="text-sm" style={{ color: "var(--text-muted)" }}>·</span>
          <span className="text-sm" style={{ color: "var(--text-muted)" }}>
            The same quantitative signals used by institutional trading desks — now accessible to everyone, for free.
          </span>
        </div>
        <span className="text-xs px-2 py-1 rounded-full font-medium"
          style={{ backgroundColor: "#0d2a1a", color: "var(--green)" }}>
          LIVE · Bybit Testnet
        </span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        {/* Main chart — takes 3 cols */}
        <div className="xl:col-span-3 space-y-4">
          <PriceChart livePrice={livePrice} liveCandle={liveCandle} />
          <Portfolio portfolio={portfolio as Parameters<typeof Portfolio>[0]["portfolio"]} />
        </div>

        {/* Right panel — 1 col */}
        <div className="xl:col-span-1 space-y-4">
          <AISignals signals={signalList} />
          <RiskMonitor risk={risk as Parameters<typeof RiskMonitor>[0]["risk"]} />
        </div>
      </div>
    </div>
  );
}
