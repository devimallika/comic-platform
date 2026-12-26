"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { PanelGrid } from "@/components/PanelGrid";
import { PanelEditor } from "@/components/PanelEditor";
import type { Panel } from "@/lib/types";

export default function PanelsPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [selectedPanel, setSelectedPanel] = useState<Panel | null>(null);
  const [generatingAll, setGeneratingAll] = useState(false);

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
  });

  const refresh = () => qc.invalidateQueries({ queryKey: ["project", id] });

  const handleGenerateAll = async () => {
    setGeneratingAll(true);
    try {
      await api.generateAllPanels(id);
      await refresh();
    } finally {
      setGeneratingAll(false);
    }
  };

  const handleSave = async (panelId: string, body: Partial<Panel>) => {
    const updated = await api.updatePanel(panelId, body);
    setSelectedPanel(updated);
    await refresh();
  };

  const handleRegenerate = async (panelId: string) => {
    const updated = await api.regeneratePanel(panelId);
    setSelectedPanel(updated);
    await refresh();
  };

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading panels...
      </div>
    );
  }

  const allPanels = project.chapters.flatMap((ch) => ch.panels);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white">Panels & Speech Bubbles</h1>
          <p className="text-sm text-slate-400">
            Click any panel to edit dialogue, captions, SFX, drag bubbles, or regenerate artwork.
          </p>
        </div>
        <button
          onClick={handleGenerateAll}
          disabled={generatingAll || allPanels.length === 0}
          className="comic-btn-primary text-sm"
        >
          {generatingAll ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {generatingAll ? "Generating All..." : "Generate All Images"}
        </button>
      </div>

      <PanelGrid
        panels={allPanels}
        selectedId={selectedPanel?.id}
        onSelect={setSelectedPanel}
      />

      {selectedPanel && (
        <PanelEditor
          panel={selectedPanel}
          onClose={() => setSelectedPanel(null)}
          onSave={handleSave}
          onRegenerate={handleRegenerate}
        />
      )}
    </div>
  );
}
