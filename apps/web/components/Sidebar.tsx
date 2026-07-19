"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

// Lucide-style stroke icons, inline (no icon dependency).
const svg = (children: ReactNode) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);

const icons = {
  logo: svg(<><path d="M4 12a8 8 0 1 1 8 8" /><path d="M4 12h5" /><path d="m7 9-3 3 3 3" /></>),
  dashboard: svg(<><rect x="3" y="3" width="7" height="9" rx="1" /><rect x="14" y="3" width="7" height="5" rx="1" /><rect x="14" y="12" width="7" height="9" rx="1" /><rect x="3" y="16" width="7" height="5" rx="1" /></>),
  search: svg(<><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></>),
  channels: svg(<><path d="M3 3v18h18" /><path d="m7 14 4-4 3 3 5-6" /></>),
  clock: svg(<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  apply: svg(<><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6" /><path d="M12 18v-6" /><path d="M9 15h6" /></>),
};

const NAV: { href: string; label: string; icon: ReactNode }[] = [
  { href: "/", label: "Conviction Queue", icon: icons.dashboard },
  { href: "/search", label: "Search Founders", icon: icons.search },
  { href: "/channels", label: "Channel Yield", icon: icons.channels },
  { href: "/ops/cycle-time", label: "Cycle Time", icon: icons.clock },
];

export function Sidebar() {
  const pathname = usePathname();
  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span style={{ width: 20, height: 20, display: "inline-flex" }}>{icons.logo}</span>
        <span>ECHO</span>
      </div>

      <div className="sidebar-section">Workspace</div>
      {NAV.map((n) => (
        <Link key={n.href} href={n.href} className={`nav-link${isActive(n.href) ? " active" : ""}`} aria-current={isActive(n.href) ? "page" : undefined}>
          {n.icon}
          <span>{n.label}</span>
        </Link>
      ))}

      <div className="sidebar-spacer" />

      <Link href="/apply" className="btn-apply">
        {icons.apply}
        <span>Apply</span>
      </Link>
    </aside>
  );
}
