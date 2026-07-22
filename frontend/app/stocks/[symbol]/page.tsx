"use client";
import { useParams } from "next/navigation";
import clsx from "clsx";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { marketApi } from "@/services/api";
import RecommendationBadge from "@/components/RecommendationBadge";
import AuthGate from "@/components/AuthGate";
import LiveIndicator from "@/components/LiveIndicator";
import { usePolling } from "@/services/usePolling";

const POLL_MS = 15000;

export default function StockDetailPage() {
  return (
    <AuthGate>
      <StockDetailContent />
    </AuthGate>
  );
}

function StockDetailContent() {
  const params = useParams();
  const symbol = params?.symbol as string;
  const { data, error, secondsAgo } = usePolling(() => marketApi.stockDetail(symbol), POLL_MS, [symbol]);

  if (error) return <div className="card p-4 text-down">{error}</div>;
  if (!data) return <div className="text-muted">Loading {symbol}...</div>;

  const { quote, prediction, indicators, candles, news, technical_signal } = data;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{data.symbol}</h1>
          <p className="text-muted text-sm">{data.company_name} · {data.sector}</p>
          <div className="mt-1"><LiveIndicator secondsAgo={secondsAgo} /></div>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold">₹{quote.current_price?.toFixed(2)}</div>
          <div className={clsx("text-sm", quote.pct_change >= 0 ? "text-up" : "text-down")}>
            {quote.pct_change >= 0 ? "+" : ""}{quote.pct_change?.toFixed(2)}%
          </div>
        </div>
      </div>

      <div className="card p-4 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={candles}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
            <XAxis dataKey="date" hide />
            <YAxis domain={["auto", "auto"]} stroke="var(--color-muted)" fontSize={12} />
            <Tooltip contentStyle={{ background: "var(--color-panel2)", border: "1px solid var(--color-border)", color: "var(--color-text)" }} />
            <Line type="monotone" dataKey="close" stroke="var(--color-info)" dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {prediction && (
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">Tomorrow's Prediction</h2>
            <RecommendationBadge action={prediction.action} />
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div><div className="text-muted">Direction</div><div className="font-semibold">{prediction.direction}</div></div>
            <div><div className="text-muted">Expected Range</div><div className="font-semibold">₹{prediction.predicted_price_low} – ₹{prediction.predicted_price_high}</div></div>
            <div><div className="text-muted">Confidence</div><div className="font-semibold">{prediction.confidence}%</div></div>
            <div><div className="text-muted">Risk</div><div className="font-semibold">{prediction.risk_level}</div></div>
          </div>

          <div>
            <div className="text-muted text-sm mb-1">Reasons</div>
            <ul className="text-sm space-y-1">
              {prediction.positive_factors?.map((f: string, i: number) => (
                <li key={"p" + i} className="text-up">✓ {f}</li>
              ))}
              {prediction.risk_factors?.map((f: string, i: number) => (
                <li key={"r" + i} className="text-caution">⚠ {f}</li>
              ))}
            </ul>
          </div>

          {prediction.model_breakdown && (
            <div className="text-xs text-muted">
              Model breakdown: {Object.entries(prediction.model_breakdown).map(([k, v]: [string, any]) =>
                `${k}: ${v.direction} ${v.confidence}%`
              ).join(" · ")}
            </div>
          )}
        </div>
      )}

      <div className="card p-5">
        <h2 className="text-lg font-semibold mb-3">Technical Indicators — <span className={clsx(
          technical_signal === "Bullish" ? "text-up" : technical_signal === "Bearish" ? "text-down" : "text-caution"
        )}>{technical_signal}</span></h2>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 text-sm">
          {Object.entries(indicators || {}).map(([k, v]: [string, any]) => (
            <div key={k}>
              <div className="text-muted uppercase text-xs">{k.replace(/_/g, " ")}</div>
              <div className="font-semibold">{v ?? "—"}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card p-5">
        <h2 className="text-lg font-semibold mb-3">Recent News</h2>
        <div className="space-y-2">
          {(news || []).length === 0 && <div className="text-muted text-sm">No recent news found.</div>}
          {(news || []).map((n: any, i: number) => (
            <a key={i} href={n.url} target="_blank" rel="noreferrer" className="block text-sm hover:text-info">
              {n.title}
            </a>
          ))}
        </div>
      </div>

      <div className="text-xs text-muted">
        Not financial advice. Predictions are probabilistic estimates based on historical patterns and may be incorrect.
      </div>
    </div>
  );
}
