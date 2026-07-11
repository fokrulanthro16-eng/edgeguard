"use client";

import { useEffect } from "react";

import { useSettingsStore } from "@/store/settings-store";

export function useSettings() {
  const settings = useSettingsStore((s) => s.settings);
  const loading = useSettingsStore((s) => s.loading);
  const saving = useSettingsStore((s) => s.saving);
  const error = useSettingsStore((s) => s.error);
  const load = useSettingsStore((s) => s.load);
  const update = useSettingsStore((s) => s.update);

  useEffect(() => {
    if (!settings && !loading) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { settings, loading, saving, error, reload: load, update };
}
