"use client";

import Link from "next/link";

import { api } from "@/lib/api";
import type { RunStatus, RunSummary } from "@/lib/types";

const STATUS_CHIP: Record<RunStatus, string> = {
  pending: "bg-slate-50 border-slate-200 text-slate-500",
  clarifying: "bg-blue-50 border-blue-200 text-blue-700",
  awaiting_input: "bg-yellow-50 border-yellow-200 text-yellow-700",
  researching: "bg-blue-50 border-blue-200 text-blue-700",
  synthesizing: "bg-blue-50 border-blue-200 text-blue-700",
  completed: "bg-green-50 border-green-200 text-green-700",
  partial: "bg-yellow-50 border-yellow-200 text-yellow-700",
  failed: "bg-red-50 border-red-200 text-red-700",
};

const STATUS_LABEL: Record<RunStatus, string> = {
  pending: "pending",
  clarifying: "clarifying",
  awaiting_input: "awaiting your input",
  researching: "researching",
  synthesizing: "synthesizing",
  completed: "done",
  partial: "partial",
  failed: "failed",
};

export function RunHistoryList({
  runs,
  onChanged,
}: {
  runs: RunSummary[];
  onChanged: () => void;
}) {
  async function remove(id: string) {
    try {
      await api.deleteRun(id);
      onChanged();
    } catch {
      // deletion of an active run is rejected server-side; ignore
    }
  }

  if (runs.length === 0) {
    return (
      <p className="text-sm text-slate-500">
        No research runs yet. Start your first idea above.
      </p>
    );
  }

  return (
    <div className="overflow-x-auto border border-slate-200 rounded-lg">
      <table className="w-full text-sm">
        <thead className="bg-slate-50">
          <tr>
            <th className="text-left px-3 py-2 font-medium text-slate-600">Idea</th>
            <th className="text-left px-3 py-2 font-medium text-slate-600">Status</th>
            <th className="text-left px-3 py-2 font-medium text-slate-600">Created</th>
            <th className="px-3 py-2" />
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.id} className="border-t border-slate-100 hover:bg-slate-50">
              <td className="px-3 py-2 max-w-md">
                <Link
                  href={`/runs/${run.id}`}
                  className="text-blue-600 hover:text-blue-700 font-medium"
                >
                  <span className="line-clamp-1">{run.idea}</span>
                </Link>
              </td>
              <td className="px-3 py-2">
                <span className="flex items-center gap-2">
                  <span
                    className={`inline-block text-xs px-2 py-0.5 rounded border ${STATUS_CHIP[run.status]}`}
                  >
                    {STATUS_LABEL[run.status]}
                  </span>
                  {run.is_demo && (
                    <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                      Demo
                    </span>
                  )}
                </span>
              </td>
              <td className="px-3 py-2 text-slate-500 text-xs whitespace-nowrap">
                {new Date(run.created_at).toLocaleString("en-GB")}
              </td>
              <td className="px-3 py-2 text-right">
                <button
                  onClick={() => remove(run.id)}
                  className="text-xs text-slate-500 hover:text-red-700"
                >
                  Delete
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
