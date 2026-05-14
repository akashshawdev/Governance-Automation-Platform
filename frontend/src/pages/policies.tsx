import React, { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import { policiesApi } from "../utils/api";
import clsx from "clsx";

interface Policy {
  id: string;
  name: string;
  description: string | null;
  category: string;
  severity: string;
  rule_type: string;
  is_active: boolean;
  applies_to_types: string[];
  applies_to_domains: string[];
  remediation_hint: string | null;
  rule_definition: Record<string, any>;
}

const severityColor: Record<string, string> = {
  critical: "text-red-400 bg-red-400/10 border-red-400/30",
  high:     "text-orange-400 bg-orange-400/10 border-orange-400/30",
  medium:   "text-amber-400 bg-amber-400/10 border-amber-400/30",
  low:      "text-blue-400 bg-blue-400/10 border-blue-400/30",
  info:     "text-slate-400 bg-slate-400/10 border-slate-400/30",
};

const categoryColor: Record<string, string> = {
  pii:       "text-purple-400",
  quality:   "text-blue-400",
  retention: "text-amber-400",
  access:    "text-emerald-400",
  lineage:   "text-teal-400",
};

export default function PoliciesPage() {
  const [policies, setPolicies]   = useState<Policy[]>([]);
  const [loading, setLoading]     = useState(true);
  const [selected, setSelected]   = useState<Policy | null>(null);
  const [toggling, setToggling]   = useState<string | null>(null);
  const [showAll, setShowAll]     = useState(false);

  const fetch = async () => {
    setLoading(true);
    try {
      const { data } = await policiesApi.list(!showAll);
      setPolicies(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetch(); }, [showAll]);

  const handleToggle = async (id: string) => {
    setToggling(id);
    try {
      await policiesApi.toggle(id);
      await fetch();
      if (selected?.id === id) {
        const updated = policies.find((p) => p.id === id);
        if (updated) setSelected({ ...updated, is_active: !updated.is_active });
      }
    } finally {
      setToggling(null);
    }
  };

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        <div className="mb-6">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">
            governance-as-code
          </p>
          <h1 className="text-2xl font-semibold text-white">Governance Policies</h1>
          <p className="text-slate-400 text-sm mt-1">
            {policies.length} polic{policies.length !== 1 ? "ies" : "y"} loaded from version-controlled YAML definitions.
          </p>
        </div>

        {/* Toggle */}
        <div className="flex items-center gap-3 mb-5">
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={showAll}
              onChange={(e) => setShowAll(e.target.checked)}
              className="accent-[#00d4aa]"
            />
            Show inactive policies
          </label>
        </div>

        <div className="flex gap-5">
          {/* Policy list */}
          <div className="flex-1 space-y-2">
            {loading && (
              <p className="text-slate-500 text-sm font-mono">Loading policies...</p>
            )}
            {policies.map((p) => (
              <div
                key={p.id}
                onClick={() => setSelected(p)}
                className={clsx(
                  "bg-[#111827] border rounded-lg p-4 cursor-pointer transition-all",
                  selected?.id === p.id
                    ? "border-[#00d4aa]/40 bg-[#00d4aa]/5"
                    : "border-[#1e2d45] hover:border-[#1e2d45]/80 hover:bg-[#1a2235]",
                  !p.is_active && "opacity-50"
                )}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                      <span className={clsx(
                        "text-[10px] font-mono px-2 py-0.5 rounded border uppercase tracking-wider",
                        severityColor[p.severity]
                      )}>
                        {p.severity}
                      </span>
                      <span className={clsx("text-xs font-mono", categoryColor[p.category] || "text-slate-400")}>
                        {p.category}
                      </span>
                      <span className="text-[10px] font-mono text-slate-500 bg-slate-700/20 px-2 py-0.5 rounded">
                        {p.rule_type}
                      </span>
                      {!p.is_active && (
                        <span className="text-[10px] font-mono text-slate-500">INACTIVE</span>
                      )}
                    </div>
                    <p className="text-sm text-white font-mono truncate">{p.name}</p>
                    {p.description && (
                      <p className="text-xs text-slate-400 mt-1 line-clamp-2">{p.description}</p>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {!loading && policies.length === 0 && (
              <p className="text-slate-500 text-sm">No policies found.</p>
            )}
          </div>

          {/* Detail */}
          {selected && (
            <div className="w-80 bg-[#111827] border border-[#1e2d45] rounded-lg p-5 self-start sticky top-0">
              <div className="flex items-start justify-between mb-4">
                <p className="text-xs font-mono uppercase tracking-widest text-[#00d4aa]">Policy Detail</p>
                <button onClick={() => setSelected(null)} className="text-slate-500 hover:text-slate-300 text-lg">×</button>
              </div>

              <div className="flex gap-2 mb-3 flex-wrap">
                <span className={clsx("text-[10px] font-mono px-2 py-0.5 rounded border uppercase", severityColor[selected.severity])}>
                  {selected.severity}
                </span>
                <span className={clsx("text-xs font-mono", categoryColor[selected.category] || "text-slate-400")}>
                  {selected.category}
                </span>
              </div>

              <p className="text-white font-mono text-sm mb-2 break-all">{selected.name}</p>
              {selected.description && (
                <p className="text-slate-400 text-xs mb-4 leading-relaxed">{selected.description}</p>
              )}

              <div className="space-y-2 text-xs font-mono mb-4">
                <div className="flex justify-between">
                  <span className="text-slate-500">Rule type</span>
                  <span className="text-slate-200">{selected.rule_type}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Status</span>
                  <span className={selected.is_active ? "text-emerald-400" : "text-slate-500"}>
                    {selected.is_active ? "Active" : "Inactive"}
                  </span>
                </div>
                {selected.applies_to_types.length > 0 && (
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-500">Applies to</span>
                    <span className="text-slate-300 text-right">{selected.applies_to_types.join(", ")}</span>
                  </div>
                )}
                {selected.applies_to_domains.length > 0 && (
                  <div className="flex justify-between gap-2">
                    <span className="text-slate-500">Domains</span>
                    <span className="text-slate-300 text-right">{selected.applies_to_domains.join(", ")}</span>
                  </div>
                )}
              </div>

              {/* Rule definition */}
              <div className="mb-4">
                <p className="text-[10px] font-mono text-slate-500 uppercase tracking-wider mb-1.5">Rule Definition</p>
                <pre className="text-[11px] font-mono text-slate-300 bg-[#070c18] border border-[#1e2d45]
                                rounded p-3 overflow-auto max-h-40 leading-relaxed">
                  {JSON.stringify(selected.rule_definition, null, 2)}
                </pre>
              </div>

              {/* Remediation */}
              {selected.remediation_hint && (
                <div className="mb-4 p-3 bg-amber-400/5 border border-amber-400/20 rounded text-xs text-amber-300 leading-relaxed">
                  <p className="font-mono text-[10px] uppercase text-amber-500 mb-1">Remediation</p>
                  {selected.remediation_hint}
                </div>
              )}

              {/* Toggle button */}
              <button
                onClick={() => handleToggle(selected.id)}
                disabled={toggling === selected.id}
                className={clsx(
                  "w-full py-2 text-xs font-mono rounded border transition-colors disabled:opacity-50",
                  selected.is_active
                    ? "bg-red-400/5 border-red-400/20 text-red-400 hover:bg-red-400/10"
                    : "bg-emerald-400/5 border-emerald-400/20 text-emerald-400 hover:bg-emerald-400/10"
                )}
              >
                {toggling === selected.id
                  ? "Updating..."
                  : selected.is_active ? "Deactivate Policy" : "Activate Policy"}
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
