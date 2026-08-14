"use client";

import { useEffect, useRef, useState } from "react";

import { api } from "./api";
import { TERMINAL_STATUSES, type RunDetail } from "./types";

/** Polls a run every `intervalMs` until it reaches a terminal status. */
export function useRunPolling(runId: string, intervalMs = 2500) {
  const [run, setRun] = useState<RunDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pollTick, setPollTick] = useState(0);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      try {
        const data = await api.getRun(runId);
        if (cancelled) return;
        setRun(data);
        setError(null);
        if (!TERMINAL_STATUSES.includes(data.status)) {
          timer.current = setTimeout(poll, intervalMs);
        }
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : String(e));
        timer.current = setTimeout(poll, intervalMs * 2);
      }
    }

    poll();
    return () => {
      cancelled = true;
      if (timer.current) clearTimeout(timer.current);
    };
  }, [runId, intervalMs, pollTick]);

  const restartPolling = () => setPollTick((t) => t + 1);
  return { run, error, restartPolling };
}
