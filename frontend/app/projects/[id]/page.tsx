"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  Download,
  Image as ImageIcon,
  Loader2,
  Sparkles,
  Users,
  LayoutTemplate,
} from "lucide-react";
import { api } from "@/lib/api";
import { GenerationProgress } from "@/components/GenerationProgress";
import { useState } from "react";

export default function ProjectDashboardPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [triggering, setTriggering] = useState(false);

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
    refetchInterval: (query) =>
      query.state.data?.status === "generating" ? 3000 : false,
  });

  const handleGenerate = async () => {
    setTriggering(true);
    try {
      await api.generateProject(id);
      await qc.invalidateQueries({ queryKey: ["project", id] });
    } finally {
      setTriggering(false);
    }
  };

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading project...
      </div>
    );
  }

  const totalPanels = project.chapters.reduce((acc, ch) => acc + ch.panels.length, 0);
  const illustratedPanels = project.chapters.reduce(
    (acc, ch) => acc + ch.panels.filter((p) => Boolean(p.image_url)).length,
    0
  );
  const coverUrl = project.cover?.composited_url || project.cover?.image_url;

  return (
    <div className="space-y-6">
      <div className="comic-card p-6 flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-2xl">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-pop-yellow">
            <span>{project.genre}</span>
            <span>•</span>
            <span>{project.style}</span>
            <span>•</span>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-200">{project.status}</span>
          </div>
          <h1 className="mt-2 text-3xl font-black text-white">{project.title}</h1>
          <p className="mt-2 text-sm text-slate-300">{project.story_prompt}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleGenerate}
            disabled={triggering || project.status === "generating"}
            className="comic-btn-primary"
          >
            <Sparkles className="h-4 w-4" />
            {project.status === "generating" ? "Generating..." : "Run Full Pipeline"}
          </button>
          <Link href={`/projects/${id}/export`} className="comic-btn-secondary">
            <Download className="h-4 w-4" /> Export
          </Link>
        </div>
      </div>

      <GenerationProgress
        projectId={id}
        active={project.status === "generating"}
        onComplete={() => qc.invalidateQueries({ queryKey: ["project", id] })}
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[
          { label: "Characters", value: project.characters.length, icon: Users, href: `/projects/${id}/characters` },
          { label: "Panels", value: `${illustratedPanels}/${totalPanels}`, icon: ImageIcon, href: `/projects/${id}/panels` },
          { label: "Pages", value: project.pages.length, icon: LayoutTemplate, href: `/projects/${id}/pages` },
          { label: "Chapters", value: project.chapters.length, icon: BookOpen, href: `/projects/${id}/story` },
        ].map((stat) => {
          const Icon = stat.icon;
          return (
            <Link
              key={stat.label}
              href={stat.href}
              className="comic-card p-5 transition hover:-translate-y-0.5 hover:border-pop-yellow/60"
            >
              <Icon className="h-5 w-5 text-pop-yellow" />
              <p className="mt-3 text-2xl font-black text-white">{stat.value}</p>
              <p className="text-xs text-slate-400">{stat.label}</p>
            </Link>
          );
        })}
      </div>

      {coverUrl && (
        <div className="comic-card p-6 flex flex-col sm:flex-row gap-6 items-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={coverUrl}
            alt="Cover preview"
            className="h-64 w-auto rounded-lg border-2 border-slate-700 shadow-xl"
          />
          <div className="space-y-3">
            <h2 className="text-xl font-bold text-white">Cover Preview Ready</h2>
            <p className="text-sm text-slate-400">
              Jump to the Cover tab to tweak the masthead title, subtitle, or regenerate artwork.
            </p>
            <div className="flex flex-wrap gap-2">
              <Link href={`/projects/${id}/cover`} className="comic-btn-primary text-sm">
                Edit Cover
              </Link>
              <Link href={`/projects/${id}/panels`} className="comic-btn-secondary text-sm">
                Edit Panels & Bubbles
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
