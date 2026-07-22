"use client";
import Link from "next/link";
import clsx from "clsx";
import ConfidenceRing from "./ConfidenceRing";
import RecommendationBadge from "./RecommendationBadge";
import type { StockQuote } from "@/services/api";

export default function AIPickCard({ stock }: { stock: StockQuote & { ai_reason?: string; risk_level?: string } }) {
  const color =
    stock.recommendation === "BUY" ? "var(--color-up)" : stock.recommendation === "SELL" ? "var(--color-down)" : "var(--color-caution)";

  return (
    <Link
      href={`/stocks/${stock.symbol}`}
      className="card p-4 flex items-center gap-4 hover:border-info/60 transition-colors"
    >
      <ConfidenceRing value={stock.ai_confidence || 0} color={color} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold">{stock.symbol}</span>
          <RecommendationBadge action={stock.recommendation} />
        </div>
        <div className="text-xs text-muted truncate">{stock.company_name}</div>
        <div className="text-xs mt-1 text-muted line-clamp-2">
          {stock.ai_reason || "AI model signal based on technicals and sentiment"}
        </div>
      </div>
      <div className="text-right shrink-0">
        <div className="font-semibold">₹{stock.current_price?.toFixed(2)}</div>
        <div className={clsx("text-xs", stock.pct_change >= 0 ? "text-up" : "text-down")}>
          {stock.pct_change >= 0 ? "+" : ""}
          {stock.pct_change?.toFixed(2)}%
        </div>
      </div>
    </Link>
  );
}
