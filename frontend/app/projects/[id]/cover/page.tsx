"use client";

import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { CoverEditor } from "@/components/CoverEditor";
import type { Cover } from "@/lib/types";

export default function CoverPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
  });

  const refresh = () => qc.invalidateQueries({ queryKey: ["project", id] });

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading cover...
      </div>
    );
  }

  return (
    <CoverEditor
      cover={project.cover}
      projectTitle={project.title}
      onGenerate={async () => {
        await api.generateCover(id);
        await refresh();
      }}
      onSave={async (body: Partial<Cover>) => {
        await api.updateCover(id, body);
        await refresh();
      }}
    />
  );
}
