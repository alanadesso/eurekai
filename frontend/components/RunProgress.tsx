"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { api } from "@/lib/api";
import {
  DIMENSION_LABELS,
  type DimensionResult,
  type RunDetail,
} from "@/lib/types";

const STATUS_STYLES: Record<DimensionResult["status"], string> = {
  pending: "bg-slate-50 border-slate-200 text-slate-500",
  running: "bg-blue-50 border-blue-200 text-blue-700",
  completed: "bg-green-50 border-green-200 text-green-700",
  failed: "bg-red-50 border-red-200 text-red-700",
  timeout: "bg-yellow-50 border-yellow-200 text-yellow-700",
};

const STATUS_LABELS: Record<DimensionResult["status"], string> = {
  pending: "pending",
  running: "researching …",
  completed: "done",
  failed: "failed",
  timeout: "timed out",
};

export function RunProgress({
  run,
  onRetryStarted,
}: {
  run: RunDetail;
  onRetryStarted: () => void;
}) {
  const [retrying, setRetrying] = useState<string | null>(null);
  const [retryError, setRetryError] = useState<string | null>(null);
  const [briefs, setBriefs] = useState<Record<string, string>>({});
  const [openBrief, setOpenBrief] = useState<string | null>(null);
  const runActive = ["pending", "researching", "synthesizing"].includes(run.status);

  async function retry(dimension: string) {
    setRetrying(dimension);
    setRetryError(null);
    try {
      await api.retryDimension(run.id, dimension);
      onRetryStarted();
    } catch (e) {
      setRetryError(e instanceof Error ? e.message : String(e));
    } finally {
      setRetrying(null);
    }
  }

  async function toggleBrief(dimension: string) {
    if (openBrief === dimension) {
      setOpenBrief(null);
      return;
    }
    if (!briefs[dimension]) {
      try {
        const detail = await api.getDimension(run.id, dimension);
        if (detail.content_md) {
          setBriefs((b) => ({ ...b, [dimension]: detail.content_md! }));
        }
      } catch {
        return;
      }
    }
    setOpenBrief(dimension);
  }

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
        {run.dimensions.map((d) => (
          <div key={d.dimension} className="space-y-0">
            <div
              className={`border rounded-lg px-4 py-3 flex items-center justify-between gap-3 ${STATUS_STYLES[d.status]}`}
            >
              <div className="min-w-0">
                <div className="text-sm font-medium">{DIMENSION_LABELS[d.dimension]}</div>
                {d.error && (
                  <div className="text-xs mt-0.5 truncate" title={d.error}>
                    {d.error}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {d.status === "running" && (
                  <span className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />
                )}
                <span className="text-xs font-medium">{STATUS_LABELS[d.status]}</span>
                {d.status === "completed" && (
                  <button
                    onClick={() => toggleBrief(d.dimension)}
                    className="btn-secondary text-xs px-2 py-1"
                  >
                    {openBrief === d.dimension ? "Hide brief" : "View brief"}
                  </button>
                )}
                {!run.is_demo &&
                  !runActive &&
                  (d.status === "failed" || d.status === "timeout") && (
                    <button
                      onClick={() => retry(d.dimension)}
                      disabled={retrying !== null}
                      className="btn-secondary text-xs px-2 py-1 disabled:opacity-50"
                    >
                      {retrying === d.dimension ? "…" : "Retry"}
                    </button>
                  )}
              </div>
            </div>
            {openBrief === d.dimension && briefs[d.dimension] && (
              <div className="border border-slate-200 border-t-0 rounded-b-lg p-4 bg-slate-50 overflow-x-auto">
                <div className="report-markdown text-sm text-slate-700">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {briefs[d.dimension]}
                  </ReactMarkdown>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
      {run.status === "synthesizing" && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 text-sm text-slate-700 flex items-center gap-3">
          <span className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />
          Synthesizing — Opus is condensing the six research briefs into the report …
        </div>
      )}
      {retryError && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          {retryError}
        </div>
      )}
    </div>
  );
}
