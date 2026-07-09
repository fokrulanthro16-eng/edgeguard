import { create } from "zustand";

import { api } from "@/lib/api-client";
import type { SettingsResponse, SettingsUpdateRequest } from "@/lib/types";

interface SettingsStoreState {
  settings: SettingsResponse | null;
  loading: boolean;
  saving: boolean;
  error: string | null;
  load: () => Promise<void>;
  update: (changes: SettingsUpdateRequest) => Promise<void>;
}

export const useSettingsStore = create<SettingsStoreState>((set) => ({
  settings: null,
  loading: false,
  saving: false,
  error: null,
  load: async () => {
    set({ loading: true, error: null });
    try {
      const settings = await api.getSettings();
      set({ settings, loading: false });
    } catch (err) {
      set({ loading: false, error: err instanceof Error ? err.message : "Failed to load settings" });
    }
  },
  update: async (changes) => {
    set({ saving: true, error: null });
    try {
      const settings = await api.updateSettings(changes);
      set({ settings, saving: false });
    } catch (err) {
      set({ saving: false, error: err instanceof Error ? err.message : "Failed to update settings" });
    }
  },
}));
