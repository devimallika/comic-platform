"use client";

import { Image as ImageIcon, MessageSquare, Zap } from "lucide-react";
import type { Panel } from "@/lib/types";

interface PanelGridProps {
  panels: Panel[];
  selectedId?: string | null;
  onSelect: (panel: Panel) => void;
}

export function PanelGrid({ panels, selectedId, onSelect }: PanelGridProps) {
  if (panels.length === 0) {
    return (
      <div className="comic-card p-10 text-center text-slate-400">
        No panels yet. Generate a storyline first from the Story tab or Overview.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {panels.map((panel) => {
        const imgUrl = panel.composited_url || panel.image_url;
        const selected = panel.id === selectedId;
        return (
          <button
            key={panel.id}
            onClick={() => onSelect(panel)}
            className={`comic-card overflow-hidden text-left transition hover:-translate-y-0.5 ${
              selected ? "ring-2 ring-pop-yellow border-pop-yellow" : ""
            }`}
          >
            <div className="relative aspect-square w-full bg-slate-950 flex items-center justify-center border-b border-slate-800">
              {imgUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={`${imgUrl}?t=${encodeURIComponent(panel.status + panel.dialogue.length)}`}
                  alt={`Panel ${panel.panel_number}`}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="text-center text-slate-600 p-4">
                  <ImageIcon className="mx-auto h-10 w-10 mb-2 opacity-40" />
                  <p className="text-xs">Not illustrated yet</p>
                </div>
              )}
              <span className="absolute top-2.5 left-2.5 rounded-md border border-ink bg-pop-yellow px-2 py-0.5 text-xs font-black text-ink shadow-comic-sm">
                #{panel.panel_number}
              </span>
              <span className="absolute top-2.5 right-2.5 rounded-full bg-slate-900/80 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">
                {panel.status}
              </span>
            </div>
            <div className="p-3 space-y-1.5">
              <p className="line-clamp-2 text-xs text-slate-300">{panel.description}</p>
              <div className="flex flex-wrap gap-2 text-[11px] text-slate-400">
                {panel.dialogue && (
                  <span className="inline-flex items-center gap-1 text-sky-300">
                    <MessageSquare className="h-3 w-3" /> Speech
                  </span>
                )}
                {panel.sfx && (
                  <span className="inline-flex items-center gap-1 font-bold text-red-300">
                    <Zap className="h-3 w-3" /> {panel.sfx}
                  </span>
                )}
              </div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
