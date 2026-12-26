"use client";

import { useRef, useState } from "react";
import { RefreshCw, Save, Upload, User } from "lucide-react";
import type { Character } from "@/lib/types";

interface CharacterCardProps {
  character: Character;
  onSave: (id: string, body: Partial<Character>) => Promise<void>;
  onGenerateRef: (id: string) => Promise<void>;
  onUploadRef: (id: string, file: File) => Promise<void>;
}

export function CharacterCard({
  character,
  onSave,
  onGenerateRef,
  onUploadRef,
}: CharacterCardProps) {
  const [description, setDescription] = useState(character.description || "");
  const [personality, setPersonality] = useState(character.personality || "");
  const [busy, setBusy] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleSave = async () => {
    setBusy("save");
    try {
      await onSave(character.id, { description, personality });
    } finally {
      setBusy(null);
    }
  };

  const handleGen = async () => {
    setBusy("gen");
    try {
      await onGenerateRef(character.id);
    } finally {
      setBusy(null);
    }
  };

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy("upload");
    try {
      await onUploadRef(character.id, file);
    } finally {
      setBusy(null);
    }
  };

  const roleColors: Record<string, string> = {
    protagonist: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30",
    antagonist: "bg-red-500/20 text-red-300 border-red-500/30",
    supporting: "bg-sky-500/20 text-sky-300 border-sky-500/30",
  };

  return (
    <div className="comic-card overflow-hidden flex flex-col">
      <div className="relative aspect-square w-full bg-slate-950 flex items-center justify-center border-b border-slate-800">
        {character.reference_image_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={character.reference_image_url}
            alt={character.name}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="text-center text-slate-500 p-4">
            <User className="mx-auto h-12 w-12 mb-2 opacity-40" />
            <p className="text-xs">No reference sheet yet</p>
          </div>
        )}
        <span
          className={`absolute top-3 left-3 rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase ${
            roleColors[character.role] || roleColors.supporting
          }`}
        >
          {character.role}
        </span>
      </div>

      <div className="p-4 space-y-3 flex-1 flex flex-col">
        <div className="flex items-baseline justify-between">
          <h3 className="text-lg font-bold text-white">{character.name}</h3>
          {character.age && (
            <span className="text-xs text-slate-400">Age {character.age}</span>
          )}
        </div>

        <div>
          <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Visual DNA (injected into every panel prompt)
          </label>
          <textarea
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-slate-200 focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Personality
          </label>
          <textarea
            rows={2}
            value={personality}
            onChange={(e) => setPersonality(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-slate-200 focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div className="mt-auto pt-2 flex flex-wrap gap-2">
          <button
            onClick={handleSave}
            disabled={busy !== null}
            className="comic-btn-secondary text-xs flex-1"
          >
            <Save className="h-3.5 w-3.5" />
            {busy === "save" ? "Saving..." : "Save DNA"}
          </button>
          <button
            onClick={handleGen}
            disabled={busy !== null}
            className="comic-btn-primary text-xs flex-1"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busy === "gen" ? "animate-spin" : ""}`} />
            {busy === "gen" ? "Generating..." : "Ref Sheet"}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            onChange={handleFile}
            className="hidden"
          />
          <button
            onClick={() => fileRef.current?.click()}
            disabled={busy !== null}
            className="comic-btn-secondary text-xs"
            title="Upload manual reference image"
          >
            <Upload className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
