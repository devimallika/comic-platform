"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  Download,
  Image as ImageIcon,
  LayoutGrid,
  LayoutTemplate,
  Sparkles,
  Users,
} from "lucide-react";
import clsx from "clsx";

export function ProjectTabs({ projectId }: { projectId: string }) {
  const pathname = usePathname();
  const base = `/projects/${projectId}`;

  const tabs = [
    { href: base, label: "Overview", icon: LayoutGrid, exact: true },
    { href: `${base}/wizard`, label: "Wizard", icon: Sparkles },
    { href: `${base}/story`, label: "Story", icon: BookOpen },
    { href: `${base}/characters`, label: "Characters", icon: Users },
    { href: `${base}/panels`, label: "Panels", icon: ImageIcon },
    { href: `${base}/pages`, label: "Pages", icon: LayoutTemplate },
    { href: `${base}/cover`, label: "Cover", icon: Sparkles },
    { href: `${base}/export`, label: "Export", icon: Download },
  ];

  return (
    <div className="border-b border-slate-800 bg-slate-950/60">
      <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 py-2 sm:px-6">
        {tabs.map((tab) => {
          const active = tab.exact
            ? pathname === tab.href
            : pathname?.startsWith(tab.href);
          const Icon = tab.icon;
          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={clsx(
                "inline-flex shrink-0 items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition",
                active
                  ? "bg-pop-yellow text-ink shadow-comic-sm"
                  : "text-slate-400 hover:bg-slate-800 hover:text-white"
              )}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </Link>
          );
        })}
      </div>
    </div>
  );
}
