"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import ThemeToggle from "./ThemeToggle";
import { useAuth } from "@/services/AuthContext";

const links = [
  { href: "/", label: "Overview" },
  { href: "/screener", label: "Screener" },
  { href: "/watchlist", label: "Watchlist" },
];

export default function Navbar() {
  const pathname = usePathname();
  const { user, loading, logout } = useAuth();

  return (
    <header className="border-b border-border bg-panel sticky top-0 z-10">
      <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link href="/" className="font-bold text-info tracking-tight">
          StockPulse <span className="text-text">AI</span>
        </Link>
        <nav className="flex gap-1">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={clsx(
                "px-3 py-1.5 rounded-md text-sm",
                pathname === l.href ? "bg-panel2 text-text" : "text-muted hover:text-text"
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          <ThemeToggle />
          {loading ? null : user ? (
            <>
              <span className="text-sm text-muted hidden sm:inline">
                Welcome, <span className="text-text font-medium">{user.full_name || user.email.split("@")[0]}</span>
              </span>
              <button onClick={logout} className="text-sm border border-border rounded-md px-3 py-1.5 hover:bg-panel2">
                Logout
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="text-sm text-muted hover:text-text px-3 py-1.5">Login</Link>
              <Link href="/register" className="text-sm bg-info text-white px-3 py-1.5 rounded-md">Sign up</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
