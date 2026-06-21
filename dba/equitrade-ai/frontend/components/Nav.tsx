"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Dashboard" },
  { href: "/audit", label: "Audit Log" },
  { href: "/backtest", label: "Backtest" },
  { href: "/about", label: "About" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <nav style={{ backgroundColor: "var(--bg-secondary)", borderBottom: "1px solid var(--border)" }}
      className="sticky top-0 z-50 px-4 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-7 h-7 rounded-lg flex items-center justify-center text-sm font-bold"
          style={{ background: "linear-gradient(135deg, #3b82f6, #8b5cf6)" }}>E</div>
        <span className="font-bold text-lg" style={{ color: "var(--text-primary)" }}>EquiTrade AI</span>
        <span className="text-xs px-2 py-0.5 rounded-full font-medium"
          style={{ backgroundColor: "#1a3a2a", color: "var(--green)" }}>TESTNET</span>
      </div>
      <div className="flex items-center gap-1">
        {links.map((l) => (
          <Link key={l.href} href={l.href}
            className="px-3 py-1.5 rounded-md text-sm font-medium transition-colors"
            style={{
              color: path === l.href ? "var(--text-primary)" : "var(--text-muted)",
              backgroundColor: path === l.href ? "var(--bg-card)" : "transparent",
            }}>
            {l.label}
          </Link>
        ))}
      </div>
      <div className="text-xs" style={{ color: "var(--text-muted)" }}>
        Same signals as institutional traders — free for everyone
      </div>
    </nav>
  );
}
