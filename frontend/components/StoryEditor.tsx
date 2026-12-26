"use client";

import { useState } from "react";
import { RefreshCw, Sparkles, MessageSquare, Type, Zap } from "lucide-react";
import { VoiceInput } from "@/components/VoiceInput";
import type { ProjectDetail } from "@/lib/types";

interface StoryEditorProps {
  project: ProjectDetail;
  onGenerateStory: () => Promise<void>;
  onReviseStory: (feedback: string) => Promise<void>;
  busy?: boolean;
}

export function StoryEditor({
  project,
  onGenerateStory,
  onReviseStory,
  busy,
}: StoryEditorProps) {
  const [feedback, setFeedback] = useState("");

  const handleRevise = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!feedback.trim()) return;
    await onReviseStory(feedback.trim());
    setFeedback("");
  };

  return (
    <div className="space-y-6">
      <div className="comic-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
              Original Prompt
            </p>
            <p className="mt-1 text-slate-200">{project.story_prompt}</p>
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              <span className="rounded-full bg-slate-800 px-2.5 py-1 text-slate-300">
                Genre: {project.genre}
              </span>
              <span className="rounded-full bg-slate-800 px-2.5 py-1 text-slate-300">
                Style: {project.style}
              </span>
              {project.tone && (
                <span className="rounded-full bg-slate-800 px-2.5 py-1 text-slate-300">
                  Tone: {project.tone}
                </span>
              )}
            </div>
          </div>
          <button
            onClick={onGenerateStory}
            disabled={busy}
            className="comic-btn-primary text-sm"
          >
            {busy ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            {project.chapters.length ? "Regenerate Story" : "Generate Story"}
          </button>
        </div>

        <form onSubmit={handleRevise} className="mt-5 flex flex-col gap-2 sm:flex-row sm:items-start">
          <input
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            placeholder="Want a twist? e.g. 'Make the ending more dramatic and add a robot sidekick'"
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:border-pop-yellow focus:outline-none"
          />
          <VoiceInput onTranscript={(text) => setFeedback(text)} compact />
          <button
            type="submit"
            disabled={busy || !feedback.trim()}
            className="comic-btn-secondary text-sm"
          >
            Revise with AI
          </button>
        </form>
      </div>

      {project.chapters.length === 0 ? (
        <div className="comic-card p-10 text-center text-slate-400">
          No storyline generated yet. Click <span className="text-pop-yellow">Generate Story</span> above to create chapters, characters, and panels.
        </div>
      ) : (
        project.chapters.map((chapter) => (
          <div key={chapter.id} className="comic-card p-6">
            <h3 className="text-lg font-bold text-white">
              {chapter.title}
              <span className="ml-2 text-xs font-normal text-slate-400">
                ({chapter.panels.length} panels)
              </span>
            </h3>
            <div className="mt-4 space-y-3">
              {chapter.panels.map((panel) => (
                <div
                  key={panel.id}
                  className="rounded-lg border border-slate-800 bg-slate-950/70 p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-pop-yellow/15 px-2 py-0.5 text-xs font-bold text-pop-yellow">
                      Scene {panel.scene_number} • Panel {panel.panel_number}
                    </span>
                    <span className="text-xs text-slate-500">{panel.status}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-200">{panel.description}</p>
                  <div className="mt-3 flex flex-wrap gap-3 text-xs">
                    {panel.dialogue && (
                      <span className="inline-flex items-center gap-1 rounded bg-sky-500/15 px-2 py-1 text-sky-300">
                        <MessageSquare className="h-3 w-3" /> {panel.dialogue}
                      </span>
                    )}
                    {panel.narration && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-2 py-1 text-amber-300">
                        <Type className="h-3 w-3" /> {panel.narration}
                      </span>
                    )}
                    {panel.sfx && (
                      <span className="inline-flex items-center gap-1 rounded bg-red-500/15 px-2 py-1 font-bold text-red-300">
                        <Zap className="h-3 w-3" /> {panel.sfx}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))
      )}
    </div>
  );
}
