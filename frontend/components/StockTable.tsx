"use client";
import Link from "next/link";
import clsx from "clsx";
import RecommendationBadge from "./RecommendationBadge";
import type { StockQuote } from "@/services/api";

export default function StockTable({ rows }: { rows: StockQuote[] }) {
  return (
    <div className="overflow-x-auto card">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-muted text-left border-b border-border">
            <th className="p-3">Symbol</th>
            <th className="p-3">Price</th>
            <th className="p-3">Change</th>
            <th className="p-3">Volume</th>
            <th className="p-3">Rel. Vol</th>
            <th className="p-3">AI Prediction</th>
            <th className="p-3">Confidence</th>
            <th className="p-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symbol} className="border-b border-border/60 hover:bg-panel2">
              <td className="p-3">
                <Link href={`/stocks/${r.symbol}`} className="font-medium text-text hover:text-info">
                  {r.symbol}
                </Link>
                <div className="text-xs text-muted">{r.company_name}</div>
              </td>
              <td className="p-3">₹{r.current_price?.toFixed(2)}</td>
              <td className={clsx("p-3 font-medium", r.pct_change >= 0 ? "text-up" : "text-down")}>
                {r.pct_change >= 0 ? "+" : ""}{r.pct_change?.toFixed(2)}%
              </td>
              <td className="p-3">{r.volume ? (r.volume / 1e6).toFixed(2) + "M" : "—"}</td>
              <td className="p-3">{r.relative_volume ? r.relative_volume.toFixed(1) + "x" : "—"}</td>
              <td className="p-3">{r.ai_direction || "—"}</td>
              <td className="p-3">{r.ai_confidence ? r.ai_confidence.toFixed(0) + "%" : "—"}</td>
              <td className="p-3"><RecommendationBadge action={r.recommendation} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
