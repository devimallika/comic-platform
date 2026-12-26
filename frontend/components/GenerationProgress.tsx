"use client";

import { useEffect, useState } from "react";
import { Loader2, CheckCircle2, AlertTriangle } from "lucide-react";
import { API_URL } from "@/lib/api";

interface GenerationProgressProps {
  projectId: string;
  active: boolean;
  onComplete?: () => void;
}

const STAGE_LABELS: Record<string, string> = {
  story: "Writing storyline with Gemini / Groq...",
  characters: "Designing consistent character DNA...",
  panels: "Illustrating comic panels & speech bubbles...",
  cover: "Creating cover art & masthead...",
  complete: "Comic generation complete!",
};

export function GenerationProgress({
  projectId,
  active,
  onComplete,
}: GenerationProgressProps) {
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState("story");
  const [message, setMessage] = useState("Starting pipeline...");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!active) return;
    setError(null);
    setDone(false);
    setProgress(5);

    const es = new EventSource(`${API_URL}/projects/${projectId}/events`);

    const handleEvent = (raw: MessageEvent) => {
      try {
        const data = JSON.parse(raw.data || "{}");
        if (typeof data.progress === "number") setProgress(data.progress);
        if (data.stage) {
          setStage(data.stage);
          setMessage(STAGE_LABELS[data.stage] || `Stage: ${data.stage}`);
        }
        if (data.panel_number && data.total_panels) {
          setMessage(
            `Illustrated panel ${data.panel_number} of ${data.total_panels} (${data.provider || "ai"})`
          );
        }
      } catch {
        // ignore parse errors
      }
    };

    es.addEventListener("started", handleEvent);
    es.addEventListener("story_done", handleEvent);
    es.addEventListener("characters_done", handleEvent);
    es.addEventListener("cover_started", handleEvent);
    for (let i = 1; i <= 30; i++) {
      es.addEventListener(`panel_${i}_done`, handleEvent);
    }

    es.addEventListener("complete", () => {
      setProgress(100);
      setStage("complete");
      setMessage("Comic generation complete!");
      setDone(true);
      es.close();
      onComplete?.();
    });

    es.addEventListener("error", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data || "{}");
        if (data.message) setError(data.message);
      } catch {
        // EventSource reconnect noise
      }
    });

    return () => {
      es.close();
    };
  }, [projectId, active, onComplete]);

  if (!active && !done && !error) return null;

  return (
    <div className="comic-card border-pop-yellow/50 bg-slate-900 p-5">
      <div className="flex items-center justify-between gap-3 mb-3">
        <div className="flex items-center gap-2.5">
          {error ? (
            <AlertTriangle className="h-5 w-5 text-red-400" />
          ) : done ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-400" />
          ) : (
            <Loader2 className="h-5 w-5 animate-spin text-pop-yellow" />
          )}
          <div>
            <p className="text-sm font-semibold text-white">
              {error ? "Generation failed" : done ? "Ready to edit!" : "Generating Comic"}
            </p>
            <p className="text-xs text-slate-400">{error || message}</p>
          </div>
        </div>
        <span className="text-sm font-bold text-pop-yellow">{progress}%</span>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-pop-yellow via-amber-400 to-pop-red transition-all duration-500"
          style={{ width: `${Math.max(4, progress)}%` }}
        />
      </div>
      <p className="mt-2 text-[11px] uppercase tracking-wider text-slate-500">
        Current Stage: {stage}
      </p>
    </div>
  );
}
