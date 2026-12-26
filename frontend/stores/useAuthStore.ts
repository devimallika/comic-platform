import { create } from "zustand";
import { supabase } from "@/lib/supabase";

interface AuthUser {
  id: string;
  email?: string;
}

interface AuthState {
  user: AuthUser | null;
  loading: boolean;
  setUser: (user: AuthUser | null) => void;
  signOut: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: false,
  setUser: (user) => set({ user }),
  signOut: async () => {
    if (supabase) {
      await supabase.auth.signOut();
    }
    set({ user: null });
  },
}));
