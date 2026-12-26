import { create } from "zustand";
import type { Character, Page, Panel, ProjectDetail } from "@/lib/types";

interface ProjectState {
  currentProject: ProjectDetail | null;
  loading: boolean;
  generationProgress: number;
  generationStage: string;
  setProject: (project: ProjectDetail | null) => void;
  setLoading: (loading: boolean) => void;
  setProgress: (progress: number, stage: string) => void;
  updatePanelInStore: (panel: Panel) => void;
  updateCharacterInStore: (char: Character) => void;
  updatePageInStore: (page: Page) => void;
}

export const useProjectStore = create<ProjectState>((set) => ({
  currentProject: null,
  loading: false,
  generationProgress: 0,
  generationStage: "",
  setProject: (project) => set({ currentProject: project }),
  setLoading: (loading) => set({ loading }),
  setProgress: (generationProgress, generationStage) =>
    set({ generationProgress, generationStage }),
  updatePanelInStore: (updated) =>
    set((state) => {
      if (!state.currentProject) return state;
      return {
        currentProject: {
          ...state.currentProject,
          chapters: state.currentProject.chapters.map((ch) => ({
            ...ch,
            panels: ch.panels.map((p) => (p.id === updated.id ? updated : p)),
          })),
        },
      };
    }),
  updateCharacterInStore: (updated) =>
    set((state) => {
      if (!state.currentProject) return state;
      return {
        currentProject: {
          ...state.currentProject,
          characters: state.currentProject.characters.map((c) =>
            c.id === updated.id ? updated : c
          ),
        },
      };
    }),
  updatePageInStore: (updated) =>
    set((state) => {
      if (!state.currentProject) return state;
      return {
        currentProject: {
          ...state.currentProject,
          pages: state.currentProject.pages.map((pg) =>
            pg.id === updated.id ? updated : pg
          ),
        },
      };
    }),
}));
