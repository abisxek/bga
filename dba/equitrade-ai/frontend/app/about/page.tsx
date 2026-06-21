import Card from "@/components/Card";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card className="mb-4">
      <h2 className="text-lg font-bold mb-3" style={{ color: "var(--text-primary)" }}>{title}</h2>
      <div style={{ color: "var(--text-muted)" }} className="text-sm leading-relaxed space-y-2">{children}</div>
    </Card>
  );
}

export default function AboutPage() {
  return (
    <div className="max-w-3xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold mb-2" style={{ color: "var(--text-primary)" }}>About EquiTrade AI</h1>
        <p style={{ color: "var(--text-muted)" }}>Built for the BGA AI Trading & Strategy Track · Transparency · Fairness · Accessibility</p>
      </div>

      <Section title="What is EquiTrade AI?">
        <p>EquiTrade AI is an open, transparent AI-powered trading platform designed to give retail investors access to the same quantitative signals that institutional trading desks use — for free.</p>
        <p>Financial markets have long been tilted in favour of large institutions with access to sophisticated algorithms, real-time data, and quant teams. EquiTrade levels this playing field.</p>
      </Section>

      <Section title="How the AI Works">
        <p><strong style={{ color: "var(--text-primary)" }}>Multi-Strategy Ensemble:</strong> We combine an XGBoost classifier (trained on 50+ technical indicators) with a momentum filter and a market regime detector to generate BUY / SELL / HOLD signals.</p>
        <p><strong style={{ color: "var(--text-primary)" }}>SHAP Explainability:</strong> Every signal comes with plain-English explanations of which indicators drove the decision — no black box. SHAP (SHapley Additive exPlanations) attributes each prediction to specific market features.</p>
        <p><strong style={{ color: "var(--text-primary)" }}>Regime Gating:</strong> The model adjusts confidence thresholds based on detected market regime (Bull / Bear / Sideways), reducing false signals during choppy markets.</p>
      </Section>

      <Section title="Risk Management">
        <p><strong style={{ color: "var(--text-primary)" }}>Kelly Criterion:</strong> Position sizes are calculated using fractional Kelly (25% of full Kelly) to maximise long-run growth while preventing over-leveraging.</p>
        <p><strong style={{ color: "var(--text-primary)" }}>Value at Risk:</strong> We compute parametric VaR at 95% and 99% confidence daily so you always know your tail risk.</p>
        <p><strong style={{ color: "var(--text-primary)" }}>Circuit Breakers:</strong> Trading is automatically halted if daily losses exceed 2% of portfolio value — protecting against runaway execution.</p>
        <p><strong style={{ color: "var(--text-primary)" }}>Correlation Risk:</strong> The system warns when you hold correlated positions (e.g., BTC + ETH both long) that amplify systemic risk.</p>
      </Section>

      <Section title="Transparency & On-Chain Audit">
        <p>Every AI signal is recorded in two places:</p>
        <p>1. <strong style={{ color: "var(--text-primary)" }}>Off-chain SQLite database</strong> — full signal history, SHAP attributions, and trade log accessible in the Audit Log tab.</p>
        <p>2. <strong style={{ color: "var(--text-primary)" }}>Ethereum Sepolia testnet</strong> — our <code className="px-1 py-0.5 rounded text-xs" style={{ backgroundColor: "var(--bg-secondary)" }}>StrategyAudit.sol</code> smart contract immutably records each signal with a cryptographic hash. Anyone can call <code className="px-1 py-0.5 rounded text-xs" style={{ backgroundColor: "var(--bg-secondary)" }}>verifySignal(hash)</code> to confirm that a signal was not tampered with after the fact.</p>
      </Section>

      <Section title="BGA Ethos Alignment">
        <p>This project was built explicitly to reflect Blockchain for Good Alliance principles:</p>
        <ul className="list-disc list-inside space-y-1 ml-2">
          <li>Democratises access to institutional-grade signals</li>
          <li>Reduces information asymmetry between retail and institutional traders</li>
          <li>Prioritises sound risk management over pure return maximisation</li>
          <li>Uses blockchain for genuine transparency, not speculation</li>
          <li>Open, explainable AI — no black-box decisions</li>
        </ul>
      </Section>

      <Section title="Tech Stack">
        <div className="grid grid-cols-2 gap-2">
          {[
            ["AI/ML", "XGBoost · SHAP · pandas-ta · scikit-learn"],
            ["Backend", "FastAPI · SQLite · SQLAlchemy · Web3.py"],
            ["Trading", "Bybit Testnet API (pybit) · Paper trading"],
            ["Smart Contract", "Solidity 0.8.20 · Hardhat · Sepolia"],
            ["Frontend", "Next.js 14 · Tailwind CSS · lightweight-charts"],
            ["Real-time", "WebSocket · Recharts"],
          ].map(([k, v]) => (
            <div key={k} className="p-2 rounded" style={{ backgroundColor: "var(--bg-secondary)" }}>
              <div className="text-xs font-semibold mb-0.5" style={{ color: "var(--blue)" }}>{k}</div>
              <div className="text-xs" style={{ color: "var(--text-muted)" }}>{v}</div>
            </div>
          ))}
        </div>
      </Section>
    </div>
  );
}
