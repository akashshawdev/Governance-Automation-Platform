import React from "react";
import Link from "next/link";
import { useRouter } from "next/router";
import clsx from "clsx";

const nav = [
  { label: "Dashboard",   href: "/",           icon: "⬛" },
  { label: "Assets",      href: "/assets",      icon: "🗄" },
  { label: "Compliance",  href: "/compliance",  icon: "✅" },
  { label: "Policies",    href: "/policies",    icon: "📋" },
  { label: "Jobs",        href: "/jobs",        icon: "⚙" },
  { label: "Reports",     href: "/reports",     icon: "📊" },
];

export default function Sidebar() {
  const router = useRouter();

  return (
    <aside className="w-56 min-h-screen bg-[#0d1323] border-r border-[#1e2d45] flex flex-col">
      {/* Logo */}
      <div className="px-5 py-6 border-b border-[#1e2d45]">
        <p className="font-mono text-xs text-[#00d4aa] uppercase tracking-widest">GAP</p>
        <p className="text-white text-sm font-medium mt-0.5">Governance Platform</p>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4">
        {nav.map(({ label, href, icon }) => {
          const active = router.pathname === href || (href !== "/" && router.pathname.startsWith(href));
          return (
            <Link key={href} href={href}>
              <span
                className={clsx(
                  "flex items-center gap-3 px-5 py-2.5 text-sm transition-colors cursor-pointer",
                  active
                    ? "text-white bg-[#00d4aa]/10 border-r-2 border-[#00d4aa]"
                    : "text-slate-400 hover:text-slate-200 hover:bg-white/5"
                )}
              >
                <span className="text-base">{icon}</span>
                {label}
              </span>
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-[#1e2d45]">
        <p className="font-mono text-[10px] text-slate-500 uppercase tracking-wider">v1.0.0</p>
      </div>
    </aside>
  );
}
