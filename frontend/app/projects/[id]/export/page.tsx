"use client";

import { useParams } from "next/navigation";
import { ExportModal } from "@/components/ExportModal";

export default function ExportPage() {
  const { id } = useParams<{ id: string }>();
  return <ExportModal projectId={id} />;
}
