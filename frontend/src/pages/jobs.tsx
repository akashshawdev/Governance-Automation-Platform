import React, { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import { jobsApi } from "../utils/api";
import clsx from "clsx";

interface Job {
  id: string;
  celery_task_id: string | null;
  job_type: string;
  status: string;
  parameters: Record<string, any>;
  result_summary: Record<string, any>;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

const statusStyle: Record<string, string> = {
  success: "text-emerald-400 bg-emerald-400/10 border-emerald-400/30",
  failed:  "text-red-400 bg-red-400/10 border-red-400/30",
  running: "text-amber-400 bg-amber-400/10 border-amber-400/30",
  pending: "text-slate-400 bg-slate-400/10 border-slate-400/30",
};

const JOB_TYPES = [
  { type: "full_scan",        label: "Full Asset Scan",          desc: "Runs all active policies against all active assets." },
  { type: "pii_scan",         label: "PII Detection Scan",       desc: "Classifies columns for PII across all assets." },
  { type: "metadata_quality", label: "Metadata Quality Check",   desc: "Validates metadata completeness across the inventory." },
];

function duration(start: string | null, end: string | null): string {
  if (!start || !end) return "—";
  const ms = new Date(end).getTime() - new Date(start).getTime();
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

export default function JobsPage() {
  const [jobs, setJobs]         = useState<Job[]>([]);
  const [loading, setLoading]   = useState(true);
  const [triggering, setTrigg]  = useState<string | null>(null);
  const [selected, setSelected] = useState<Job | null>(null);

  const fetchJobs = async () => {
    const { data } = await jobsApi.list();
    setJobs(data);
    setLoading(false);
  };

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(fetchJobs, 5000); // poll every 5s
    return () => clearInterval(interval);
  }, []);

  const triggerJob = async (type: string) => {
    setTrigg(type);
    try {
      await jobsApi.trigger(type);
      await fetchJobs();
    } finally {
      setTrigg(null);
    }
  };

  return (
    <div className="flex min-h-screen bg-[#0a0e1a]">
      <Sidebar />

      <main className="flex-1 p-8 overflow-auto">
        <div className="mb-6">
          <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest mb-1">automation</p>
          <h1 className="text-2xl font-semibold text-white">Governance Jobs</h1>
          <p className="text-slate-400 text-sm mt-1">
            Async Celery workers — scheduled nightly, or trigger on demand.
          </p>
        </div>

        {/* Trigger cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          {JOB_TYPES.map(({ type, label, desc }) => (
            <div key={type} className="bg-[#111827] border border-[#1e2d45] rounded-lg p-4">
              <p className="text-sm text-white font-medium mb-1">{label}</p>
              <p className="text-xs text-slate-400 mb-4 leading-relaxed">{desc}</p>
              <button
                onClick={() => triggerJob(type)}
                disabled={triggering === type}
                className="w-full py-2 text-xs font-mono bg-[#00d4aa]/10 border border-[#00d4aa]/30
                           text-[#00d4aa] rounded hover:bg-[#00d4aa]/20 transition-colors disabled:opacity-50"
              >
                {triggering === type ? "Dispatching..." : "▶ Run Now"}
              </button>
            </div>
          ))}
        </div>

        <div className="flex gap-5">
          {/* Job log */}
          <div className="flex-1">
            <div className="flex items-center justify-between mb-3">
              <p className="text-xs font-mono uppercase tracking-widest text-slate-400">
                Job History ({jobs.length})
              </p>
              <button
                onClick={fetchJobs}
                className="text-xs font-mono text-slate-400 hover:text-slate-200 transition-colors"
              >
                ↻ Refresh
              </button>
            </div>

            <div className="bg-[#111827] border border-[#1e2d45] rounded-lg overflow-hidden">
              {loading && (
                <p className="p-6 text-sm text-slate-500 font-mono">Loading...</p>
              )}
              {jobs.map((job, i) => (
                <div
                  key={job.id}
                  onClick={() => setSelected(job)}
                  className={clsx(
                    "flex items-center gap-4 px-5 py-3.5 cursor-pointer transition-colors",
                    i !== jobs.length - 1 && "border-b border-[#1e2d45]/50",
                    selected?.id === job.id ? "bg-[#00d4aa]/5" : "hover:bg-[#1a2235]"
                  )}
                >
                  <span className={clsx(
                    "text-[10px] font-mono px-2 py-0.5 rounded border min-w-[64px] text-center uppercase",
                    statusStyle[job.status]
                  )}>
                    {job.status}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-slate-200 font-mono">{job.job_type}</p>
                    <p className="text-xs text-slate-500">{new Date(job.created_at).toLocaleString()}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-400 font-mono">
                      {duration(job.started_at, job.completed_at)}
                    </p>
                    {job.result_summary?.assets_scanned != null && (
                      <p className="text-[10px] text-slate-500">
                        {job.result_summary.assets_scanned} assets
                      </p>
                    )}
                  </div>
                </div>
              ))}
              {!loading && jobs.length === 0 && (
                <p className="p-6 text-sm text-slate-500">No jobs run yet. Trigger one above.</p>
              )}
            </div>
          </div>

          {/* Job detail */}
          {selected && (
            <div className="w-80 bg-[#111827] border border-[#1e2d45] rounded-lg p-5 self-start sticky top-0">
              <div className="flex items-start justify-between mb-4">
                <p className="text-xs font-mono uppercase tracking-widest text-[#00d4aa]">Job Detail</p>
                <button onClick={() => setSelected(null)} className="text-slate-500 hover:text-slate-300 text-lg">×</button>
              </div>

              <span className={clsx(
                "text-[10px] font-mono px-2 py-0.5 rounded border uppercase mb-3 inline-block",
                statusStyle[selected.status]
              )}>
                {selected.status}
              </span>

              <p className="text-white font-mono text-sm mb-4">{selected.job_type}</p>

              <div className="space-y-2 text-xs font-mono mb-4">
                {[
                  ["Created",   new Date(selected.created_at).toLocaleString()],
                  ["Started",   selected.started_at ? new Date(selected.started_at).toLocaleString() : "—"],
                  ["Completed", selected.completed_at ? new Date(selected.completed_at).toLocaleString() : "—"],
                  ["Duration",  duration(selected.started_at, selected.completed_at)],
                  ["Task ID",   selected.celery_task_id?.slice(0, 16) + "..." || "—"],
                ].map(([label, val]) => (
                  <div key={label} className="flex justify-between gap-2">
                    <span className="text-slate-500">{label}</span>
                    <span className="text-slate-300 text-right text-[11px]">{val}</span>
                  </div>
                ))}
              </div>

              {Object.keys(selected.result_summary).length > 0 && (
                <div className="mb-4">
                  <p className="text-[10px] font-mono text-slate-500 uppercase tracking-wider mb-1.5">Result Summary</p>
                  <pre className="text-[11px] font-mono text-slate-300 bg-[#070c18] border border-[#1e2d45]
                                  rounded p-3 overflow-auto max-h-48 leading-relaxed">
                    {JSON.stringify(selected.result_summary, null, 2)}
                  </pre>
                </div>
              )}

              {selected.error_message && (
                <div className="p-3 bg-red-400/5 border border-red-400/20 rounded text-xs text-red-300 font-mono leading-relaxed">
                  <p className="text-[10px] uppercase text-red-500 mb-1">Error</p>
                  {selected.error_message}
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
