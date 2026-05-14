import React, { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import { reportsApi } from "../utils/api";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from "recharts";
import clsx from "clsx";

interface Summary {
  total_assets: number;
  assets_scanned: number;
  overall_compliance_rate: number;
  critical_violations: number;
  high_violations: number;
  pii_assets_classified: number;
  pii_assets_unclassified: number;
  scan_coverage_pct: number;
}

interface RiskAsset {
  asset_id: string;
  asset_name: string;
  source_system: string;
  sensitivity: string;
  contains_pii: boolean;
  critical_failures: number;
  last_scanned: string | null;
}

export default function ReportsPage() {
  const [summary, setSummary]     = useState<Summary | null>(null);
  const [riskAssets, setRisk]     = useState<RiskAsset[]>([]);
  const [loading, setLoading]     = useState(true);

  useEffect(() => {
    Promise.all([
      reportsApi.summary().then((r) => setSummary(r.data)),
      reportsApi.assetsAtRisk().then((r) => setRisk(r.data.items)),
    ]).finally(() => setLoading(false));
  }, []);

  const compliancePct = summary ? Math.round(summary.overall_compliance_rate * 100) : 0;
  const scanCoverage  = summary ? Math.round(summary.scan_coverage_pct * 100) : 0;

  const coverageData = summary ? [
    { name: "Scanned",   value: summary.assets_scanned,                    fill: "#00d4aa" },
    { name: "Unscanned", value: summary.total_assets - summary.assets_scanned, fill: "#1e2d45" },
  ] : [];

  const piiData = summary ? [
    { name: "Classified",   value: summary.pii_assets_classified,   fill: "#818cf8" },
    { name: "Unclassified", value: summary.pii_assets_unclassified, fill: "#ef4444" },
  ] : [];

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        <div className="mb-6">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">reporting</p>
          <h1 className="text-2xl font-semibold text-white">Governance Reports</h1>
          <p className="text-slate-400 text-sm mt-1">Executive summary and risk register.</p>
        </div>

        {loading ? (
          <p className="text-slate-500 font-mono text-sm">Loading reports...</p>
        ) : (
          <>
            {/* Summary stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              {[
                { label: "Total Assets",       value: summary?.total_assets,         color: "text-white" },
                { label: "Compliance Rate",     value: `${compliancePct}%`,           color: compliancePct >= 80 ? "text-emerald-400" : "text-red-400" },
                { label: "Scan Coverage",       value: `${scanCoverage}%`,            color: "text-blue-400" },
                { label: "Critical Violations", value: summary?.critical_violations,  color: (summary?.critical_violations ?? 0) > 0 ? "text-red-400" : "text-emerald-400" },
              ].map(({ label, value, color }) => (
                <div key={label} className="bg-[#111827] border border-[#1e2d45] rounded-lg p-4">
                  <p className="text-[10px] font-mono uppercase tracking-widest text-slate-400 mb-2">{label}</p>
                  <p className={clsx("text-2xl font-bold", color)}>{value ?? "—"}</p>
                </div>
              ))}
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-8">
              <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
                <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">Asset Scan Coverage</p>
                <ResponsiveContainer width="100%" height={160}>
                  <BarChart data={coverageData} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2d45" />
                    <XAxis dataKey="name" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <YAxis tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1e2d45", borderRadius: 6 }} itemStyle={{ color: "#e2e8f0" }} labelStyle={{ color: "#94a3b8" }} />
                    <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                      {coverageData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
                <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">PII Classification Status</p>
                <ResponsiveContainer width="100%" height={160}>
                  <BarChart data={piiData} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2d45" />
                    <XAxis dataKey="name" tick={{ fill: "#64748b", fontSize: 11 }} />
                    <YAxis tick={{ fill: "#64748b", fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1e2d45", borderRadius: 6 }} itemStyle={{ color: "#e2e8f0" }} labelStyle={{ color: "#94a3b8" }} />
                    <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                      {piiData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Risk register */}
            <div>
              <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-3">
                Risk Register — Assets with Critical Failures ({riskAssets.length})
              </p>
              <div className="bg-[#111827] border border-[#1e2d45] rounded-lg overflow-hidden">
                {riskAssets.length === 0 ? (
                  <p className="p-6 text-sm text-emerald-400 font-mono">✓ No critical failures detected.</p>
                ) : (
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-[#1e2d45] bg-[#1a2235]">
                        {["Asset", "Source", "Sensitivity", "PII", "Critical Failures", "Last Scanned"].map((h) => (
                          <th key={h} className="text-left px-4 py-3 text-xs font-mono uppercase tracking-widest text-slate-400 font-normal">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {riskAssets.map((a) => (
                        <tr key={a.asset_id} className="border-b border-[#1e2d45]/50 hover:bg-[#1a2235]">
                          <td className="px-4 py-3 font-mono text-slate-100 text-xs">{a.asset_name}</td>
                          <td className="px-4 py-3 text-slate-400 text-xs">{a.source_system}</td>
                          <td className="px-4 py-3 text-xs font-mono text-amber-400">{a.sensitivity}</td>
                          <td className="px-4 py-3 text-center">
                            {a.contains_pii
                              ? <span className="text-xs font-mono text-red-400">PII</span>
                              : <span className="text-slate-600 text-xs">—</span>
                            }
                          </td>
                          <td className="px-4 py-3">
                            <span className="text-xs font-mono text-red-400 bg-red-400/10 px-2 py-0.5 rounded">
                              {a.critical_failures}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-xs text-slate-400 font-mono">
                            {a.last_scanned ? new Date(a.last_scanned).toLocaleDateString() : "Never"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
