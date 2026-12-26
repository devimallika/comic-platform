"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { VoiceInput } from "@/components/VoiceInput";

const GENRES = [
  { id: "adventure", label: "Adventure" },
  { id: "sci-fi", label: "Sci-Fi" },
  { id: "mystery", label: "Mystery" },
  { id: "fantasy", label: "Fantasy" },
  { id: "education", label: "Education" },
];

const STYLES = [
  { id: "graphic-novel", label: "Graphic Novel", desc: "Cinematic inks & dramatic shadows" },
  { id: "anime", label: "Anime / Manga", desc: "Crisp linework & expressive lighting" },
  { id: "cartoon", label: "Cartoon", desc: "Bold outlines & vibrant flat colors" },
];

export default function NewProjectPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [storyPrompt, setStoryPrompt] = useState("");
  const [genre, setGenre] = useState("adventure");
  const [style, setStyle] = useState("graphic-novel");
  const [autoGenerate, setAutoGenerate] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storyPrompt.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const project = await api.createProject({
        title: title.trim() || undefined,
        story_prompt: storyPrompt.trim(),
        genre,
        style,
      });
      if (autoGenerate) {
        router.push(`/projects/${project.id}/wizard`);
      } else {
        router.push(`/projects/${project.id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-black text-white">Create a New Comic</h1>
      <p className="mt-1 text-sm text-slate-400">
        Describe your story idea, pick a genre and art style, and let ComicForge handle the rest.
      </p>

      <form onSubmit={handleSubmit} className="comic-card mt-8 p-6 sm:p-8 space-y-6">
        <div>
          <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
            Comic Title (optional)
          </label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Echoes of the Clocktower"
            className="mt-1.5 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Story Idea *
            </label>
            <VoiceInput
              onTranscript={(text) => setStoryPrompt(text)}
              allowUpload
            />
          </div>
          <textarea
            rows={4}
            required
            value={storyPrompt}
            onChange={(e) => setStoryPrompt(e.target.value)}
            placeholder="A curious archivist with a glowing brass compass discovers a hidden portal beneath her city library, waking a dormant guardian..."
            className="mt-1.5 w-full rounded-lg border border-slate-700 bg-slate-950 p-4 text-sm text-white placeholder-slate-500 focus:border-pop-yellow focus:outline-none"
          />
        </div>

        <div>
          <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
            Genre
          </label>
          <div className="mt-2 flex flex-wrap gap-2">
            {GENRES.map((g) => (
              <button
                key={g.id}
                type="button"
                onClick={() => setGenre(g.id)}
                className={`rounded-lg border px-3.5 py-2 text-sm font-medium transition ${
                  genre === g.id
                    ? "border-pop-yellow bg-pop-yellow text-ink"
                    : "border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-500"
                }`}
              >
                {g.label}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
            Art Style
          </label>
          <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
            {STYLES.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setStyle(s.id)}
                className={`rounded-xl border-2 p-3.5 text-left transition ${
                  style === s.id
                    ? "border-pop-yellow bg-pop-yellow/10"
                    : "border-slate-700 bg-slate-950 hover:border-slate-500"
                }`}
              >
                <p className="font-bold text-white text-sm">{s.label}</p>
                <p className="mt-1 text-xs text-slate-400">{s.desc}</p>
              </button>
            ))}
          </div>
        </div>

        <label className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/70 p-3.5 text-sm text-slate-200 cursor-pointer">
          <input
            type="checkbox"
            checked={autoGenerate}
            onChange={(e) => setAutoGenerate(e.target.checked)}
            className="h-4 w-4 accent-yellow-400"
          />
          Open the 5-Step Creation Wizard (Story → Characters → Panels → Layout → Cover)
        </label>

        {error && (
          <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={submitting || !storyPrompt.trim()}
          className="comic-btn-primary w-full py-3 text-base"
        >
          {submitting ? <Loader2 className="h-5 w-5 animate-spin" /> : <Sparkles className="h-5 w-5" />}
          {submitting ? "Creating Comic..." : "Create Comic Project"}
        </button>
      </form>
    </div>
  );
}
