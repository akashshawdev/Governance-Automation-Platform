import React from "react";
import clsx from "clsx";

interface KPICardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: "up" | "down" | "neutral";
  trendValue?: string;
  color?: "teal" | "blue" | "amber" | "red" | "purple";
  icon?: React.ReactNode;
}

const colorMap = {
  teal:   { border: "border-l-[#00d4aa]", value: "text-[#00d4aa]", bg: "bg-[#00d4aa]/10" },
  blue:   { border: "border-l-[#0ea5e9]", value: "text-[#0ea5e9]", bg: "bg-[#0ea5e9]/10" },
  amber:  { border: "border-l-[#f59e0b]", value: "text-[#f59e0b]", bg: "bg-[#f59e0b]/10" },
  red:    { border: "border-l-[#ef4444]", value: "text-[#ef4444]", bg: "bg-[#ef4444]/10" },
  purple: { border: "border-l-[#818cf8]", value: "text-[#818cf8]", bg: "bg-[#818cf8]/10" },
};

export default function KPICard({
  title,
  value,
  subtitle,
  trend,
  trendValue,
  color = "teal",
  icon,
}: KPICardProps) {
  const c = colorMap[color];
  return (
    <div
      className={clsx(
        "bg-[#111827] border border-[#1e2d45] border-l-4 rounded-lg p-5",
        c.border
      )}
    >
      <div className="flex items-start justify-between mb-3">
        <p className="text-xs font-mono uppercase tracking-widest text-slate-400">{title}</p>
        {icon && (
          <div className={clsx("p-2 rounded-md", c.bg)}>
            {icon}
          </div>
        )}
      </div>
      <p className={clsx("text-3xl font-bold mb-1", c.value)}>{value}</p>
      {subtitle && <p className="text-sm text-slate-400">{subtitle}</p>}
      {trend && trendValue && (
        <div className={clsx(
          "inline-flex items-center gap-1 mt-2 text-xs font-mono px-2 py-0.5 rounded",
          trend === "up" ? "text-emerald-400 bg-emerald-400/10" :
          trend === "down" ? "text-red-400 bg-red-400/10" :
          "text-slate-400 bg-slate-400/10"
        )}>
          {trend === "up" ? "↑" : trend === "down" ? "↓" : "→"} {trendValue}
        </div>
      )}
    </div>
  );
}
