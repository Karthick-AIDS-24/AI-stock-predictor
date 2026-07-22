"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Cookies from "js-cookie";
import { authApi } from "@/services/api";
import { useAuth } from "@/services/AuthContext";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();
  const { refresh } = useAuth();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await authApi.login(email, password);
      Cookies.set("mm_token", res.access_token, { expires: 1 });
      refresh();
      router.push("/");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Login failed");
    }
  };

  return (
    <div className="max-w-sm mx-auto card p-6 mt-12">
      <h1 className="text-xl font-bold mb-4">Log in to StockPulse AI</h1>
      <form onSubmit={submit} className="space-y-3">
        <input className="w-full bg-panel2 border border-border rounded px-3 py-2 text-sm" type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input className="w-full bg-panel2 border border-border rounded px-3 py-2 text-sm" type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        {error && <div className="text-down text-sm">{error}</div>}
        <button className="w-full bg-info text-white rounded px-3 py-2 text-sm font-medium" type="submit">Log In</button>
      </form>
    </div>
  );
}
