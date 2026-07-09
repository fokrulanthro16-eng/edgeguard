"use client";

import { cn } from "@/lib/utils";
import { useMonitorStore } from "@/store/monitor-store";

export function ConnectionPill() {
  const wsConnected = useMonitorStore((s) => s.wsConnected);

  return (
    <div
      className={cn(
        "flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium",
        wsConnected
          ? "border-safe/30 bg-safe/10 text-safe"
          : "border-muted-foreground/20 bg-muted text-muted-foreground",
      )}
      title={wsConnected ? "Live connection to local backend" : "Reconnecting to local backend..."}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", wsConnected ? "bg-safe animate-pulse" : "bg-muted-foreground")} />
      {wsConnected ? "Connected" : "Reconnecting"}
    </div>
  );
}
