"use client";
import { useEffect, useRef, useState } from "react";
import { marketApi, StockQuote } from "@/services/api";
import StockTable from "@/components/StockTable";
import AuthGate from "@/components/AuthGate";
import LiveIndicator from "@/components/LiveIndicator";

const POLL_MS = 15000;

export default function ScreenerPage() {
  return (
    <AuthGate>
      <ScreenerContent />
    </AuthGate>
  );
}

function ScreenerContent() {
  const [rows, setRows] = useState<StockQuote[]>([]);
  const [filters, setFilters] = useState({
    sector: "",
    min_pct_change: "",
    max_pct_change: "",
    min_confidence: "",
    recommendation: "",
  });
  const [loading, setLoading] = useState(false);
  const [secondsAgo, setSecondsAgo] = useState(0);
  const lastUpdated = useRef(Date.now());
  const filtersRef = useRef(filters);
  filtersRef.current = filters;

  const load = () => {
    setLoading(true);
    const params: Record<string, any> = {};
    Object.entries(filtersRef.current).forEach(([k, v]) => {
      if (v !== "") params[k] = v;
    });
    marketApi
      .screener(params)
      .then((data) => {
        setRows(data);
        lastUpdated.current = Date.now();
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
    const poll = setInterval(load, POLL_MS);
    return () => clearInterval(poll);
  }, []); // eslint-disable-line

  useEffect(() => {
    const tick = setInterval(() => setSecondsAgo(Math.floor((Date.now() - lastUpdated.current) / 1000)), 1000);
    return () => clearInterval(tick);
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h1 className="text-2xl font-bold">Stock Screener</h1>
        {rows.length > 0 && <LiveIndicator secondsAgo={secondsAgo} />}
      </div>

      <div className="card p-4 grid grid-cols-2 md:grid-cols-5 gap-3">
        <select
          className="bg-panel2 border border-border rounded px-2 py-1.5 text-sm"
          value={filters.recommendation}
          onChange={(e) => setFilters({ ...filters, recommendation: e.target.value })}
        >
          <option value="">All Actions</option>
          <option value="BUY">BUY</option>
          <option value="SELL">SELL</option>
          <option value="HOLD">HOLD</option>
        </select>
        <input
          className="bg-panel2 border border-border rounded px-2 py-1.5 text-sm"
          placeholder="Sector"
          value={filters.sector}
          onChange={(e) => setFilters({ ...filters, sector: e.target.value })}
        />
        <input
          className="bg-panel2 border border-border rounded px-2 py-1.5 text-sm"
          placeholder="Min % change"
          value={filters.min_pct_change}
          onChange={(e) => setFilters({ ...filters, min_pct_change: e.target.value })}
        />
        <input
          className="bg-panel2 border border-border rounded px-2 py-1.5 text-sm"
          placeholder="Max % change"
          value={filters.max_pct_change}
          onChange={(e) => setFilters({ ...filters, max_pct_change: e.target.value })}
        />
        <input
          className="bg-panel2 border border-border rounded px-2 py-1.5 text-sm"
          placeholder="Min AI confidence"
          value={filters.min_confidence}
          onChange={(e) => setFilters({ ...filters, min_confidence: e.target.value })}
        />
        <button onClick={load} className="col-span-2 md:col-span-1 bg-info text-white rounded px-3 py-1.5 text-sm">
          {loading ? "Loading..." : "Apply Filters"}
        </button>
      </div>

      <StockTable rows={rows} />
    </div>
  );
}
