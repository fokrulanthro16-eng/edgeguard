"use client";

import { motion } from "framer-motion";
import { Loader2, Power } from "lucide-react";

import { cn } from "@/lib/utils";
import { useMonitor } from "@/hooks/use-monitor";
import type { MonitorState } from "@/lib/types";

const STATE_COPY: Record<MonitorState, { title: string; subtitle: string }> = {
  stopped: { title: "Protection Off", subtitle: "Click to start watching your screen" },
  starting: { title: "Starting...", subtitle: "Turning on screen protection" },
  running: { title: "Protected", subtitle: "Screen Protection Active -- click to stop" },
  stopping: { title: "Stopping...", subtitle: "Shutting down safely" },
  error: { title: "Something went wrong", subtitle: "Click to try again" },
};

export function PowerButton() {
  const { monitorState, isBusy, toggle } = useMonitor();
  const running = monitorState === "running";
  const busy = isBusy || monitorState === "starting" || monitorState === "stopping";
  const copy = STATE_COPY[monitorState];

  return (
    <div className="flex flex-col items-center gap-5 py-10">
      <div className="relative flex h-56 w-56 items-center justify-center">
        {running && (
          <>
            <span className="absolute inset-0 rounded-full bg-primary/20 animate-pulse-ring" />
            <span className="absolute inset-0 rounded-full bg-primary/20 animate-pulse-ring [animation-delay:1s]" />
          </>
        )}
        <motion.button
          type="button"
          onClick={toggle}
          disabled={busy}
          whileTap={{ scale: 0.95 }}
          whileHover={{ scale: busy ? 1 : 1.03 }}
          aria-pressed={running}
          aria-label={running ? "Stop monitoring" : "Start monitoring"}
          className={cn(
            "relative flex h-48 w-48 flex-col items-center justify-center gap-3 rounded-full shadow-xl transition-colors duration-300 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-ring focus-visible:ring-offset-4 focus-visible:ring-offset-background disabled:cursor-not-allowed",
            running
              ? "bg-primary text-primary-foreground shadow-primary/30"
              : "bg-secondary text-secondary-foreground hover:bg-secondary/80",
          )}
        >
          {busy ? (
            <Loader2 className="h-14 w-14 animate-spin" />
          ) : (
            <Power className="h-14 w-14" strokeWidth={1.75} />
          )}
        </motion.button>
      </div>
      <div className="text-center">
        <h2 className="text-xl font-semibold tracking-tight">{copy.title}</h2>
        <p className="mt-1 text-sm text-muted-foreground">{copy.subtitle}</p>
      </div>
    </div>
  );
}
