"use client";
import { useEffect, useRef, useCallback } from "react";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws";

export type LiveCandle = { symbol: string; time: number; open: number; high: number; low: number; close: number };

export type WSMessage =
  | { type: "price"; symbol: string; price: number; change_pct: number }
  | { type: "candle"; symbol: string; time: number; open: number; high: number; low: number; close: number }
  | { type: "signal"; symbol: string; direction: string; confidence: number; regime: string; shap: unknown[]; signal_id: number; data_hash: string; timestamp: string }
  | { type: "portfolio"; balance: number; total_value: number; daily_realized_pnl: number; unrealized_pnl: number; positions: unknown[]; circuit_breaker: { blocked: boolean; reason: string } };

export function useWebSocket(onMessage: (msg: WSMessage) => void) {
  const ws = useRef<WebSocket | null>(null);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onMessageRef = useRef(onMessage);
  const mountedRef = useRef(true);
  onMessageRef.current = onMessage;

  const connect = useCallback(() => {
    if (!mountedRef.current) return;
    if (ws.current?.readyState === WebSocket.OPEN) return;
    const socket = new WebSocket(WS_URL);
    socket.onmessage = (e) => {
      try {
        onMessageRef.current(JSON.parse(e.data) as WSMessage);
      } catch {}
    };
    socket.onclose = () => {
      if (mountedRef.current) {
        retryTimer.current = setTimeout(connect, 3000);
      }
    };
    ws.current = socket;
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      if (retryTimer.current) clearTimeout(retryTimer.current);
      ws.current?.close();
    };
  }, [connect]);
}
