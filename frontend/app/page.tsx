"use client";

import dynamic from "next/dynamic";

import { PowerButton } from "@/components/dashboard/power-button";
import { RiskIndicator } from "@/components/dashboard/risk-indicator";
import { StatusPanel } from "@/components/dashboard/status-panel";
import { AlertsFeed } from "@/components/dashboard/alerts-feed";
import { QuickScanCard } from "@/components/dashboard/quick-scan-card";
import { useSystemStatsPoll } from "@/hooks/use-system-stats";

// The charting library is only needed once the dashboard mounts client-side,
// so it's excluded from the initial server-rendered bundle.
const ConfidenceGraph = dynamic(
  () => import("@/components/dashboard/confidence-graph").then((m) => m.ConfidenceGraph),
  { ssr: false, loading: () => <div className="h-56 animate-pulse rounded-lg bg-muted" /> },
);

export default function DashboardPage() {
  useSystemStatsPoll();

  return (
    <div className="flex flex-col gap-6">
      <PowerButton />

      <RiskIndicator />

      <StatusPanel />

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="flex flex-col gap-6 lg:col-span-3">
          <ConfidenceGraph />
          <QuickScanCard />
        </div>
        <div className="lg:col-span-2">
          <AlertsFeed />
        </div>
      </div>
    </div>
  );
}
