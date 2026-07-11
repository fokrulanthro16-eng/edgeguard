"use client";

import { ShieldCheck, ShieldAlert, ShieldX, Eye, EyeOff } from "lucide-react";

import { cn } from "@/lib/utils";
import { useAlertsStore } from "@/store/alerts-store";
import { useMonitorStore } from "@/store/monitor-store";
import type { RiskLevel } from "@/lib/types";

interface RiskCopy {
  title: string;
  subtitle: string;
  icon: typeof ShieldCheck;
  tone: string;
}

const NOT_WATCHING: RiskCopy = {
  title: "Not Watching Right Now",
  subtitle: "Turn on protection above to start checking your screen",
  icon: EyeOff,
  tone: "bg-muted text-muted-foreground border-border",
};

const ALL_CLEAR: RiskCopy = {
  title: "All Clear",
  subtitle: "Nothing sensitive spotted on your screen so far",
  icon: Eye,
  tone: "bg-emerald-500/10 text-emerald-600 border-emerald-500/30 dark:text-emerald-400",
};

const RISK_COPY: Record<RiskLevel, RiskCopy> = {
  safe: ALL_CLEAR,
  low: {
    title: "Low Concern",
    subtitle: "Something minor was spotted -- probably nothing to worry about",
    icon: ShieldCheck,
    tone: "bg-emerald-500/10 text-emerald-600 border-emerald-500/30 dark:text-emerald-400",
  },
  medium: {
    title: "Take a Look",
    subtitle: "EdgeGuard noticed something that might be worth checking",
    icon: ShieldAlert,
    tone: "bg-amber-500/10 text-amber-600 border-amber-500/30 dark:text-amber-400",
  },
  high: {
    title: "Sensitive Info Spotted",
    subtitle: "Personal or private information was visible on your screen",
    icon: ShieldAlert,
    tone: "bg-orange-500/10 text-orange-600 border-orange-500/30 dark:text-orange-400",
  },
  critical: {
    title: "Act Now",
    subtitle: "Something highly sensitive (like a password) was visible",
    icon: ShieldX,
    tone: "bg-red-500/10 text-red-600 border-red-500/30 dark:text-red-400",
  },
};

export function RiskIndicator() {
  const monitorState = useMonitorStore((s) => s.monitorState);
  const latest = useAlertsStore((s) => s.detections[0]);

  const copy: RiskCopy = monitorState !== "running" ? NOT_WATCHING : latest ? RISK_COPY[latest.risk_level] : ALL_CLEAR;
  const Icon = copy.icon;

  return (
    <div className={cn("flex items-center gap-4 rounded-xl border p-5", copy.tone)}>
      <Icon className="h-10 w-10 shrink-0" strokeWidth={1.75} />
      <div>
        <p className="text-lg font-semibold leading-tight">{copy.title}</p>
        <p className="text-sm opacity-90">{copy.subtitle}</p>
      </div>
    </div>
  );
}
