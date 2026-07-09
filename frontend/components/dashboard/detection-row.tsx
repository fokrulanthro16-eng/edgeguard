import { motion } from "framer-motion";

import { RiskBadge } from "@/components/dashboard/risk-badge";
import { Badge } from "@/components/ui/badge";
import { DATA_TYPE_LABELS, type DetectionResponse } from "@/lib/types";
import { formatRelativeTime } from "@/lib/utils";

export function DetectionRow({ detection }: { detection: DetectionResponse }) {
  const uniqueTypes = Array.from(new Set(detection.matches.map((m) => m.data_type)));

  return (
    <motion.div
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="flex flex-col gap-2 rounded-lg border border-border p-3"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <RiskBadge risk={detection.risk_level} />
          <span className="text-xs text-muted-foreground">{formatRelativeTime(detection.created_at)}</span>
        </div>
        <span className="text-xs font-medium text-muted-foreground">
          {Math.round(detection.confidence * 100)}% confidence
        </span>
      </div>
      <p className="truncate text-sm text-muted-foreground">{detection.raw_text_excerpt || "(no text excerpt)"}</p>
      <div className="flex flex-wrap gap-1.5">
        {uniqueTypes.map((type) => (
          <Badge key={type} variant="outline" className="text-[11px]">
            {DATA_TYPE_LABELS[type]}
          </Badge>
        ))}
      </div>
    </motion.div>
  );
}
