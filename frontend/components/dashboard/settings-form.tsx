"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { DataTypeToggleGrid } from "@/components/dashboard/data-type-toggle-grid";
import { useSettings } from "@/hooks/use-settings";
import type { RiskLevel, SettingsResponse } from "@/lib/types";
import { capitalize } from "@/lib/utils";

const RISK_OPTIONS: RiskLevel[] = ["safe", "low", "medium", "high", "critical"];

export function SettingsForm() {
  const { settings, loading, saving, update } = useSettings();
  const [draft, setDraft] = useState<SettingsResponse | null>(null);

  useEffect(() => {
    if (settings) setDraft(settings);
  }, [settings]);

  if (loading || !draft) {
    return (
      <Card>
        <CardContent className="p-6 text-sm text-muted-foreground">Loading settings...</CardContent>
      </Card>
    );
  }

  const patch = (changes: Partial<SettingsResponse>) => setDraft((prev) => (prev ? { ...prev, ...changes } : prev));

  const save = async () => {
    if (!draft) return;
    await update(draft);
    toast.success("Settings saved");
  };

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Monitoring</CardTitle>
          <CardDescription>Control how often EdgeGuard checks your screen and how it verifies results</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Capture interval</Label>
              <span className="text-sm text-muted-foreground">{draft.monitor_interval_ms} ms</span>
            </div>
            <Slider
              min={100}
              max={5000}
              step={100}
              value={draft.monitor_interval_ms}
              onChange={(e) => patch({ monitor_interval_ms: Number(e.target.value) })}
            />
          </div>

          <div className="flex items-center justify-between">
            <div>
              <Label>LLM verification</Label>
              <p className="text-sm text-muted-foreground">Confirm heuristic matches with the local Gemma model</p>
            </div>
            <Switch
              checked={draft.llm_verification_enabled}
              onCheckedChange={(checked) => patch({ llm_verification_enabled: checked })}
            />
          </div>

          <div className="flex items-center justify-between">
            <div>
              <Label>Webcam monitoring</Label>
              <p className="text-sm text-muted-foreground">Detect physical documents held up to the camera (off by default)</p>
            </div>
            <Switch checked={draft.webcam_enabled} onCheckedChange={(checked) => patch({ webcam_enabled: checked })} />
          </div>

          <div className="flex flex-col gap-2">
            <Label>Alert threshold</Label>
            <Select value={draft.risk_threshold} onValueChange={(v) => patch({ risk_threshold: v as RiskLevel })}>
              <SelectTrigger className="w-48">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {RISK_OPTIONS.map((r) => (
                  <SelectItem key={r} value={r}>
                    {capitalize(r)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Detection Categories</CardTitle>
          <CardDescription>Choose which types of sensitive data EdgeGuard should look for</CardDescription>
        </CardHeader>
        <CardContent>
          <DataTypeToggleGrid
            enabled={draft.enabled_data_types}
            onChange={(types) => patch({ enabled_data_types: types })}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>AI Model</CardTitle>
          <CardDescription>Local inference tuning -- affects speed vs. accuracy trade-offs</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Context window</Label>
              <span className="text-sm text-muted-foreground">{draft.context_window} tokens</span>
            </div>
            <Slider
              min={512}
              max={8192}
              step={256}
              value={draft.context_window}
              onChange={(e) => patch({ context_window: Number(e.target.value) })}
            />
          </div>
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Max response tokens</Label>
              <span className="text-sm text-muted-foreground">{draft.max_tokens}</span>
            </div>
            <Slider
              min={16}
              max={2048}
              step={16}
              value={draft.max_tokens}
              onChange={(e) => patch({ max_tokens: Number(e.target.value) })}
            />
          </div>
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Temperature</Label>
              <span className="text-sm text-muted-foreground">{draft.temperature.toFixed(2)}</span>
            </div>
            <Slider
              min={0}
              max={1.5}
              step={0.05}
              value={draft.temperature}
              onChange={(e) => patch({ temperature: Number(e.target.value) })}
            />
          </div>
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>CPU threads</Label>
              <span className="text-sm text-muted-foreground">{draft.threads}</span>
            </div>
            <Slider
              min={1}
              max={64}
              step={1}
              value={draft.threads}
              onChange={(e) => patch({ threads: Number(e.target.value) })}
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Alerts &amp; Storage</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          <div className="flex items-center justify-between">
            <Label>Desktop notifications</Label>
            <Switch
              checked={draft.notifications_enabled}
              onCheckedChange={(checked) => patch({ notifications_enabled: checked })}
            />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <Label>Auto-blur on critical risk</Label>
              <p className="text-sm text-muted-foreground">Immediately blur the screen for critical-risk detections</p>
            </div>
            <Switch
              checked={draft.auto_blur_on_critical}
              onCheckedChange={(checked) => patch({ auto_blur_on_critical: checked })}
            />
          </div>
          <Separator />
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>History retention</Label>
              <span className="text-sm text-muted-foreground">{draft.history_retention_days} days</span>
            </div>
            <Slider
              min={1}
              max={365}
              step={1}
              value={draft.history_retention_days}
              onChange={(e) => patch({ history_retention_days: Number(e.target.value) })}
            />
          </div>
        </CardContent>
      </Card>

      <div className="flex justify-end">
        <Button onClick={save} disabled={saving} size="lg">
          {saving ? "Saving..." : "Save Settings"}
        </Button>
      </div>
    </div>
  );
}
