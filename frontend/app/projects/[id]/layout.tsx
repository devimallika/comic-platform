"use client";

import { useParams } from "next/navigation";
import { ProjectTabs } from "@/components/ProjectTabs";

export default function ProjectLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const params = useParams<{ id: string }>();
  const projectId = params?.id || "";

  return (
    <div>
      {projectId && <ProjectTabs projectId={projectId} />}
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">{children}</div>
    </div>
  );
}
