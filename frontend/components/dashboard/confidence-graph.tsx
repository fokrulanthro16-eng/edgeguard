"use client";

import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { useAlertsStore } from "@/store/alerts-store";

const RISK_HEX: Record<string, string> = {
  safe: "#10b981",
  low: "#38bdf8",
  medium: "#f59e0b",
  high: "#fb923c",
  critical: "#ef4444",
};

export function ConfidenceGraph() {
  const points = useAlertsStore((s) => s.graphPoints);

  const data = points.map((p, i) => ({
    index: i,
    confidence: Math.round(p.confidence * 100),
    color: RISK_HEX[p.riskLevel] ?? RISK_HEX.safe,
  }));

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle>Detection Confidence</CardTitle>
        <CardDescription>Live confidence score of the most recent detections</CardDescription>
      </CardHeader>
      <CardContent className="h-56 pt-0">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            No detections yet -- start monitoring to see live activity here.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="confidenceFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="index" hide />
              <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} width={40} tick={{ fontSize: 11 }} />
              <Tooltip
                formatter={(value: number) => [`${value}%`, "Confidence"]}
                contentStyle={{
                  background: "hsl(var(--popover))",
                  border: "1px solid hsl(var(--border))",
                  borderRadius: 8,
                  fontSize: 12,
                }}
              />
              <Area
                type="monotone"
                dataKey="confidence"
                stroke="hsl(var(--primary))"
                strokeWidth={2}
                fill="url(#confidenceFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
