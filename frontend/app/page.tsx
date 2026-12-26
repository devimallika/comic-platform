import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Download,
  Layers,
  Palette,
  Sparkles,
  Users,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    icon: BookOpen,
    title: "AI Story Engine",
    desc: "Gemini 2.5 Flash (with Groq fallback) turns a single sentence into structured chapters, scenes, dialogue, and SFX.",
  },
  {
    icon: Users,
    title: "Character Consistency",
    desc: "Detailed visual DNA injected into every panel prompt plus turnaround reference sheets saved to storage.",
  },
  {
    icon: Palette,
    title: "Free Image Generation",
    desc: "Cloudflare Workers AI (FLUX.1-schnell) with automatic AI Horde fallback when daily quota is exhausted.",
  },
  {
    icon: Layers,
    title: "Bubble & Page Editor",
    desc: "Drag speech bubbles, captions, and SFX right onto panels, then arrange 2×2, 3×2, or full-bleed A4 pages.",
  },
  {
    icon: Sparkles,
    title: "Cover Generator",
    desc: "Bold comic mastheads, issue badges, subtitles, and credits composited automatically over hero artwork.",
  },
  {
    icon: Download,
    title: "PDF & PNG Export",
    desc: "Print-ready A4 PDFs built with FPDF2 and individual high-res PNG page packs ready to share anywhere.",
  },
];

export default function LandingPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-20">
      {/* Hero */}
      <section className="mx-auto max-w-3xl text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-pop-yellow/40 bg-pop-yellow/10 px-4 py-1.5 text-xs font-bold uppercase tracking-wider text-pop-yellow">
          <Zap className="h-3.5 w-3.5" />
          100% Free Stack • No Credit Card Required
        </div>

        <h1 className="mt-6 text-4xl font-black tracking-tight text-white sm:text-6xl">
          Turn Any Story Idea Into a{" "}
          <span className="bg-gradient-to-r from-pop-yellow via-amber-400 to-pop-red bg-clip-text text-transparent">
            Complete Comic Book
          </span>
        </h1>

        <p className="mt-5 text-lg text-slate-300">
          Write the premise. Let AI generate the script, consistent cast, panel art,
          speech bubbles, cover page, and print-ready PDF — all powered by free-tier APIs.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link href="/projects/new" className="comic-btn-primary px-6 py-3 text-base">
            Create Your Comic
            <ArrowRight className="h-5 w-5" />
          </Link>
          <Link href="/projects" className="comic-btn-secondary px-6 py-3 text-base">
            View Projects
          </Link>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mt-20 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((f) => {
          const Icon = f.icon;
          return (
            <div key={f.title} className="comic-card p-6 transition hover:-translate-y-0.5 hover:border-slate-500">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg border-2 border-ink bg-pop-yellow text-ink shadow-comic-sm">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-lg font-bold text-white">{f.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{f.desc}</p>
            </div>
          );
        })}
      </section>

      {/* Free Stack Banner */}
      <section className="mt-16 comic-card border-slate-700 p-6 sm:p-8 text-center">
        <p className="text-xs font-bold uppercase tracking-widest text-slate-400">
          Powered by Free-Tier Cloud Infrastructure
        </p>
        <div className="mt-4 flex flex-wrap items-center justify-center gap-3 text-xs font-semibold text-slate-200">
          {[
            "Next.js 14",
            "FastAPI",
            "Supabase Postgres + Storage",
            "Gemini 2.5 Flash",
            "Groq Fallback",
            "Cloudflare FLUX.1-schnell",
            "AI Horde Fallback",
            "Pillow + FPDF2",
          ].map((tag) => (
            <span
              key={tag}
              className="rounded-full border border-slate-700 bg-slate-950 px-3.5 py-1.5"
            >
              {tag}
            </span>
          ))}
        </div>
      </section>
    </div>
  );
}
