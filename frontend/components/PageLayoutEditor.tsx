"use client";

import { useState } from "react";
import { LayoutTemplate, Plus, RefreshCw, Trash2, ArrowUp, ArrowDown } from "lucide-react";
import type { Page, Panel } from "@/lib/types";

interface PageLayoutEditorProps {
  pages: Page[];
  panels: Panel[];
  onCreatePage: (layout: string, panelIds: string[]) => Promise<void>;
  onUpdatePage: (pageId: string, body: Partial<Page>) => Promise<void>;
  onComposePage: (pageId: string) => Promise<void>;
  onDeletePage: (pageId: string) => Promise<void>;
}

const LAYOUT_OPTIONS = [
  { value: "2x2-grid", label: "2×2 Grid (4 panels)", cols: 2 },
  { value: "3x2-grid", label: "3×2 Grid (6 panels)", cols: 3 },
  { value: "2x3-grid", label: "2×3 Grid (6 panels)", cols: 2 },
  { value: "full-bleed", label: "Full Bleed (1 panel)", cols: 1 },
];

export function PageLayoutEditor({
  pages,
  panels,
  onCreatePage,
  onUpdatePage,
  onComposePage,
  onDeletePage,
}: PageLayoutEditorProps) {
  const [busyId, setBusyId] = useState<string | null>(null);
  const panelMap = new Map(panels.map((p) => [p.id, p]));

  const movePanel = async (page: Page, idx: number, dir: -1 | 1) => {
    const next = [...page.panel_ids];
    const target = idx + dir;
    if (target < 0 || target >= next.length) return;
    [next[idx], next[target]] = [next[target], next[idx]];
    setBusyId(page.id);
    try {
      await onUpdatePage(page.id, { panel_ids: next });
    } finally {
      setBusyId(null);
    }
  };

  const handleLayoutChange = async (page: Page, layout: string) => {
    setBusyId(page.id);
    try {
      await onUpdatePage(page.id, { layout });
    } finally {
      setBusyId(null);
    }
  };

  const handleCompose = async (pageId: string) => {
    setBusyId(pageId);
    try {
      await onComposePage(pageId);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-white">Page Layouts (A4 @ 300 DPI)</h2>
          <p className="text-sm text-slate-400">
            Choose grid layouts, reorder panels, and compose crisp comic pages.
          </p>
        </div>
        <button
          onClick={() => onCreatePage("2x2-grid", panels.slice(0, 4).map((p) => p.id))}
          className="comic-btn-primary text-sm"
        >
          <Plus className="h-4 w-4" /> Add Page
        </button>
      </div>

      {pages.length === 0 ? (
        <div className="comic-card p-10 text-center text-slate-400">
          No pages created yet. Generate a story or click &ldquo;Add Page&rdquo; above.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {pages.map((page) => {
            const cols = LAYOUT_OPTIONS.find((l) => l.value === page.layout)?.cols || 2;
            const busy = busyId === page.id;
            return (
              <div key={page.id} className="comic-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <LayoutTemplate className="h-4 w-4 text-pop-yellow" />
                    <h3 className="font-bold text-white">Page {page.page_number}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={page.layout}
                      onChange={(e) => handleLayoutChange(page, e.target.value)}
                      className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-white focus:border-pop-yellow focus:outline-none"
                    >
                      {LAYOUT_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={() => handleCompose(page.id)}
                      disabled={busy}
                      className="comic-btn-primary text-xs px-3 py-1"
                    >
                      <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />
                      Compose
                    </button>
                    <button
                      onClick={() => onDeletePage(page.id)}
                      className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-red-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Live Layout Preview */}
                <div
                  className="grid gap-2 rounded-lg border-4 border-ink bg-white p-2.5"
                  style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}
                >
                  {page.panel_ids.map((pid, idx) => {
                    const p = panelMap.get(pid);
                    const img = p?.composited_url || p?.image_url;
                    return (
                      <div
                        key={`${pid}-${idx}`}
                        className="group relative aspect-square overflow-hidden border-2 border-ink bg-slate-200"
                      >
                        {img ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img src={img} alt="" className="h-full w-full object-cover" />
                        ) : (
                          <div className="flex h-full items-center justify-center text-xs font-bold text-slate-500">
                            Panel {p?.panel_number ?? idx + 1}
                          </div>
                        )}
                        <div className="absolute bottom-1 right-1 flex gap-1 opacity-0 transition group-hover:opacity-100">
                          <button
                            onClick={() => movePanel(page, idx, -1)}
                            disabled={idx === 0}
                            className="rounded bg-black/75 p-1 text-white disabled:opacity-30"
                          >
                            <ArrowUp className="h-3 w-3" />
                          </button>
                          <button
                            onClick={() => movePanel(page, idx, 1)}
                            disabled={idx === page.panel_ids.length - 1}
                            className="rounded bg-black/75 p-1 text-white disabled:opacity-30"
                          >
                            <ArrowDown className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {page.image_url && (
                  <a
                    href={page.image_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-block text-xs font-medium text-pop-yellow hover:underline"
                  >
                    Open composed page PNG →
                  </a>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
