import React, { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import { complianceApi } from "../utils/api";
import clsx from "clsx";

interface PIIAsset {
  id: string;
  name: string;
  sensitivity: string;
  gdpr_basis: string | null;
  steward_email: string | null;
  missing_basis: boolean;
  under_classified: boolean;
}

interface PIIReport {
  total_pii_assets: number;
  assets_missing_gdpr_basis: number;
  assets_under_classified: number;
  pii_assets: PIIAsset[];
}

const sensitivityColor: Record<string, string> = {
  restricted:   "text-red-400",
  confidential: "text-amber-400",
  internal:     "text-blue-400",
  public:       "text-emerald-400",
};

export default function CompliancePage() {
  const [report, setReport]   = useState<PIIReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter]   = useState<"all" | "missing_basis" | "under_classified">("all");

  useEffect(() => {
    complianceApi.piiReport()
      .then((r) => setReport(r.data))
      .finally(() => setLoading(false));
  }, []);

  const filtered = report?.pii_assets.filter((a) => {
    if (filter === "missing_basis")    return a.missing_basis;
    if (filter === "under_classified") return a.under_classified;
    return true;
  }) ?? [];

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        <div className="mb-6">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">gdpr compliance</p>
          <h1 className="text-2xl font-semibold text-white">PII & Compliance Report</h1>
          <p className="text-slate-400 text-sm mt-1">
            GDPR Article 30 — Records of processing activities and data classification status.
          </p>
        </div>

        {loading ? (
          <p className="text-slate-500 font-mono text-sm">Loading compliance report...</p>
        ) : report ? (
          <>
            {/* Summary cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
              <div className="bg-[#111827] border border-l-4 border-[#1e2d45] border-l-purple-400 rounded-lg p-5">
                <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-2">Total PII Assets</p>
                <p className="text-3xl font-bold text-purple-400">{report.total_pii_assets}</p>
                <p className="text-xs text-slate-500 mt-1">assets containing personal data</p>
              </div>
              <div className={clsx(
                "bg-[#111827] border border-l-4 rounded-lg p-5",
                report.assets_missing_gdpr_basis > 0
                  ? "border-[#1e2d45] border-l-red-400"
                  : "border-[#1e2d45] border-l-emerald-400"
              )}>
                <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-2">Missing GDPR Basis</p>
                <p className={clsx(
                  "text-3xl font-bold",
                  report.assets_missing_gdpr_basis > 0 ? "text-red-400" : "text-emerald-400"
                )}>
                  {report.assets_missing_gdpr_basis}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  {report.assets_missing_gdpr_basis > 0 ? "GDPR Article 6 violation risk" : "All assets compliant"}
                </p>
              </div>
              <div className={clsx(
                "bg-[#111827] border border-l-4 rounded-lg p-5",
                report.assets_under_classified > 0
                  ? "border-[#1e2d45] border-l-amber-400"
                  : "border-[#1e2d45] border-l-emerald-400"
              )}>
                <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-2">Under-Classified</p>
                <p className={clsx(
                  "text-3xl font-bold",
                  report.assets_under_classified > 0 ? "text-amber-400" : "text-emerald-400"
                )}>
                  {report.assets_under_classified}
                </p>
                <p className="text-xs text-slate-500 mt-1">PII assets with low sensitivity label</p>
              </div>
            </div>

            {/* Filter tabs */}
            <div className="flex gap-2 mb-4">
              {[
                { key: "all",              label: `All (${report.pii_assets.length})` },
                { key: "missing_basis",    label: `Missing Basis (${report.assets_missing_gdpr_basis})` },
                { key: "under_classified", label: `Under-Classified (${report.assets_under_classified})` },
              ].map(({ key, label }) => (
                <button
                  key={key}
                  onClick={() => setFilter(key as any)}
                  className={clsx(
                    "px-3 py-1.5 text-xs font-mono rounded transition-colors",
                    filter === key
                      ? "bg-[#00d4aa]/10 border border-[#00d4aa]/30 text-[#00d4aa]"
                      : "bg-[#111827] border border-[#1e2d45] text-slate-400 hover:text-slate-200"
                  )}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* PII asset table */}
            <div className="bg-[#111827] border border-[#1e2d45] rounded-lg overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[#1e2d45] bg-[#1a2235]">
                    {["Asset", "Sensitivity", "GDPR Basis", "Steward", "Issues"].map((h) => (
                      <th key={h} className="text-left px-4 py-3 text-xs font-mono uppercase tracking-widest text-slate-400 font-normal">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((a) => (
                    <tr key={a.id} className="border-b border-[#1e2d45]/50 hover:bg-[#1a2235] transition-colors">
                      <td className="px-4 py-3 font-mono text-slate-100 text-xs">{a.name}</td>
                      <td className="px-4 py-3">
                        <span className={clsx("text-xs font-mono", sensitivityColor[a.sensitivity] || "text-slate-400")}>
                          {a.sensitivity}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs font-mono">
                        {a.gdpr_basis
                          ? <span className="text-emerald-400">{a.gdpr_basis}</span>
                          : <span className="text-red-400">MISSING</span>
                        }
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400">
                        {a.steward_email || <span className="text-amber-400">Unassigned</span>}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex gap-1 flex-wrap">
                          {a.missing_basis && (
                            <span className="text-[10px] font-mono bg-red-400/10 text-red-400 px-1.5 py-0.5 rounded">
                              No GDPR basis
                            </span>
                          )}
                          {a.under_classified && (
                            <span className="text-[10px] font-mono bg-amber-400/10 text-amber-400 px-1.5 py-0.5 rounded">
                              Under-classified
                            </span>
                          )}
                          {!a.missing_basis && !a.under_classified && (
                            <span className="text-[10px] font-mono bg-emerald-400/10 text-emerald-400 px-1.5 py-0.5 rounded">
                              ✓ Compliant
                            </span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                  {filtered.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-slate-500 text-sm">
                        No assets match this filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <p className="text-slate-500 text-sm">Could not load compliance report.</p>
        )}
      </main>
    </div>
  );
}
