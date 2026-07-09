"use client";

import { useState } from "react";
import { ChevronLeft, ChevronRight, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RiskBadge } from "@/components/dashboard/risk-badge";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useHistory } from "@/hooks/use-history";
import { DATA_TYPE_LABELS, type RiskLevel, type SensitiveDataType } from "@/lib/types";
import { capitalize, formatRelativeTime } from "@/lib/utils";

const RISK_OPTIONS: RiskLevel[] = ["safe", "low", "medium", "high", "critical"];
const TYPE_OPTIONS = Object.keys(DATA_TYPE_LABELS) as SensitiveDataType[];

export function HistoryTable() {
  const {
    items,
    total,
    offset,
    pageSize,
    loading,
    riskFilter,
    setRiskFilter,
    typeFilter,
    setTypeFilter,
    nextPage,
    prevPage,
    clearAll,
  } = useHistory();
  const [confirmOpen, setConfirmOpen] = useState(false);

  const handleClear = async () => {
    await clearAll();
    setConfirmOpen(false);
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle>Detection History</CardTitle>
        <div className="flex items-center gap-2">
          <Select
            value={riskFilter ?? "all"}
            onValueChange={(v) => setRiskFilter(v === "all" ? undefined : (v as RiskLevel))}
          >
            <SelectTrigger className="w-36">
              <SelectValue placeholder="All risk levels" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All risk levels</SelectItem>
              {RISK_OPTIONS.map((r) => (
                <SelectItem key={r} value={r}>
                  {capitalize(r)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select
            value={typeFilter ?? "all"}
            onValueChange={(v) => setTypeFilter(v === "all" ? undefined : (v as SensitiveDataType))}
          >
            <SelectTrigger className="w-44">
              <SelectValue placeholder="All data types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All data types</SelectItem>
              {TYPE_OPTIONS.map((t) => (
                <SelectItem key={t} value={t}>
                  {DATA_TYPE_LABELS[t]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Dialog open={confirmOpen} onOpenChange={setConfirmOpen}>
            <DialogTrigger asChild>
              <Button variant="outline" size="sm">
                <Trash2 className="h-4 w-4" />
                Clear
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Clear all history?</DialogTitle>
                <DialogDescription>
                  This permanently deletes every stored detection record on this device. This cannot be undone.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <Button variant="outline" onClick={() => setConfirmOpen(false)}>
                  Cancel
                </Button>
                <Button variant="destructive" onClick={handleClear}>
                  Delete Everything
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {loading ? (
          <p className="py-8 text-center text-sm text-muted-foreground">Loading...</p>
        ) : items.length === 0 ? (
          <p className="py-8 text-center text-sm text-muted-foreground">No detections recorded yet.</p>
        ) : (
          items.map((d) => (
            <div key={d.id} className="flex flex-col gap-2 rounded-lg border border-border p-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <RiskBadge risk={d.risk_level} />
                  <span className="text-xs text-muted-foreground">{formatRelativeTime(d.created_at)}</span>
                  <Badge variant="outline" className="text-[11px] capitalize">
                    {d.source}
                  </Badge>
                </div>
                <span className="text-xs text-muted-foreground">{Math.round(d.confidence * 100)}%</span>
              </div>
              <p className="truncate text-sm text-muted-foreground">{d.raw_text_excerpt || "(no excerpt)"}</p>
              <div className="flex flex-wrap gap-1.5">
                {Array.from(new Set(d.matches.map((m) => m.data_type))).map((type) => (
                  <Badge key={type} variant="outline" className="text-[11px]">
                    {DATA_TYPE_LABELS[type]}
                  </Badge>
                ))}
              </div>
            </div>
          ))
        )}

        {total > pageSize && (
          <div className="flex items-center justify-between pt-2">
            <span className="text-xs text-muted-foreground">
              {offset + 1}-{Math.min(offset + pageSize, total)} of {total}
            </span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={prevPage} disabled={offset === 0}>
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button variant="outline" size="sm" onClick={nextPage} disabled={offset + pageSize >= total}>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
