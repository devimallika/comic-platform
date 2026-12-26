"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Download,
  Loader2,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { api, API_URL } from "@/lib/api";
import {
  useWizardStore,
  WIZARD_STEPS,
  type WizardStep,
} from "@/stores/useWizardStore";
import { PanelEditor } from "@/components/PanelEditor";
import { ExportModal } from "@/components/ExportModal";
import type { Panel } from "@/lib/types";

const STEP_LABELS: Record<WizardStep, string> = {
  story: "Story",
  characters: "Characters",
  panels: "Panels",
  layout: "Layout",
  cover: "Cover",
};

export default function ProjectWizardPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const {
    currentStep,
    completedSteps,
    loading,
    error,
    setStep,
    markCompleted,
    approveStep,
    setLoading,
    setError,
  } = useWizardStore();

  const [panelProgress, setPanelProgress] = useState(0);
  const [panelMsg, setPanelMsg] = useState("");
  const [selectedLayout, setSelectedLayout] = useState("2x2-grid");
  const [editingPanel, setEditingPanel] = useState<Panel | null>(null);
  const [coverTitle, setCoverTitle] = useState("");
  const [coverSubtitle, setCoverSubtitle] = useState("");

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
  });

  // Hydrate completed steps & cover inputs from persisted DB project state
  useEffect(() => {
    if (!project) return;
    if (project.chapters.length > 0) markCompleted("story");
    if (project.characters.some((c) => Boolean(c.reference_image_url))) {
      markCompleted("characters");
    }
    const allP = project.chapters.flatMap((c) => c.panels);
    if (allP.length > 0 && allP.every((p) => Boolean(p.image_url))) {
      markCompleted("panels");
    }
    if (project.pages.length > 0) markCompleted("layout");
    if (project.cover?.composited_url || project.cover?.image_url) {
      markCompleted("cover");
    }
    setCoverTitle(project.cover?.title || project.title);
    setCoverSubtitle(project.cover?.subtitle || `A ${project.genre} story`);
  }, [project, markCompleted]);

  const refresh = () => qc.invalidateQueries({ queryKey: ["project", id] });

  const runAction = async (fn: () => Promise<void>) => {
    setLoading(true);
    setError(null);
    try {
      await fn();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Step failed");
    } finally {
      setLoading(false);
    }
  };

  const handleRunPanels = async () => {
    setPanelProgress(5);
    setPanelMsg("Generating panels in parallel (max 3 at a time)...");
    const es = new EventSource(`${API_URL}/projects/${id}/events`);
    for (let i = 1; i <= 30; i++) {
      es.addEventListener(`panel_${i}_done`, (ev) => {
        try {
          const data = JSON.parse((ev as MessageEvent).data || "{}");
          if (typeof data.progress === "number") setPanelProgress(data.progress);
          if (data.panel && data.total) {
            setPanelMsg(`Generated panel ${data.panel}/${data.total}...`);
          }
          refresh();
        } catch {
          // ignore
        }
      });
    }
    try {
      await runAction(async () => {
        await api.runStepPanels(id);
        setPanelProgress(100);
        setPanelMsg("All panels generated!");
        markCompleted("panels");
      });
    } finally {
      es.close();
    }
  };

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading wizard...
      </div>
    );
  }

  const allPanels = project.chapters.flatMap((c) => c.panels);
  const allPanelsDone =
    allPanels.length > 0 && allPanels.every((p) => Boolean(p.image_url));
  const stepIndex = WIZARD_STEPS.indexOf(currentStep);

  return (
    <div className="space-y-6">
      {/* Stepper Header */}
      <div className="comic-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          {WIZARD_STEPS.map((step, idx) => {
            const isCurrent = step === currentStep;
            const isDone = completedSteps.includes(step);
            const canClick = isDone || idx <= stepIndex;
            return (
              <div key={step} className="flex items-center gap-2 flex-1 min-w-[96px]">
                <button
                  type="button"
                  disabled={!canClick}
                  onClick={() => canClick && setStep(step)}
                  className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                    isCurrent
                      ? "bg-pop-yellow text-ink shadow-comic-sm"
                      : isDone
                      ? "bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30"
                      : "text-slate-500 cursor-not-allowed"
                  }`}
                >
                  <span>{isDone && !isCurrent ? "✓" : idx + 1}</span>
                  <span>{STEP_LABELS[step]}</span>
                </button>
                {idx < WIZARD_STEPS.length - 1 && (
                  <div className="hidden sm:block h-0.5 flex-1 bg-slate-800" />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-4 text-sm text-red-200">
          {error}
        </div>
      )}

      {/* STEP 1: STORY */}
      {currentStep === "story" && (
        <div className="comic-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
                Step 1/5: Story
              </p>
              <h2 className="text-2xl font-black text-white">
                {project.chapters.length ? project.title : "Generate Your Story"}
              </h2>
            </div>
            <div className="flex gap-2">
              <button
                disabled={loading}
                onClick={() =>
                  runAction(async () => {
                    await api.runStepStory(id, project.chapters.length > 0);
                    markCompleted("story");
                  })
                }
                className="comic-btn-primary text-sm"
              >
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <RefreshCw className="h-4 w-4" />
                )}
                {project.chapters.length ? "Regenerate" : "Generate Story"}
              </button>
            </div>
          </div>

          {project.chapters.length > 0 ? (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-5 space-y-2 text-sm text-slate-200">
              <p className="flex items-center gap-2 font-bold text-emerald-300">
                <CheckCircle2 className="h-4 w-4" /> Story generated!
              </p>
              <p>Title: <strong className="text-white">{project.title}</strong></p>
              <p>Genre: {project.genre} • Style: {project.style}</p>
              <p>Chapters: {project.chapters.length} • Total Panels: {allPanels.length}</p>
              <Link
                href={`/projects/${id}/story`}
                className="inline-block pt-2 text-xs font-semibold text-pop-yellow hover:underline"
              >
                View / Edit Full Story →
              </Link>
            </div>
          ) : (
            <p className="text-sm text-slate-400">
              Click <strong>Generate Story</strong> to create chapters, scenes, characters, and dialogue from your prompt.
            </p>
          )}

          <div className="flex justify-end border-t border-slate-800 pt-4">
            <button
              disabled={project.chapters.length === 0 || loading}
              onClick={approveStep}
              className="comic-btn-primary"
            >
              Approve &amp; Continue <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 2: CHARACTERS */}
      {currentStep === "characters" && (
        <div className="comic-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
                Step 2/5: Characters (512×512 FLUX.2-dev Reference Sheets)
              </p>
              <h2 className="text-2xl font-black text-white">Review Character Portraits</h2>
            </div>
            <button
              disabled={loading}
              onClick={() =>
                runAction(async () => {
                  await api.runStepCharacters(id, true);
                  markCompleted("characters");
                })
              }
              className="comic-btn-primary text-sm"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {project.characters.some((c) => c.reference_image_url)
                ? "Regenerate All Refs"
                : "Generate Ref Sheets"}
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {project.characters.map((ch) => (
              <div
                key={ch.id}
                className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950"
              >
                <div className="aspect-square bg-slate-900 flex items-center justify-center">
                  {ch.reference_image_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={ch.reference_image_url}
                      alt={ch.name}
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <span className="text-xs text-slate-500">No portrait yet</span>
                  )}
                </div>
                <div className="p-3.5 space-y-1">
                  <div className="flex items-center justify-between">
                    <p className="font-bold text-white">{ch.name}</p>
                    <span className="text-[10px] font-bold uppercase text-pop-yellow">
                      {ch.role}
                    </span>
                  </div>
                  <p className="line-clamp-3 text-xs text-slate-400">
                    {ch.description}
                  </p>
                </div>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between border-t border-slate-800 pt-4">
            <button onClick={() => setStep("story")} className="comic-btn-secondary">
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
            <div className="flex gap-2">
              <Link href={`/projects/${id}/characters`} className="comic-btn-secondary text-sm">
                Edit DNA
              </Link>
              <button
                disabled={loading || project.characters.length === 0}
                onClick={approveStep}
                className="comic-btn-primary"
              >
                Approve &amp; Continue <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 3: PANELS */}
      {currentStep === "panels" && (
        <div className="comic-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
                Step 3/5: Panels (Parallel Generation • Character Refs Attached)
              </p>
              <h2 className="text-2xl font-black text-white">Illustrate Comic Panels</h2>
            </div>
            <button
              disabled={loading}
              onClick={handleRunPanels}
              className="comic-btn-primary text-sm"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {allPanelsDone ? "Regenerate All Panels" : "Generate All Panels"}
            </button>
          </div>

          {(loading || panelProgress > 0) && (
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs text-slate-300">
                <span>{panelMsg || "Generating..."}</span>
                <span className="font-bold text-pop-yellow">{panelProgress}%</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full bg-pop-yellow transition-all duration-300"
                  style={{ width: `${Math.max(4, panelProgress)}%` }}
                />
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {allPanels.map((p) => {
              const img = p.composited_url || p.image_url;
              return (
                <button
                  key={p.id}
                  onClick={() => setEditingPanel(p)}
                  className="group relative aspect-square overflow-hidden rounded-xl border border-slate-800 bg-slate-950 text-left hover:border-pop-yellow"
                >
                  {img ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={img} alt="" className="h-full w-full object-cover" />
                  ) : (
                    <div className="flex h-full items-center justify-center text-xs text-slate-500">
                      Panel #{p.panel_number}
                    </div>
                  )}
                  <span className="absolute top-2 left-2 rounded bg-black/75 px-1.5 py-0.5 text-[10px] font-bold text-pop-yellow">
                    {img ? "✅ " : "⬜ "}#{p.panel_number}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center justify-between border-t border-slate-800 pt-4">
            <button onClick={() => setStep("characters")} className="comic-btn-secondary">
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
            <button
              disabled={loading || !allPanelsDone}
              onClick={approveStep}
              className="comic-btn-primary"
            >
              Approve &amp; Continue <ArrowRight className="h-4 w-4" />
            </button>
          </div>

          {editingPanel && (
            <PanelEditor
              panel={editingPanel}
              onClose={() => setEditingPanel(null)}
              onSave={async (pid, body) => {
                const updated = await api.updatePanel(pid, body);
                setEditingPanel(updated);
                await refresh();
              }}
              onRegenerate={async (pid) => {
                const updated = await api.regeneratePanel(pid);
                setEditingPanel(updated);
                await refresh();
              }}
            />
          )}
        </div>
      )}

      {/* STEP 4: LAYOUT */}
      {currentStep === "layout" && (
        <div className="comic-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
                Step 4/5: Page Layout
              </p>
              <h2 className="text-2xl font-black text-white">Arrange Panels Into Pages</h2>
            </div>
            <div className="flex items-center gap-2">
              <select
                value={selectedLayout}
                onChange={(e) => setSelectedLayout(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                <option value="2x2-grid">2×2 Grid (4 panels/page)</option>
                <option value="3x2-grid">3×2 Grid (6 panels/page)</option>
                <option value="2x3-grid">2×3 Grid (6 panels/page)</option>
                <option value="full-bleed">Full Bleed (1 panel/page)</option>
              </select>
              <button
                disabled={loading}
                onClick={() =>
                  runAction(async () => {
                    await api.runStepLayout(id, selectedLayout);
                    markCompleted("layout");
                  })
                }
                className="comic-btn-primary text-sm"
              >
                Auto-Arrange
              </button>
            </div>
          </div>

          <p className="text-sm text-slate-400">
            {project.pages.length} page(s) configured. Need drag-and-drop tweaks?{" "}
            <Link href={`/projects/${id}/pages`} className="text-pop-yellow hover:underline">
              Open full Page Editor →
            </Link>
          </p>

          <div className="flex items-center justify-between border-t border-slate-800 pt-4">
            <button onClick={() => setStep("panels")} className="comic-btn-secondary">
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
            <button
              disabled={loading || project.pages.length === 0}
              onClick={approveStep}
              className="comic-btn-primary"
            >
              Approve &amp; Continue <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 5: COVER & EXPORT */}
      {currentStep === "cover" && (
        <div className="space-y-6">
          <div className="comic-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-pop-yellow">
                  Step 5/5: Cover &amp; Export
                </p>
                <h2 className="text-2xl font-black text-white">Generate Cover (1024×1536)</h2>
              </div>
              <button
                disabled={loading}
                onClick={() =>
                  runAction(async () => {
                    await api.runStepCover(id, true);
                    markCompleted("cover");
                  })
                }
                className="comic-btn-primary text-sm"
              >
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                {project.cover?.composited_url ? "Regenerate Cover" : "Generate Cover"}
              </button>
            </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <div className="flex items-center justify-center rounded-xl border border-slate-800 bg-slate-950 p-4">
                {project.cover?.composited_url || project.cover?.image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={project.cover.composited_url || project.cover.image_url || ""}
                    alt="Cover"
                    className="max-h-[420px] rounded-lg border-2 border-slate-700"
                  />
                ) : (
                  <span className="text-sm text-slate-500 py-16">No cover generated yet</span>
                )}
              </div>
              <div className="space-y-3">
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">Title</label>
                  <input
                    value={coverTitle}
                    onChange={(e) => setCoverTitle(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">Subtitle</label>
                  <input
                    value={coverSubtitle}
                    onChange={(e) => setCoverSubtitle(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  />
                </div>
                <button
                  disabled={loading}
                  onClick={() =>
                    runAction(async () => {
                      await api.updateCover(id, {
                        title: coverTitle,
                        subtitle: coverSubtitle,
                      });
                    })
                  }
                  className="comic-btn-secondary w-full text-sm"
                >
                  Save Cover Title
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between border-t border-slate-800 pt-4">
              <button onClick={() => setStep("layout")} className="comic-btn-secondary">
                <ArrowLeft className="h-4 w-4" /> Back
              </button>
              <Link href="/projects" className="comic-btn-secondary text-sm">
                <Download className="h-4 w-4" /> Done — Save &amp; View Projects
              </Link>
            </div>
          </div>

          <ExportModal projectId={id} />
        </div>
      )}
    </div>
  );
}
