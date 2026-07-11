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
  const [allowlistText, setAllowlistText] = useState("");
  const [customRulesText, setCustomRulesText] = useState("");

  useEffect(() => {
    if (settings) {
      setDraft(settings);
      setAllowlistText(settings.allowlist_patterns.join("\n"));
      setCustomRulesText(settings.custom_rules.map((r) => `${r.name} = ${r.pattern}`).join("\n"));
    }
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
    const allowlist_patterns = allowlistText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean);
    const custom_rules = customRulesText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [name = "", ...rest] = line.split("=");
        return {
          name: name.trim(),
          pattern: rest.join("=").trim(),
          enabled: true,
          confidence: 0.75,
        };
      })
      .filter((rule) => rule.name && rule.pattern);

    await update({ ...draft, allowlist_patterns, custom_rules });
    toast.success("Settings saved");
  };

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Monitoring</CardTitle>
          <CardDescription>Control how often EdgeGuard checks your screen for sensitive data</CardDescription>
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
          <CardTitle>Detection Sensitivity</CardTitle>
          <CardDescription>Tune how confident a match must be before it&apos;s flagged, and how often repeated alerts are suppressed</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Confidence threshold</Label>
              <span className="text-sm text-muted-foreground">{draft.confidence_threshold.toFixed(2)}</span>
            </div>
            <Slider
              min={0}
              max={1}
              step={0.05}
              value={draft.confidence_threshold}
              onChange={(e) => patch({ confidence_threshold: Number(e.target.value) })}
            />
          </div>
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label>Repeated alert cooldown</Label>
              <span className="text-sm text-muted-foreground">{draft.detection_cooldown_seconds}s</span>
            </div>
            <Slider
              min={0}
              max={300}
              step={5}
              value={draft.detection_cooldown_seconds}
              onChange={(e) => patch({ detection_cooldown_seconds: Number(e.target.value) })}
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Custom Rules &amp; Allowlist</CardTitle>
          <CardDescription>Add your own patterns to detect, or mark known-safe values so they&apos;re never flagged</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <Label>Custom detection rules</Label>
            <p className="text-sm text-muted-foreground">One rule per line, formatted as `name = regex pattern`</p>
            <textarea
              value={customRulesText}
              onChange={(e) => setCustomRulesText(e.target.value)}
              placeholder="ticket_id = TICKET-\d{5,}"
              rows={3}
              className="w-full resize-none rounded-md border border-input bg-transparent px-3 py-2 font-mono text-sm shadow-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label>Allowlist patterns</Label>
            <p className="text-sm text-muted-foreground">One value or pattern per line -- matches here are never flagged</p>
            <textarea
              value={allowlistText}
              onChange={(e) => setAllowlistText(e.target.value)}
              placeholder="test@example.com"
              rows={3}
              className="w-full resize-none rounded-md border border-input bg-transparent px-3 py-2 font-mono text-sm shadow-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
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
          <div className="flex items-center justify-between">
            <div>
              <Label>Keep detection history</Label>
              <p className="text-sm text-muted-foreground">
                Only redacted previews and metadata are ever stored -- raw sensitive values are never saved
              </p>
            </div>
            <Switch
              checked={draft.history_enabled}
              onCheckedChange={(checked) => patch({ history_enabled: checked })}
            />
          </div>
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
              disabled={!draft.history_enabled}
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
