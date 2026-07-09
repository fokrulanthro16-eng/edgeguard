"use client";

import { PowerButton } from "@/components/dashboard/power-button";
import { StatusPanel } from "@/components/dashboard/status-panel";
import { ConfidenceGraph } from "@/components/dashboard/confidence-graph";
import { AlertsFeed } from "@/components/dashboard/alerts-feed";
import { QuickScanCard } from "@/components/dashboard/quick-scan-card";
import { useSystemStatsPoll } from "@/hooks/use-system-stats";

export default function DashboardPage() {
  useSystemStatsPoll();

  return (
    <div className="flex flex-col gap-6">
      <PowerButton />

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
