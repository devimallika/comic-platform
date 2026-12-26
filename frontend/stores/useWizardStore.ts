import { create } from "zustand";

export type WizardStep = "story" | "characters" | "panels" | "layout" | "cover";

export const WIZARD_STEPS: WizardStep[] = [
  "story",
  "characters",
  "panels",
  "layout",
  "cover",
];

interface WizardState {
  currentStep: WizardStep;
  completedSteps: WizardStep[];
  loading: boolean;
  error: string | null;
  setStep: (step: WizardStep) => void;
  markCompleted: (step: WizardStep) => void;
  approveStep: () => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useWizardStore = create<WizardState>((set) => ({
  currentStep: "story",
  completedSteps: [],
  loading: false,
  error: null,

  setStep: (step) => set({ currentStep: step, error: null }),

  markCompleted: (step) =>
    set((state) => ({
      completedSteps: state.completedSteps.includes(step)
        ? state.completedSteps
        : [...state.completedSteps, step],
    })),

  approveStep: () =>
    set((state) => {
      const idx = WIZARD_STEPS.indexOf(state.currentStep);
      const nextStep =
        idx < WIZARD_STEPS.length - 1 ? WIZARD_STEPS[idx + 1] : state.currentStep;
      const completed = state.completedSteps.includes(state.currentStep)
        ? state.completedSteps
        : [...state.completedSteps, state.currentStep];
      return {
        currentStep: nextStep,
        completedSteps: completed,
        error: null,
      };
    }),

  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  reset: () =>
    set({
      currentStep: "story",
      completedSteps: [],
      loading: false,
      error: null,
    }),
}));
