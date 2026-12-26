"use client";

import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { CharacterCard } from "@/components/CharacterCard";
import type { Character } from "@/lib/types";

export default function CharactersPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
  });

  const refresh = () => qc.invalidateQueries({ queryKey: ["project", id] });

  const handleSave = async (charId: string, body: Partial<Character>) => {
    await api.updateCharacter(charId, body);
    await refresh();
  };

  const handleGenRef = async (charId: string) => {
    await api.generateCharacterReference(charId);
    await refresh();
  };

  const handleUploadRef = async (charId: string, file: File) => {
    await api.uploadCharacterReference(charId, file);
    await refresh();
  };

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-pop-yellow" />
        Loading characters...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-black text-white">Characters & Visual DNA</h1>
        <p className="text-sm text-slate-400">
          Every character&apos;s visual description is automatically injected into every panel prompt for consistent art.
        </p>
      </div>

      {project.characters.length === 0 ? (
        <div className="comic-card p-10 text-center text-slate-400">
          No characters yet. Generate a storyline from the Story tab first.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {project.characters.map((char) => (
            <CharacterCard
              key={char.id}
              character={char}
              onSave={handleSave}
              onGenerateRef={handleGenRef}
              onUploadRef={handleUploadRef}
            />
          ))}
        </div>
      )}
    </div>
  );
}
