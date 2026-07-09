"use client";

import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api-client";
import type { DetectionResponse, RiskLevel, SensitiveDataType } from "@/lib/types";

const PAGE_SIZE = 25;

export function useHistory() {
  const [items, setItems] = useState<DetectionResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [riskFilter, setRiskFilter] = useState<RiskLevel | undefined>(undefined);
  const [typeFilter, setTypeFilter] = useState<SensitiveDataType | undefined>(undefined);

  const fetchPage = useCallback(
    async (nextOffset: number) => {
      setLoading(true);
      try {
        const result = await api.history({
          limit: PAGE_SIZE,
          offset: nextOffset,
          riskLevel: riskFilter,
          dataType: typeFilter,
        });
        setItems(result.items);
        setTotal(result.total);
        setOffset(nextOffset);
      } finally {
        setLoading(false);
      }
    },
    [riskFilter, typeFilter],
  );

  useEffect(() => {
    void fetchPage(0);
  }, [fetchPage]);

  const clearAll = useCallback(async () => {
    await api.clearHistory();
    setItems([]);
    setTotal(0);
    setOffset(0);
  }, []);

  return {
    items,
    total,
    offset,
    pageSize: PAGE_SIZE,
    loading,
    riskFilter,
    typeFilter,
    setRiskFilter,
    setTypeFilter,
    nextPage: () => fetchPage(offset + PAGE_SIZE),
    prevPage: () => fetchPage(Math.max(0, offset - PAGE_SIZE)),
    refresh: () => fetchPage(offset),
    clearAll,
  };
}
