import React from "react";
import clsx from "clsx";

interface Asset {
  id: string;
  name: string;
  source_system: string;
  asset_type: string;
  sensitivity: string;
  contains_pii: boolean;
  status: string;
  last_scanned_at: string | null;
}

const sensitivityColors: Record<string, string> = {
  restricted:   "bg-red-500/15 text-red-400",
  confidential: "bg-amber-500/15 text-amber-400",
  internal:     "bg-blue-500/15 text-blue-400",
  public:       "bg-emerald-500/15 text-emerald-400",
};

const statusColors: Record<string, string> = {
  active:       "bg-emerald-500/15 text-emerald-400",
  deprecated:   "bg-slate-500/15 text-slate-400",
  under_review: "bg-amber-500/15 text-amber-400",
  archived:     "bg-slate-700/30 text-slate-500",
};

interface AssetTableProps {
  assets: Asset[];
  onSelect?: (id: string) => void;
  loading?: boolean;
}

export default function AssetTable({ assets, onSelect, loading }: AssetTableProps) {
  if (loading) {
    return (
      <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-8 text-center text-slate-400 text-sm font-mono">
        Loading assets...
      </div>
    );
  }

  return (
    <div className="bg-[#111827] border border-[#1e2d45] rounded-lg overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-[#1e2d45] bg-[#1a2235]">
            {["Asset Name", "Source", "Type", "Sensitivity", "PII", "Status", "Last Scanned"].map((h) => (
              <th key={h} className="text-left px-4 py-3 text-xs font-mono uppercase tracking-widest text-slate-400 font-normal">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {assets.map((asset) => (
            <tr
              key={asset.id}
              onClick={() => onSelect?.(asset.id)}
              className="border-b border-[#1e2d45]/50 hover:bg-[#1a2235] transition-colors cursor-pointer"
            >
              <td className="px-4 py-3 font-mono text-slate-100 text-xs">{asset.name}</td>
              <td className="px-4 py-3 text-slate-400 text-xs">{asset.source_system}</td>
              <td className="px-4 py-3">
                <span className="font-mono text-xs text-slate-300 bg-slate-700/30 px-2 py-0.5 rounded">
                  {asset.asset_type}
                </span>
              </td>
              <td className="px-4 py-3">
                <span className={clsx("text-xs font-mono px-2 py-0.5 rounded", sensitivityColors[asset.sensitivity] || "text-slate-400")}>
                  {asset.sensitivity}
                </span>
              </td>
              <td className="px-4 py-3 text-center">
                {asset.contains_pii ? (
                  <span className="text-xs font-mono text-red-400 bg-red-400/10 px-2 py-0.5 rounded">PII</span>
                ) : (
                  <span className="text-xs text-slate-600">—</span>
                )}
              </td>
              <td className="px-4 py-3">
                <span className={clsx("text-xs font-mono px-2 py-0.5 rounded", statusColors[asset.status] || "text-slate-400")}>
                  {asset.status}
                </span>
              </td>
              <td className="px-4 py-3 text-slate-400 text-xs font-mono">
                {asset.last_scanned_at
                  ? new Date(asset.last_scanned_at).toLocaleDateString()
                  : <span className="text-slate-600">Never</span>
                }
              </td>
            </tr>
          ))}
          {assets.length === 0 && (
            <tr>
              <td colSpan={7} className="px-4 py-8 text-center text-slate-500 text-sm">
                No assets found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
