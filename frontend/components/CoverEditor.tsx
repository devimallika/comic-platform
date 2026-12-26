"use client";

import { useState } from "react";
import { RefreshCw, Save, Sparkles } from "lucide-react";
import type { Cover } from "@/lib/types";

interface CoverEditorProps {
  cover?: Cover | null;
  projectTitle: string;
  onGenerate: () => Promise<void>;
  onSave: (body: Partial<Cover>) => Promise<void>;
}

export function CoverEditor({
  cover,
  projectTitle,
  onGenerate,
  onSave,
}: CoverEditorProps) {
  const [title, setTitle] = useState(cover?.title || projectTitle);
  const [subtitle, setSubtitle] = useState(cover?.subtitle || "");
  const [issueLabel, setIssueLabel] = useState(cover?.issue_label || "ISSUE #1");
  const [credits, setCredits] = useState(cover?.credits || "Created with ComicForge AI");
  const [busy, setBusy] = useState<string | null>(null);

  const handleSave = async () => {
    setBusy("save");
    try {
      await onSave({ title, subtitle, issue_label: issueLabel, credits });
    } finally {
      setBusy(null);
    }
  };

  const handleGen = async () => {
    setBusy("gen");
    try {
      await onGenerate();
    } finally {
      setBusy(null);
    }
  };

  const previewUrl = cover?.composited_url || cover?.image_url;

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="comic-card overflow-hidden bg-slate-950 p-4 flex items-center justify-center">
        {previewUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={previewUrl}
            alt="Comic cover"
            className="max-h-[600px] w-auto rounded-lg border-2 border-slate-700 shadow-2xl"
          />
        ) : (
          <div className="flex aspect-[3/4] w-full max-w-sm flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-700 text-slate-500">
            <Sparkles className="h-12 w-12 mb-2 opacity-40" />
            <p className="text-sm">No cover generated yet</p>
          </div>
        )}
      </div>

      <div className="comic-card p-6 space-y-4">
        <h2 className="text-xl font-bold text-white">Cover Page Editor</h2>
        <p className="text-sm text-slate-400">
          Customize your masthead title, subtitle, issue badge, and credits.
        </p>

        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Cover Title
          </label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Subtitle / Tagline
          </label>
          <input
            value={subtitle}
            onChange={(e) => setSubtitle(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Issue Label
            </label>
            <input
              value={issueLabel}
              onChange={(e) => setIssueLabel(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-pop-yellow focus:outline-none"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Credits
            </label>
            <input
              value={credits}
              onChange={(e) => setCredits(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-pop-yellow focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3 pt-3">
          <button onClick={handleSave} disabled={busy !== null} className="comic-btn-secondary flex-1">
            <Save className="h-4 w-4" />
            {busy === "save" ? "Updating..." : "Update Typography"}
          </button>
          <button onClick={handleGen} disabled={busy !== null} className="comic-btn-primary flex-1">
            <RefreshCw className={`h-4 w-4 ${busy === "gen" ? "animate-spin" : ""}`} />
            {busy === "gen" ? "Generating..." : "Generate Cover Art"}
          </button>
        </div>
      </div>
    </div>
  );
}
