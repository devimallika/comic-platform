"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookOpen, LogIn, LogOut, Plus, Sparkles } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

export function Navbar() {
  const { user, signOut } = useAuth();
  const router = useRouter();

  const handleSignOut = async () => {
    await signOut();
    router.push("/login");
    router.refresh();
  };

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

        <nav className="flex items-center gap-2 sm:gap-3">
          {user ? (
            <>
              <Link
                href="/projects"
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
              >
                <BookOpen className="h-4 w-4" />
                <span className="hidden sm:inline">My Comics</span>
              </Link>
              <span className="hidden md:inline text-xs text-slate-500 max-w-[160px] truncate">
                {user.email}
              </span>
              <button
                onClick={handleSignOut}
                className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-2 text-sm font-medium text-slate-400 transition hover:bg-slate-800 hover:text-white"
                title="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
              <Link href="/projects/new" className="comic-btn-primary text-sm">
                <Plus className="h-4 w-4" />
                New Comic
              </Link>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
              >
                <LogIn className="h-4 w-4" />
                Log In
              </Link>
              <Link href="/signup" className="comic-btn-primary text-sm">
                Sign Up
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
