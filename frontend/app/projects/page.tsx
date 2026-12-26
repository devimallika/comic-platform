"use client";

import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Plus, Trash2, Loader2, Sparkles } from "lucide-react";
import { api } from "@/lib/api";

export default function ProjectsPage() {
  const qc = useQueryClient();
  const { data: projects, isLoading, error } = useQuery({
    queryKey: ["projects"],
    queryFn: api.listProjects,
  });

  const deleteMut = useMutation({
    mutationFn: api.deleteProject,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-black text-white">My Comics</h1>
          <p className="text-sm text-slate-400">
            Save, resume, edit, and export your comic book projects.
          </p>
        </div>
        <Link href="/projects/new" className="comic-btn-primary">
          <Plus className="h-4 w-4" /> New Comic
        </Link>
      </div>

      {isLoading && (
        <div className="flex items-center justify-center py-20 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
          Loading projects...
        </div>
      )}

      {error && (
        <div className="comic-card border-red-500/40 bg-red-500/10 p-6 text-sm text-red-200">
          Could not connect to the backend API. Make sure FastAPI is running at{" "}
          <code className="text-pop-yellow">http://localhost:8000</code>.
        </div>
      )}

      {!isLoading && !error && projects && projects.length === 0 && (
        <div className="comic-card p-14 text-center">
          <Sparkles className="mx-auto h-12 w-12 text-pop-yellow mb-3 opacity-80" />
          <h2 className="text-xl font-bold text-white">No comics yet</h2>
          <p className="mt-1 text-sm text-slate-400">
            Start with a story prompt and generate your first issue in seconds.
          </p>
          <Link href="/projects/new" className="comic-btn-primary mt-5">
            <Plus className="h-4 w-4" /> Create First Comic
          </Link>
        </div>
      )}

      {projects && projects.length > 0 && (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((p) => {
            const coverUrl = p.cover?.composited_url || p.cover?.image_url;
            return (
              <div key={p.id} className="comic-card overflow-hidden flex flex-col">
                <Link href={`/projects/${p.id}`} className="block relative aspect-[4/3] bg-slate-950 border-b border-slate-800">
                  {coverUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={coverUrl} alt={p.title} className="h-full w-full object-cover" />
                  ) : (
                    <div className="flex h-full items-center justify-center text-slate-600">
                      <BookOpen className="h-12 w-12 opacity-40" />
                    </div>
                  )}
                  <span className="absolute top-3 right-3 rounded-full bg-slate-900/85 px-2.5 py-0.5 text-[11px] font-bold uppercase text-pop-yellow">
                    {p.status}
                  </span>
                </Link>
                <div className="p-4 flex-1 flex flex-col">
                  <Link href={`/projects/${p.id}`} className="text-lg font-bold text-white hover:text-pop-yellow">
                    {p.title}
                  </Link>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-400">{p.story_prompt}</p>
                  <div className="mt-auto pt-4 flex items-center justify-between text-xs text-slate-500">
                    <div className="flex gap-2">
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">{p.genre}</span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">{p.panel_count} panels</span>
                    </div>
                    <button
                      onClick={() => deleteMut.mutate(p.id)}
                      className="rounded p-1.5 text-slate-500 hover:bg-slate-800 hover:text-red-400"
                      title="Delete project"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
