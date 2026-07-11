"use client";

import { AnimatePresence } from "framer-motion";
import { Inbox } from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { DetectionRow } from "@/components/dashboard/detection-row";
import { useAlertsStore } from "@/store/alerts-store";

export function AlertsFeed() {
  const detections = useAlertsStore((s) => s.detections);

  return (
    <Card className="flex flex-col">
      <CardHeader className="pb-2">
        <CardTitle>Recent Alerts</CardTitle>
        <CardDescription>Things EdgeGuard has noticed on your screen recently</CardDescription>
      </CardHeader>
      <CardContent className="pt-0">
        <ScrollArea className="h-[420px] pr-3">
          {detections.length === 0 ? (
            <div className="flex h-[380px] flex-col items-center justify-center gap-2 text-muted-foreground">
              <Inbox className="h-8 w-8" />
              <p className="text-sm">No alerts yet</p>
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <AnimatePresence initial={false}>
                {detections.map((d) => (
                  <DetectionRow key={d.id} detection={d} />
                ))}
              </AnimatePresence>
            </div>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
