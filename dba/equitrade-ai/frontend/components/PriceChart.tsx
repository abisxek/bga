"use client";
import { useEffect, useRef, useState } from "react";
import { createChart, ColorType, CrosshairMode, CandlestickSeries, type IChartApi, type ISeriesApi, type CandlestickData, type UTCTimestamp } from "lightweight-charts";
import Card from "./Card";
import { api } from "@/lib/api";
import type { LiveCandle } from "@/lib/websocket";

const SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"];
const LABELS: Record<string, string> = { BTCUSDT: "BTC/USDT", ETHUSDT: "ETH/USDT", SOLUSDT: "SOL/USDT", BNBUSDT: "BNB/USDT" };

interface Props {
  livePrice?: { symbol: string; price: number; change_pct: number };
  liveCandle?: LiveCandle;
  signalMarkers?: { symbol: string; direction: string; timestamp: string }[];
}

export default function PriceChart({ livePrice, liveCandle, signalMarkers = [] }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const candleRef = useRef<ISeriesApi<"Candlestick", any> | null>(null);
  const [symbol, setSymbol] = useState("BTCUSDT");
  const [currentPrice, setCurrentPrice] = useState<number | null>(null);
  const [changePct, setChangePct] = useState<number>(0);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      layout: { background: { type: ColorType.Solid, color: "#1a2236" }, textColor: "#718096" },
      grid: { vertLines: { color: "#2d3748" }, horzLines: { color: "#2d3748" } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "#2d3748" },
      timeScale: { borderColor: "#2d3748", timeVisible: true, secondsVisible: false },
      width: containerRef.current.clientWidth,
      height: 320,
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#10b981", downColor: "#ef4444",
      borderUpColor: "#10b981", borderDownColor: "#ef4444",
      wickUpColor: "#10b981", wickDownColor: "#ef4444",
    });
    chartRef.current = chart;
    candleRef.current = series;

    const ro = new ResizeObserver(() => {
      if (containerRef.current) chart.resize(containerRef.current.clientWidth, 320);
    });
    ro.observe(containerRef.current);
    return () => { ro.disconnect(); chart.remove(); };
  }, []);

  useEffect(() => {
    api.klines(symbol).then((data) => {
      if (!candleRef.current) return;
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const candles: any[] = data.candles.map((c: { timestamp: string; open: string; high: string; low: string; close: string }) => ({
        time: Math.floor(new Date(c.timestamp.replace(" ", "T")).getTime() / 1000) as UTCTimestamp,
        open: parseFloat(c.open), high: parseFloat(c.high),
        low: parseFloat(c.low), close: parseFloat(c.close),
      }));
      candleRef.current.setData(candles);
      if (candles.length) setCurrentPrice(candles[candles.length - 1].close as number);
    }).catch(() => {});
  }, [symbol]);

  useEffect(() => {
    if (livePrice?.symbol === symbol) {
      setCurrentPrice(livePrice.price);
      setChangePct(livePrice.change_pct);
    }
  }, [livePrice, symbol]);

  // Push live candle into the chart via series.update().
  // lightweight-charts is smart: same timestamp → updates the forming bar in place;
  // newer timestamp → closes the old bar and appends the new one.
  useEffect(() => {
    if (!liveCandle || liveCandle.symbol !== symbol || !candleRef.current) return;
    candleRef.current.update({
      time: liveCandle.time as UTCTimestamp,
      open: liveCandle.open,
      high: liveCandle.high,
      low: liveCandle.low,
      close: liveCandle.close,
    });
    setCurrentPrice(liveCandle.close);
  }, [liveCandle, symbol]);

  return (
    <Card>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="flex gap-1">
            {SYMBOLS.map((s) => (
              <button key={s} onClick={() => setSymbol(s)}
                className="px-2.5 py-1 rounded text-xs font-medium transition-all"
                style={{
                  backgroundColor: symbol === s ? "#3b82f6" : "var(--bg-secondary)",
                  color: symbol === s ? "#fff" : "var(--text-muted)",
                }}>
                {LABELS[s].split("/")[0]}
              </button>
            ))}
          </div>
          <span className="text-sm font-medium" style={{ color: "var(--text-muted)" }}>{LABELS[symbol]}</span>
        </div>
        <div className="flex items-center gap-3">
          {currentPrice && (
            <span className="text-xl font-bold" style={{ color: "var(--text-primary)" }}>
              ${currentPrice.toLocaleString(undefined, { maximumFractionDigits: 2 })}
            </span>
          )}
          <span className="text-sm font-medium px-2 py-0.5 rounded"
            style={{
              color: changePct >= 0 ? "var(--green)" : "var(--red)",
              backgroundColor: changePct >= 0 ? "#0d2a1a" : "#2a0d0d",
            }}>
            {changePct >= 0 ? "+" : ""}{changePct.toFixed(2)}%
          </span>
        </div>
      </div>
      <div ref={containerRef} className="w-full" />
      <p className="text-xs mt-2" style={{ color: "var(--text-muted)" }}>
        Live candlestick data via Bybit Testnet · 1-minute candles
      </p>
    </Card>
  );
}
