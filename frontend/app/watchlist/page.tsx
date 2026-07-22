"use client";
import { useEffect, useState } from "react";
import { marketApi } from "@/services/api";
import AuthGate from "@/components/AuthGate";

export default function WatchlistPage() {
  return (
    <AuthGate>
      <WatchlistContent />
    </AuthGate>
  );
}

function WatchlistContent() {
  const [items, setItems] = useState<any[]>([]);
  const [symbol, setSymbol] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => marketApi.watchlist().then(setItems).catch(() => setError("Log in to view your watchlist"));

  useEffect(() => { load(); }, []);

  const add = async () => {
    if (!symbol) return;
    try {
      await marketApi.addWatchlist(symbol.toUpperCase());
      setSymbol("");
      load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not add symbol");
    }
  };

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">My Watchlist</h1>
      <div className="flex gap-2">
        <input className="bg-panel2 border border-border rounded px-3 py-2 text-sm" placeholder="e.g. RELIANCE" value={symbol} onChange={(e) => setSymbol(e.target.value)} />
        <button onClick={add} className="bg-info text-white rounded px-3 py-2 text-sm">Add</button>
      </div>
      {error && <div className="text-down text-sm">{error}</div>}
      <div className="card divide-y divide-border">
        {items.map((i) => (
          <div key={i.symbol} className="p-3 flex justify-between items-center">
            <div>
              <div className="font-medium">{i.symbol}</div>
              <div className="text-muted text-xs">{i.company_name}</div>
            </div>
            <button
              onClick={() => marketApi.removeWatchlist(i.symbol).then(load)}
              className="text-down text-xs"
            >
              Remove
            </button>
          </div>
        ))}
        {items.length === 0 && <div className="p-3 text-muted text-sm">No stocks in your watchlist yet.</div>}
      </div>
    </div>
  );
}
