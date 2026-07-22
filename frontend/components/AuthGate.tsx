"use client";
import Link from "next/link";
import { useAuth } from "@/services/AuthContext";

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="text-muted text-sm py-20 text-center">Loading...</div>;
  }

  if (!user) {
    return (
      <div className="max-w-md mx-auto card p-8 mt-16 text-center space-y-4">
        <div className="text-info text-3xl">🔒</div>
        <h1 className="text-xl font-bold">Sign in to view StockPulse AI</h1>
        <p className="text-muted text-sm">
          Market data, AI predictions, and BUY/SELL/HOLD calls are only shown to signed-in users — this data
          shapes real investment decisions, so it isn't public.
        </p>
        <div className="flex gap-3 justify-center pt-2">
          <Link href="/login" className="bg-info text-white rounded px-4 py-2 text-sm font-medium">
            Log In
          </Link>
          <Link href="/register" className="border border-border rounded px-4 py-2 text-sm font-medium hover:bg-panel2">
            Create Account
          </Link>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
