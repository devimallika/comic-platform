"use client";

import { useEffect, useRef, useState } from "react";
import { RefreshCw, Save, X, Plus, Trash2, Move } from "lucide-react";
import { VoiceInput } from "@/components/VoiceInput";
import type { BubblePosition, Panel } from "@/lib/types";

interface PanelEditorProps {
  panel: Panel;
  onClose: () => void;
  onSave: (panelId: string, body: Partial<Panel>) => Promise<void>;
  onRegenerate: (panelId: string) => Promise<void>;
}

export function PanelEditor({
  panel,
  onClose,
  onSave,
  onRegenerate,
}: PanelEditorProps) {
  const [description, setDescription] = useState(panel.description || "");
  const [dialogue, setDialogue] = useState(panel.dialogue || "");
  const [narration, setNarration] = useState(panel.narration || "");
  const [sfx, setSfx] = useState(panel.sfx || "");
  const [bubbles, setBubbles] = useState<BubblePosition[]>(panel.bubble_positions || []);
  const [busy, setBusy] = useState<string | null>(null);
  const [draggingIdx, setDraggingIdx] = useState<number | null>(null);
  const canvasRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setDescription(panel.description || "");
    setDialogue(panel.dialogue || "");
    setNarration(panel.narration || "");
    setSfx(panel.sfx || "");
    setBubbles(panel.bubble_positions || []);
  }, [panel]);

  const handleSave = async () => {
    setBusy("save");
    try {
      await onSave(panel.id, {
        description,
        dialogue,
        narration,
        sfx,
        bubble_positions: bubbles,
      });
    } finally {
      setBusy(null);
    }
  };

  const handleRegen = async () => {
    setBusy("regen");
    try {
      await onRegenerate(panel.id);
    } finally {
      setBusy(null);
    }
  };

  const addBubble = (type: "speech" | "caption" | "sfx") => {
    const defaultText =
      type === "speech"
        ? dialogue || "New dialogue..."
        : type === "caption"
        ? narration || "Meanwhile..."
        : sfx || "BOOM!";
    setBubbles((prev) => [
      ...prev,
      {
        id: `${type}-${Date.now()}`,
        type,
        text: defaultText,
        x: 0.1,
        y: type === "caption" ? 0.05 : type === "sfx" ? 0.2 : 0.65,
        w: type === "sfx" ? 0.34 : 0.48,
        h: 0.18,
      },
    ]);
  };

  const removeBubble = (idx: number) => {
    setBubbles((prev) => prev.filter((_, i) => i !== idx));
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (draggingIdx === null || !canvasRef.current) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const nx = Math.max(0, Math.min(0.85, (e.clientX - rect.left) / rect.width - 0.12));
    const ny = Math.max(0, Math.min(0.85, (e.clientY - rect.top) / rect.height - 0.06));
    setBubbles((prev) =>
      prev.map((b, i) => (i === draggingIdx ? { ...b, x: Number(nx.toFixed(3)), y: Number(ny.toFixed(3)) } : b))
    );
  };

  const rawImg = panel.image_url;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="comic-card max-h-[92vh] w-full max-w-5xl overflow-y-auto p-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-xl font-bold text-white">
              Edit Panel #{panel.panel_number}
              <span className="ml-2 text-xs font-normal text-slate-400">
                Scene {panel.scene_number}
              </span>
            </h2>
            <p className="text-xs text-slate-400">
              Drag bubbles on the preview canvas to position them before saving.
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* Interactive Canvas */}
          <div className="space-y-3">
            <div
              ref={canvasRef}
              onPointerMove={handlePointerMove}
              onPointerUp={() => setDraggingIdx(null)}
              onPointerLeave={() => setDraggingIdx(null)}
              className="relative aspect-square w-full overflow-hidden rounded-xl border-2 border-slate-700 bg-slate-950 select-none"
            >
              {rawImg ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={rawImg}
                  alt={`Panel ${panel.panel_number}`}
                  className="h-full w-full object-cover pointer-events-none"
                />
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-slate-500">
                  Click &ldquo;Regenerate Image&rdquo; to generate artwork
                </div>
              )}

              {bubbles.map((b, idx) => (
                <div
                  key={b.id || idx}
                  onPointerDown={() => setDraggingIdx(idx)}
                  style={{
                    left: `${(b.x || 0) * 100}%`,
                    top: `${(b.y || 0) * 100}%`,
                    width: `${(b.w || 0.45) * 100}%`,
                  }}
                  className={`absolute cursor-move rounded-lg px-2.5 py-1.5 text-xs font-bold shadow-md transition-shadow ${
                    b.type === "speech"
                      ? "rounded-2xl border-2 border-black bg-white text-black"
                      : b.type === "caption"
                      ? "border-2 border-black bg-amber-100 text-black"
                      : "bg-transparent text-center text-lg font-black tracking-wide text-pop-yellow drop-shadow-[0_2px_0_#000]"
                  } ${draggingIdx === idx ? "ring-2 ring-pop-yellow" : ""}`}
                >
                  <div className="flex items-start justify-between gap-1">
                    <Move className="h-3 w-3 shrink-0 opacity-40 mt-0.5" />
                    <span className="flex-1 leading-tight">
                      {b.text || (b.type === "speech" ? dialogue : b.type === "caption" ? narration : sfx)}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeBubble(idx);
                      }}
                      className="rounded p-0.5 hover:bg-black/10"
                    >
                      <Trash2 className="h-3 w-3 text-red-500" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => addBubble("speech")} className="comic-btn-secondary text-xs">
                <Plus className="h-3.5 w-3.5" /> Speech Bubble
              </button>
              <button type="button" onClick={() => addBubble("caption")} className="comic-btn-secondary text-xs">
                <Plus className="h-3.5 w-3.5" /> Caption
              </button>
              <button type="button" onClick={() => addBubble("sfx")} className="comic-btn-secondary text-xs">
                <Plus className="h-3.5 w-3.5" /> SFX
              </button>
            </div>
          </div>

          {/* Form Controls */}
          <div className="space-y-4">
            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Visual Scene Prompt
              </label>
              <textarea
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-sm text-white focus:border-pop-yellow focus:outline-none"
              />
            </div>

            <div>
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Dialogue (Speech Bubble)
                </label>
                <VoiceInput onTranscript={(text) => setDialogue(text)} compact />
              </div>
              <textarea
                rows={2}
                value={dialogue}
                onChange={(e) => setDialogue(e.target.value)}
                placeholder="Maya: Watch out!"
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-sm text-white focus:border-pop-yellow focus:outline-none"
              />
            </div>

            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Narration (Caption Box)
              </label>
              <input
                value={narration}
                onChange={(e) => setNarration(e.target.value)}
                placeholder="Meanwhile, beneath the city..."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-pop-yellow focus:outline-none"
              />
            </div>

            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                SFX (Sound Effect)
              </label>
              <input
                value={sfx}
                onChange={(e) => setSfx(e.target.value)}
                placeholder="WHOOSH! / BOOM!"
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm font-bold text-pop-yellow focus:border-pop-yellow focus:outline-none"
              />
            </div>

            <div className="flex flex-wrap gap-3 pt-2">
              <button
                onClick={handleSave}
                disabled={busy !== null}
                className="comic-btn-primary flex-1"
              >
                <Save className="h-4 w-4" />
                {busy === "save" ? "Compositing..." : "Save & Render Bubbles"}
              </button>
              <button
                onClick={handleRegen}
                disabled={busy !== null}
                className="comic-btn-secondary"
              >
                <RefreshCw className={`h-4 w-4 ${busy === "regen" ? "animate-spin" : ""}`} />
                {busy === "regen" ? "Drawing..." : "Regenerate Image"}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
