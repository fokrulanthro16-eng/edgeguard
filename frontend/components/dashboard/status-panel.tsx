"use client";

import { Cpu, HardDrive, Cog, Timer } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { formatBytes, formatDuration, formatPercent } from "@/lib/utils";
import { useMonitorStore } from "@/store/monitor-store";

function StatCard({
  icon: Icon,
  label,
  value,
  progress,
}: {
  icon: typeof Cpu;
  label: string;
  value: string;
  progress?: number;
}) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-2 p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
            <Icon className="h-3.5 w-3.5" />
            {label}
          </span>
        </div>
        <span className="text-2xl font-semibold tabular-nums">{value}</span>
        {progress !== undefined && <Progress value={progress} className="h-1.5" />}
      </CardContent>
    </Card>
  );
}

export function StatusPanel() {
  const stats = useMonitorStore((s) => s.systemStats);

  return (
    <Card>
      <CardHeader className="flex flex-col gap-2 space-y-0 pb-2">
        <div className="flex flex-row items-center justify-between">
          <CardTitle>System</CardTitle>
          {stats && (
            <Badge variant={stats.detection_engine_ready ? "safe" : "outline"}>
              {stats.detection_engine_ready ? "Privacy Engine Ready" : "Engine Unavailable"}
            </Badge>
          )}
        </div>
        {stats && (
          <div className="flex flex-wrap gap-1.5">
            {stats.monitor_state === "running" && (
              <Badge variant="safe">Screen Protection Active</Badge>
            )}
            {stats.active_rules_count > 0 && (
              <Badge variant="outline">Sensitive Data Rules Active ({stats.active_rules_count})</Badge>
            )}
            <Badge variant="outline">Processing Fully On Device</Badge>
            <Badge variant="outline">No Data Leaves This Computer</Badge>
          </div>
        )}
      </CardHeader>
      <CardContent className="grid grid-cols-2 gap-3 pt-0 sm:grid-cols-4">
        <StatCard icon={Cpu} label="CPU" value={stats ? formatPercent(stats.cpu_percent) : "--"} progress={stats?.cpu_percent} />
        <StatCard
          icon={HardDrive}
          label="Memory"
          value={stats ? formatBytes(stats.ram_used_mb) : "--"}
          progress={stats?.ram_percent}
        />
        <StatCard icon={Cog} label="Architecture" value={stats?.architecture ?? "--"} />
        <StatCard icon={Timer} label="Uptime" value={stats ? formatDuration(stats.uptime_seconds) : "--"} />
      </CardContent>
    </Card>
  );
}
