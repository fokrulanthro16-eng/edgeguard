import { AlertTriangle, ShieldAlert, ShieldCheck, ShieldX, Info } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { RiskLevel } from "@/lib/types";

const RISK_CONFIG: Record<RiskLevel, { label: string; icon: typeof ShieldCheck }> = {
  safe: { label: "Safe", icon: ShieldCheck },
  low: { label: "Low", icon: Info },
  medium: { label: "Medium", icon: AlertTriangle },
  high: { label: "High", icon: ShieldAlert },
  critical: { label: "Critical", icon: ShieldX },
};

export function RiskBadge({ risk }: { risk: RiskLevel }) {
  const config = RISK_CONFIG[risk];
  const Icon = config.icon;
  return (
    <Badge variant={risk} className="gap-1">
      <Icon className="h-3 w-3" />
      {config.label}
    </Badge>
  );
}
