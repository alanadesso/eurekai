"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { api } from "@/lib/api";
import type { RunDetail } from "@/lib/types";

export function ClarifyForm({
  run,
  onStarted,
}: {
  run: RunDetail;
  onStarted: () => void;
}) {
  const [answers, setAnswers] = useState<string[]>(run.questions.map(() => ""));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start(withAnswers: boolean) {
    setSubmitting(true);
    setError(null);
    try {
      await api.startResearch(run.id, withAnswers ? answers : []);
      onStarted();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      {run.brief_md && (
        <div>
          <h4 className="text-sm font-semibold text-slate-800 mb-2">
            Refined research brief
          </h4>
          <div className="border-l-4 border-blue-500 bg-blue-50/50 p-4 rounded-r-lg">
            <div className="report-markdown text-sm text-slate-700">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{run.brief_md}</ReactMarkdown>
            </div>
          </div>
        </div>
      )}

      <div>
        <h4 className="text-sm font-semibold text-slate-800 mb-2">
          Clarifying questions{" "}
          <span className="font-normal text-slate-500">
            (optional — answers sharpen the research)
          </span>
        </h4>
        <div className="space-y-3">
          {run.questions.map((q, i) => (
            <div key={i}>
              <label className="block text-sm text-slate-700 mb-1">{q}</label>
              <textarea
                value={answers[i]}
                onChange={(e) =>
                  setAnswers((a) => a.map((v, j) => (j === i ? e.target.value : v)))
                }
                rows={2}
                placeholder="Leave empty to let the agents decide"
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 font-mono resize-y"
              />
            </div>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={() => start(true)}
          disabled={submitting}
          className="btn-primary disabled:opacity-50"
        >
          {submitting ? "Starting …" : "Start research with answers"}
        </button>
        <button
          onClick={() => start(false)}
          disabled={submitting}
          className="btn-secondary disabled:opacity-50"
        >
          Skip questions & start
        </button>
      </div>
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          {error}
        </div>
      )}
    </div>
  );
}
