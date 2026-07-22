"use client";
import { useState } from "react";
import { authApi } from "@/services/api";

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", password: "", full_name: "" });
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await authApi.register(form.email, form.password, form.full_name);
      setMessage("Account created. Check your email to verify your account.");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Registration failed");
    }
  };

  return (
    <div className="max-w-sm mx-auto card p-6 mt-12">
      <h1 className="text-xl font-bold mb-4">Create your account</h1>
      <form onSubmit={submit} className="space-y-3">
        <input className="w-full bg-panel2 border border-border rounded px-3 py-2 text-sm" placeholder="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <input className="w-full bg-panel2 border border-border rounded px-3 py-2 text-sm" type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
        <input className="w-full bg-panel2 border border-border rounded px-3 py-2 text-sm" type="password" placeholder="Password (min 8 chars)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required minLength={8} />
        {error && <div className="text-down text-sm">{error}</div>}
        {message && <div className="text-up text-sm">{message}</div>}
        <button className="w-full bg-info text-white rounded px-3 py-2 text-sm font-medium" type="submit">Sign Up</button>
      </form>
    </div>
  );
}
