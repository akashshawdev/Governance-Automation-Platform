import React, { useEffect, useState, useCallback } from "react";
import Sidebar from "../components/Sidebar";
import AssetTable from "../components/AssetTable";
import { assetsApi, complianceApi } from "../utils/api";

interface Asset {
  id: string;
  name: string;
  source_system: string;
  asset_type: string;
  sensitivity: string;
  contains_pii: boolean;
  status: string;
  last_scanned_at: string | null;
  domain: string | null;
  description: string | null;
  steward_email: string | null;
  gdpr_basis: string | null;
  row_count: number | null;
  column_count: number | null;
  tags: string[];
}

const SENSITIVITIES = ["", "public", "internal", "confidential", "restricted"];
const STATUSES      = ["", "active", "deprecated", "under_review", "archived"];

export default function AssetsPage() {
  const [assets, setAssets]     = useState<Asset[]>([]);
  const [total, setTotal]       = useState(0);
  const [page, setPage]         = useState(1);
  const [loading, setLoading]   = useState(true);
  const [selected, setSelected] = useState<Asset | null>(null);
  const [scanning, setScanning] = useState(false);
  const [scanMsg, setScanMsg]   = useState<string | null>(null);

  // Filters
  const [search, setSearch]           = useState("");
  const [sensitivity, setSensitivity] = useState("");
  const [status, setStatus]           = useState("");
  const [piiOnly, setPiiOnly]         = useState(false);

  const PAGE_SIZE = 20;

  const fetchAssets = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, any> = { page, page_size: PAGE_SIZE };
      if (search)      params.search      = search;
      if (sensitivity) params.sensitivity = sensitivity;
      if (status)      params.status      = status;
      if (piiOnly)     params.contains_pii = true;
      const { data } = await assetsApi.list(params);
      setAssets(data.items);
      setTotal(data.total);
    } finally {
      setLoading(false);
    }
  }, [page, search, sensitivity, status, piiOnly]);

  useEffect(() => { fetchAssets(); }, [fetchAssets]);

  const handleSelect = async (id: string) => {
    const asset = assets.find((a) => a.id === id) || null;
    setSelected(asset);
    setScanMsg(null);
  };

  const handleScan = async () => {
    if (!selected) return;
    setScanning(true);
    setScanMsg(null);
    try {
      const { data } = await complianceApi.scan(selected.id, { async_mode: false });
      const pass = data.results.filter((r: any) => r.status === "pass").length;
      const fail = data.results.filter((r: any) => r.status === "fail").length;
      setScanMsg(`Scan complete — ${pass} passed, ${fail} failed out of ${data.policies_evaluated} policies.`);
      fetchAssets();
    } catch (e: any) {
      setScanMsg(`Scan error: ${e.response?.data?.detail || e.message}`);
    } finally {
      setScanning(false);
    }
  };

  const handleValidate = async () => {
    if (!selected) return;
    setScanning(true);
    setScanMsg(null);
    try {
      const { data } = await assetsApi.validateMetadata(selected.id);
      setScanMsg(
        `Metadata validation — score: ${(data.score * 100).toFixed(0)}% | ` +
        `${data.passed} passed, ${data.failed} failed | status: ${data.status.toUpperCase()}`
      );
    } catch (e: any) {
      setScanMsg(`Validation error: ${e.response?.data?.detail || e.message}`);
    } finally {
      setScanning(false);
    }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        {/* Header */}
        <div className="mb-6">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">inventory</p>
          <h1 className="text-2xl font-semibold text-white">Data Assets</h1>
          <p className="text-slate-400 text-sm mt-1">
            {total} asset{total !== 1 ? "s" : ""} registered in the governance inventory.
          </p>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-3 mb-5">
          <input
            type="text"
            placeholder="Search by name..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="bg-[#111827] border border-[#1e2d45] rounded px-3 py-2 text-sm text-slate-200
                       placeholder-slate-500 focus:outline-none focus:border-[#00d4aa]/50 font-mono w-52"
          />
          <select
            value={sensitivity}
            onChange={(e) => { setSensitivity(e.target.value); setPage(1); }}
            className="bg-[#111827] border border-[#1e2d45] rounded px-3 py-2 text-sm text-slate-300
                       focus:outline-none focus:border-[#00d4aa]/50 font-mono"
          >
            <option value="">All sensitivities</option>
            {SENSITIVITIES.filter(Boolean).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="bg-[#111827] border border-[#1e2d45] rounded px-3 py-2 text-sm text-slate-300
                       focus:outline-none focus:border-[#00d4aa]/50 font-mono"
          >
            <option value="">All statuses</option>
            {STATUSES.filter(Boolean).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={piiOnly}
              onChange={(e) => { setPiiOnly(e.target.checked); setPage(1); }}
              className="accent-[#00d4aa]"
            />
            PII only
          </label>
        </div>

        <div className="flex gap-5">
          {/* Asset table */}
          <div className="flex-1">
            <AssetTable assets={assets} onSelect={handleSelect} loading={loading} />

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center gap-2 mt-4">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="px-3 py-1.5 text-xs font-mono text-slate-400 bg-[#111827] border
                             border-[#1e2d45] rounded disabled:opacity-40 hover:border-[#00d4aa]/40"
                >
                  ← Prev
                </button>
                <span className="text-xs text-slate-500 font-mono">
                  Page {page} / {totalPages}
                </span>
                <button
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  disabled={page === totalPages}
                  className="px-3 py-1.5 text-xs font-mono text-slate-400 bg-[#111827] border
                             border-[#1e2d45] rounded disabled:opacity-40 hover:border-[#00d4aa]/40"
                >
                  Next →
                </button>
              </div>
            )}
          </div>

          {/* Detail panel */}
          {selected && (
            <div className="w-80 bg-[#111827] border border-[#1e2d45] rounded-lg p-5 self-start sticky top-0">
              <div className="flex items-start justify-between mb-4">
                <p className="text-xs font-mono uppercase tracking-widest text-[#00d4aa]">Asset Detail</p>
                <button
                  onClick={() => setSelected(null)}
                  className="text-slate-500 hover:text-slate-300 text-lg leading-none"
                >×</button>
              </div>

              <p className="text-white font-mono text-sm mb-1 break-all">{selected.name}</p>
              <p className="text-slate-400 text-xs mb-4">
                {selected.description || <span className="text-red-400 italic">No description</span>}
              </p>

              <div className="space-y-2 text-xs font-mono mb-5">
                {[
                  ["Type",        selected.asset_type],
                  ["Source",      selected.source_system],
                  ["Domain",      selected.domain || "—"],
                  ["Sensitivity", selected.sensitivity],
                  ["GDPR Basis",  selected.gdpr_basis || <span className="text-red-400">Missing</span>],
                  ["Steward",     selected.steward_email || <span className="text-red-400">Unassigned</span>],
                  ["Rows",        selected.row_count?.toLocaleString() || "—"],
                  ["Columns",     selected.column_count ?? "—"],
                  ["PII",         selected.contains_pii ? "Yes" : "No"],
                ].map(([label, val]) => (
                  <div key={label as string} className="flex justify-between gap-2">
                    <span className="text-slate-500">{label}</span>
                    <span className="text-slate-200 text-right">{val as any}</span>
                  </div>
                ))}
              </div>

              {selected.tags.length > 0 && (
                <div className="flex flex-wrap gap-1 mb-4">
                  {selected.tags.map((t) => (
                    <span key={t} className="text-[10px] font-mono bg-[#1a2235] text-slate-400 px-2 py-0.5 rounded">
                      {t}
                    </span>
                  ))}
                </div>
              )}

              {/* Actions */}
              <div className="space-y-2">
                <button
                  onClick={handleScan}
                  disabled={scanning}
                  className="w-full py-2 text-xs font-mono bg-[#00d4aa]/10 border border-[#00d4aa]/30
                             text-[#00d4aa] rounded hover:bg-[#00d4aa]/20 transition-colors disabled:opacity-50"
                >
                  {scanning ? "Running..." : "▶ Run Compliance Scan"}
                </button>
                <button
                  onClick={handleValidate}
                  disabled={scanning}
                  className="w-full py-2 text-xs font-mono bg-[#1a2235] border border-[#1e2d45]
                             text-slate-300 rounded hover:border-[#00d4aa]/30 transition-colors disabled:opacity-50"
                >
                  {scanning ? "Running..." : "⚙ Validate Metadata"}
                </button>
              </div>

              {scanMsg && (
                <div className="mt-4 p-3 bg-[#0a0e1a] border border-[#1e2d45] rounded text-xs
                               font-mono text-slate-300 leading-relaxed">
                  {scanMsg}
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
