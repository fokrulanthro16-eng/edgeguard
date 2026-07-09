"use client";

import { useState } from "react";
import { ScanSearch } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { RiskBadge } from "@/components/dashboard/risk-badge";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api-client";
import { DATA_TYPE_LABELS, type DetectionResponse } from "@/lib/types";

const PLACEHOLDER = "Paste some text here to scan it for sensitive information right now...";

export function QuickScanCard() {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DetectionResponse | null>(null);

  const scan = async () => {
    if (!text.trim()) return;
    setLoading(true);
    try {
      const detection = await api.detectText({ text, use_llm_verification: true });
      setResult(detection);
    } catch {
      toast.error("Scan failed -- is the EdgeGuard backend running?");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle>Quick Scan</CardTitle>
        <CardDescription>Test detection on demand, without starting continuous monitoring</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 pt-0">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={PLACEHOLDER}
          rows={4}
          className="w-full resize-none rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
        />
        <div className="flex items-center justify-between">
          <Button onClick={scan} disabled={loading || !text.trim()} size="sm">
            <ScanSearch className="h-4 w-4" />
            {loading ? "Scanning..." : "Scan Text"}
          </Button>
          {result && <RiskBadge risk={result.risk_level} />}
        </div>
        {result && (
          <div className="rounded-lg border border-border p-3 text-sm">
            {result.matches.length === 0 ? (
              <p className="text-muted-foreground">No sensitive data detected.</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {Array.from(new Set(result.matches.map((m) => m.data_type))).map((type) => (
                  <Badge key={type} variant="outline">
                    {DATA_TYPE_LABELS[type]}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
