"use client";

import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { PageLayoutEditor } from "@/components/PageLayoutEditor";
import type { Page } from "@/lib/types";

export default function PagesEditorPage() {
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
        Loading pages...
      </div>
    );
  }

  const allPanels = project.chapters.flatMap((ch) => ch.panels);

  return (
    <PageLayoutEditor
      pages={project.pages}
      panels={allPanels}
      onCreatePage={async (layout, panelIds) => {
        await api.createPage(id, { layout, panel_ids: panelIds });
        await refresh();
      }}
      onUpdatePage={async (pageId: string, body: Partial<Page>) => {
        await api.updatePage(pageId, body);
        await refresh();
      }}
      onComposePage={async (pageId: string) => {
        await api.composePage(pageId);
        await refresh();
      }}
      onDeletePage={async (pageId: string) => {
        await api.deletePage(pageId);
        await refresh();
      }}
    />
  );
}
