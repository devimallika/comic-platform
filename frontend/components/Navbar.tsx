"use client";

import Link from "next/link";
import { BookOpen, Plus, Sparkles } from "lucide-react";

export function Navbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-ink bg-pop-yellow text-ink shadow-comic-sm transition group-hover:-rotate-3">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="text-xl font-extrabold tracking-tight text-white">
            Comic<span className="text-pop-yellow">Forge</span>
          </span>
        </Link>

        <nav className="flex items-center gap-3">
          <Link
            href="/projects"
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
          >
            <BookOpen className="h-4 w-4" />
            <span className="hidden sm:inline">My Comics</span>
          </Link>
          <Link href="/projects/new" className="comic-btn-primary text-sm">
            <Plus className="h-4 w-4" />
            New Comic
          </Link>
        </nav>
      </div>
    </header>
  );
}
