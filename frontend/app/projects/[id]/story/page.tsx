"use client";

import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { StoryEditor } from "@/components/StoryEditor";

export default function StoryPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
  });

  const handleGenerate = async () => {
    setBusy(true);
    try {
      await api.generateStory(id);
      await qc.invalidateQueries({ queryKey: ["project", id] });
    } finally {
      setBusy(false);
    }
  };

  const handleRevise = async (feedback: string) => {
    setBusy(true);
    try {
      await api.reviseStory(id, feedback);
      await qc.invalidateQueries({ queryKey: ["project", id] });
    } finally {
      setBusy(false);
    }
  };

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading storyline...
      </div>
    );
  }

  return (
    <StoryEditor
      project={project}
      onGenerateStory={handleGenerate}
      onReviseStory={handleRevise}
      busy={busy}
    />
  );
}
