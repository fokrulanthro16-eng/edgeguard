"use client";

import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { DATA_TYPE_LABELS, type SensitiveDataType } from "@/lib/types";

const ALL_TYPES = Object.keys(DATA_TYPE_LABELS) as SensitiveDataType[];

export function DataTypeToggleGrid({
  enabled,
  onChange,
}: {
  enabled: SensitiveDataType[];
  onChange: (next: SensitiveDataType[]) => void;
}) {
  const enabledSet = new Set(enabled);

  const toggle = (type: SensitiveDataType) => {
    const next = new Set(enabledSet);
    if (next.has(type)) next.delete(type);
    else next.add(type);
    onChange(Array.from(next));
  };

  return (
    <div className="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
      {ALL_TYPES.map((type) => (
        <div key={type} className="flex items-center justify-between gap-2">
          <Label htmlFor={`type-${type}`} className="cursor-pointer text-sm font-normal">
            {DATA_TYPE_LABELS[type]}
          </Label>
          <Switch id={`type-${type}`} checked={enabledSet.has(type)} onCheckedChange={() => toggle(type)} />
        </div>
      ))}
    </div>
  );
}
