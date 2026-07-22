"use client";
import clsx from "clsx";
import { marketApi, StockQuote } from "@/services/api";
import StockTable from "@/components/StockTable";
import AIPickCard from "@/components/AIPickCard";
import AuthGate from "@/components/AuthGate";
import LiveIndicator from "@/components/LiveIndicator";
import { usePolling } from "@/services/usePolling";

const POLL_MS = 15000; // matches the backend's 15s quote cache TTL, so every poll shows fresh numbers

export default function OverviewPage() {
  return (
    <AuthGate>
      <OverviewContent />
    </AuthGate>
  );
}

function OverviewContent() {
  const { data, error, secondsAgo } = usePolling(
    () => Promise.all([marketApi.overview(), marketApi.stocks()]),
    POLL_MS
  );
  const overview = data?.[0] ?? null;
  const stocks = data?.[1] ?? [];
  const loading = !data && !error;

  const gainers = [...stocks].sort((a, b) => b.pct_change - a.pct_change).slice(0, 10);
  const losers = [...stocks].sort((a, b) => a.pct_change - b.pct_change).slice(0, 10);
  const buyPicks = [...stocks]
    .filter((s) => s.recommendation === "BUY")
    .sort((a, b) => (b.ai_confidence || 0) - (a.ai_confidence || 0))
    .slice(0, 3);
  const sellAlerts = [...stocks]
    .filter((s) => s.recommendation === "SELL" || s.risk_level === "High")
    .sort((a, b) => (b.ai_confidence || 0) - (a.ai_confidence || 0))
    .slice(0, 3);

  const analyzed = stocks.filter((s) => s.ai_confidence != null);
  const avgConfidence = analyzed.length
    ? analyzed.reduce((sum, s) => sum + (s.ai_confidence || 0), 0) / analyzed.length
    : null;
  const buyCount = stocks.filter((s) => s.recommendation === "BUY").length;
  const sellCount = stocks.filter((s) => s.recommendation === "SELL").length;
  const holdCount = stocks.filter((s) => s.recommendation === "HOLD").length;

  return (
    <div className="space-y-8">
      {/* Hero: AI Market Pulse */}
      <div className="card p-6 bg-gradient-to-br from-panel to-panel2 border-info/20">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <div className="flex items-center gap-2 text-info text-xs font-semibold uppercase tracking-wider">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 2l2.4 7.2H22l-6 4.6 2.3 7.2L12 16.8 5.7 21l2.3-7.2-6-4.6h7.6z" />
              </svg>
              AI Market Pulse
            </div>
            {data && <div className="mt-1"><LiveIndicator secondsAgo={secondsAgo} /></div>}
            <h1 className="text-2xl font-bold mt-1">
              {overview?.market_sentiment === "Bullish" && "AI reads today's tape as broadly bullish"}
              {overview?.market_sentiment === "Bearish" && "AI reads today's tape as broadly bearish"}
              {(!overview || overview?.market_sentiment === "Neutral") && "AI reads today's tape as mixed / neutral"}
            </h1>
            <p className="text-muted text-sm mt-1">
              {analyzed.length} stocks scanned by the ML ensemble
              {avgConfidence != null && ` · average model confidence ${avgConfidence.toFixed(0)}%`}
              {" "}· not financial advice
            </p>
          </div>
          <div className="flex gap-6 text-center">
            <div>
              <div className="text-2xl font-bold text-up">{buyCount}</div>
              <div className="text-xs text-muted">AI Buy Signals</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-caution">{holdCount}</div>
              <div className="text-xs text-muted">Hold</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-down">{sellCount}</div>
              <div className="text-xs text-muted">AI Sell Signals</div>
            </div>
          </div>
        </div>
      </div>

      {error && <div className="card p-4 text-down text-sm">{error}</div>}
      {loading && <div className="card p-4 text-muted text-sm">Running AI analysis on live NSE/BSE data...</div>}

      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {Object.entries(overview.indices || {}).map(([key, idx]: [string, any]) => (
            <div key={key} className="card p-4">
              <div className="text-muted text-xs uppercase">{key}</div>
              {idx ? (
                <>
                  <div className="text-xl font-bold mt-1">{idx.current_price?.toFixed(2)}</div>
                  <div className={clsx("text-sm", idx.pct_change >= 0 ? "text-up" : "text-down")}>
                    {idx.pct_change >= 0 ? "+" : ""}{idx.pct_change?.toFixed(2)}%
                  </div>
                </>
              ) : (
                <div className="text-muted text-sm mt-1">Unavailable</div>
              )}
            </div>
          ))}
        </div>
      )}

      {(buyPicks.length > 0 || sellAlerts.length > 0) && (
        <div className="grid md:grid-cols-2 gap-6">
          <section>
            <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-up" /> Top AI Buy Signals
            </h2>
            <div className="space-y-3">
              {buyPicks.length === 0 && <div className="card p-4 text-muted text-sm">No high-confidence buy signals right now.</div>}
              {buyPicks.map((s) => (
                <AIPickCard key={s.symbol} stock={s} />
              ))}
            </div>
          </section>
          <section>
            <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-down" /> AI Risk Alerts
            </h2>
            <div className="space-y-3">
              {sellAlerts.length === 0 && <div className="card p-4 text-muted text-sm">No elevated risk alerts right now.</div>}
              {sellAlerts.map((s) => (
                <AIPickCard key={s.symbol} stock={s} />
              ))}
            </div>
          </section>
        </div>
      )}

      <section>
        <h2 className="text-lg font-semibold mb-2">Top Gainers Today</h2>
        <StockTable rows={gainers} />
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-2">Top Losers Today</h2>
        <StockTable rows={losers} />
      </section>

      <div className="card p-4 text-xs text-muted">
        Disclaimer: Predictions are generated using historical data, technical indicators, ML models and sentiment
        analysis. They are probabilistic and may be incorrect. This is not financial advice — do your own research
        before making investment decisions. StockPulse AI does not guarantee profits or returns of any kind.
      </div>
    </div>
  );
}
