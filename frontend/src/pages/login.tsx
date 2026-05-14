import React, { useState } from "react";
import { useRouter } from "next/router";
import { authApi } from "../utils/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail]       = useState("admin@gap.internal");
  const [password, setPassword] = useState("admin1234");
  const [error, setError]       = useState<string | null>(null);
  const [loading, setLoading]   = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const { data } = await authApi.login(email, password);
      localStorage.setItem("access_token", data.access_token);
      router.push("/");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0e1a] flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="text-center mb-8">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-2">
            governance automation platform
          </p>
          <h1 className="text-2xl font-semibold text-white">Sign In</h1>
          <p className="text-slate-400 text-sm mt-1">Enterprise Data Governance</p>
        </div>

        <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-6">
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase tracking-wider mb-1.5">
                Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full bg-[#0a0e1a] border border-[#1e2d45] rounded px-3 py-2.5 text-sm
                           text-slate-200 placeholder-slate-600 focus:outline-none focus:border-[#00d4aa]/50
                           font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase tracking-wider mb-1.5">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full bg-[#0a0e1a] border border-[#1e2d45] rounded px-3 py-2.5 text-sm
                           text-slate-200 placeholder-slate-600 focus:outline-none focus:border-[#00d4aa]/50
                           font-mono"
              />
            </div>

            {error && (
              <div className="p-3 bg-red-400/5 border border-red-400/20 rounded text-xs text-red-400 font-mono">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 bg-[#00d4aa]/10 border border-[#00d4aa]/30 text-[#00d4aa]
                         rounded font-mono text-sm hover:bg-[#00d4aa]/20 transition-colors
                         disabled:opacity-50 mt-2"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          {/* Demo credentials */}
          <div className="mt-5 pt-4 border-t border-[#1e2d45]">
            <p className="text-[10px] font-mono text-slate-500 uppercase tracking-wider mb-2">Demo Accounts</p>
            {[
              { role: "admin",   email: "admin@gap.internal",   pw: "admin1234" },
              { role: "analyst", email: "analyst@gap.internal", pw: "analyst1234" },
              { role: "auditor", email: "auditor@gap.internal", pw: "auditor1234" },
            ].map(({ role, email: e, pw }) => (
              <button
                key={role}
                onClick={() => { setEmail(e); setPassword(pw); }}
                className="block w-full text-left px-2 py-1.5 text-xs font-mono text-slate-400
                           hover:text-slate-200 hover:bg-[#1a2235] rounded transition-colors"
              >
                <span className="text-[#00d4aa] mr-2">{role}</span>{e}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
