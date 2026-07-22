"use client";
import { useEffect, useRef, useState } from "react";

/** Runs `fetcher` immediately, then every `intervalMs`, tracking last-updated time for a "Live" indicator. */
export function usePolling<T>(fetcher: () => Promise<T>, intervalMs: number, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<number>(Date.now());
  const [secondsAgo, setSecondsAgo] = useState(0);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  useEffect(() => {
    let cancelled = false;

    const run = () => {
      fetcherRef.current()
        .then((res) => {
          if (cancelled) return;
          setData(res);
          setError(null);
          setLastUpdated(Date.now());
        })
        .catch(() => {
          if (!cancelled) setError("Could not reach the StockPulse API. Is the backend running on :8000?");
        });
    };

    run();
    const poll = setInterval(run, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(poll);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    const tick = setInterval(() => setSecondsAgo(Math.floor((Date.now() - lastUpdated) / 1000)), 1000);
    return () => clearInterval(tick);
  }, [lastUpdated]);

  return { data, error, secondsAgo };
}
