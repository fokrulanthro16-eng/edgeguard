"use client";

import { useEffect } from "react";

import { useSettingsStore } from "@/store/settings-store";

export function useSettings() {
  const { settings, loading, saving, error, load, update } = useSettingsStore();

  useEffect(() => {
    if (!settings && !loading) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { settings, loading, saving, error, reload: load, update };
}
