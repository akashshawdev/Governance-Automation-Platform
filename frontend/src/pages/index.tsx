import React, { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import KPICard from "../components/KPICard";
import {
  RadialBarChart, RadialBar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell,
} from "recharts";
import { reportsApi, jobsApi } from "../utils/api";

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

interface Job {
  id: string;
  job_type: string;
  status: string;
  created_at: string;
  result_summary: Record<string, any>;
}

const jobStatusColor: Record<string, string> = {
  success: "text-emerald-400",
  failed:  "text-red-400",
  running: "text-amber-400",
  pending: "text-slate-400",
};

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      reportsApi.summary().then((r) => setSummary(r.data)),
      jobsApi.list().then((r) => setJobs(r.data.slice(0, 8))),
    ]).finally(() => setLoading(false));
  }, []);

  const triggerJob = async (jobType: string) => {
    setTriggering(jobType);
    try {
      await jobsApi.trigger(jobType);
      const r = await jobsApi.list();
      setJobs(r.data.slice(0, 8));
    } finally {
      setTriggering(null);
    }
  };

  const compliancePct = summary ? Math.round(summary.overall_compliance_rate * 100) : 0;
  const scanCoverage  = summary ? Math.round(summary.scan_coverage_pct * 100) : 0;

  const radialData = [{ name: "Compliance", value: compliancePct, fill: "#00d4aa" }];

  const piiData = summary ? [
    { name: "Classified",   value: summary.pii_assets_classified,   fill: "#00d4aa" },
    { name: "Unclassified", value: summary.pii_assets_unclassified, fill: "#ef4444" },
  ] : [];

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        {/* Header */}
        <div className="mb-8">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">
            governance automation platform
          </p>
          <h1 className="text-2xl font-semibold text-white">Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">
            Real-time governance, compliance, and metadata health overview.
          </p>
        </div>

        {/* ── KPI 1, 2, 3 ── */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-8">
          {/* KPI 1: Overall Compliance Rate */}
          <KPICard
            title="Overall Compliance Rate"
            value={loading ? "—" : `${compliancePct}%`}
            subtitle="Policies passing across all assets"
            color="teal"
            trend={compliancePct >= 80 ? "up" : "down"}
            trendValue={compliancePct >= 80 ? "Above threshold" : "Below 80% target"}
          />

          {/* KPI 2: Critical Violations */}
          <KPICard
            title="Critical Violations"
            value={loading ? "—" : summary?.critical_violations ?? 0}
            subtitle="Require immediate remediation"
            color={summary && summary.critical_violations > 0 ? "red" : "teal"}
            trend={summary && summary.critical_violations === 0 ? "up" : "down"}
            trendValue={summary?.critical_violations === 0 ? "None detected" : "Action required"}
          />

          {/* KPI 3: PII Classification Coverage */}
          <KPICard
            title="PII Classification Coverage"
            value={
              loading || !summary
                ? "—"
                : `${Math.round(
                    (summary.pii_assets_classified /
                      Math.max(summary.pii_assets_classified + summary.pii_assets_unclassified, 1)) * 100
                  )}%`
            }
            subtitle={loading ? "" : `${summary?.pii_assets_unclassified} assets unclassified`}
            color="blue"
            trend={summary && summary.pii_assets_unclassified === 0 ? "up" : "down"}
            trendValue={summary?.pii_assets_unclassified === 0 ? "Fully classified" : "Gaps detected"}
          />
        </div>

        {/* ── Charts row ── */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-8">
          {/* Compliance radial */}
          <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
            <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">
              Compliance Score
            </p>
            <div className="flex items-center gap-6">
              <ResponsiveContainer width={130} height={130}>
                <RadialBarChart
                  innerRadius="60%" outerRadius="100%"
                  data={[{ value: 100, fill: "#1e2d45" }, ...radialData]}
                  startAngle={90} endAngle={-270}
                >
                  <RadialBar dataKey="value" cornerRadius={6} />
                </RadialBarChart>
              </ResponsiveContainer>
              <div>
                <p className="text-4xl font-bold text-[#00d4aa]">{compliancePct}%</p>
                <p className="text-slate-400 text-sm mt-1">of checks passing</p>
                <p className="text-slate-500 text-xs mt-2">
                  Scan coverage: <span className="text-slate-300">{scanCoverage}%</span>
                </p>
                <p className="text-slate-500 text-xs">
                  Assets total: <span className="text-slate-300">{summary?.total_assets ?? "—"}</span>
                </p>
              </div>
            </div>
          </div>

          {/* PII bar chart */}
          <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
            <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">
              PII Asset Classification
            </p>
            <ResponsiveContainer width="100%" height={130}>
              <BarChart data={piiData} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d45" />
                <XAxis dataKey="name" tick={{ fill: "#64748b", fontSize: 11 }} />
                <YAxis tick={{ fill: "#64748b", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ background: "#111827", border: "1px solid #1e2d45", borderRadius: 6 }}
                  labelStyle={{ color: "#94a3b8" }}
                  itemStyle={{ color: "#e2e8f0" }}
                />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {piiData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* ── Jobs panel ── */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {/* Trigger jobs */}
          <div className="bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
            <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">
              Run Governance Jobs
            </p>
            <div className="space-y-2">
              {[
                { type: "full_scan",        label: "Full Asset Scan" },
                { type: "pii_scan",         label: "PII Detection Scan" },
                { type: "metadata_quality", label: "Metadata Quality Check" },
              ].map(({ type, label }) => (
                <button
                  key={type}
                  onClick={() => triggerJob(type)}
                  disabled={triggering === type}
                  className="w-full text-left px-3 py-2.5 rounded bg-[#1a2235] border border-[#1e2d45]
                             hover:border-[#00d4aa]/40 hover:bg-[#00d4aa]/5 transition-colors
                             text-slate-300 text-sm font-mono disabled:opacity-50"
                >
                  {triggering === type ? "Dispatching..." : `▶ ${label}`}
                </button>
              ))}
            </div>
          </div>

          {/* Recent jobs */}
          <div className="md:col-span-2 bg-[#111827] border border-[#1e2d45] rounded-lg p-5">
            <p className="text-xs font-mono uppercase tracking-widest text-slate-400 mb-4">
              Recent Jobs
            </p>
            <div className="space-y-2">
              {jobs.length === 0 && (
                <p className="text-slate-500 text-sm">No jobs run yet.</p>
              )}
              {jobs.map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between py-2 border-b border-[#1e2d45]/40 last:border-0"
                >
                  <div>
                    <p className="text-sm text-slate-200 font-mono">{job.job_type}</p>
                    <p className="text-xs text-slate-500">
                      {new Date(job.created_at).toLocaleString()}
                    </p>
                  </div>
                  <span className={`text-xs font-mono ${jobStatusColor[job.status] || "text-slate-400"}`}>
                    {job.status.toUpperCase()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
