"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { AppConfig } from "@/lib/types";

function formatTokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  return `${Math.round(n / 1000)}k`;
}

export function IdeaForm() {
  const router = useRouter();
  const [idea, setIdea] = useState("");
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [minutes, setMinutes] = useState(5);
  const [pages, setPages] = useState(5);
  const [researchModel, setResearchModel] = useState("");
  const [synthesisModel, setSynthesisModel] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getConfig()
      .then((cfg) => {
        setConfig(cfg);
        setMinutes(cfg.default_research_minutes);
        setPages(cfg.default_report_pages);
        setResearchModel(cfg.default_research_model);
        setSynthesisModel(cfg.default_synthesis_model);
      })
      .catch(() => setConfig(null));
  }, []);

  const estimatedTokens = config
    ? config.dimension_count * minutes * config.est_tokens_per_agent_minute +
      config.est_synthesis_tokens
    : null;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (idea.trim().length < 10 || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const run = await api.createRun(idea.trim(), {
        research_minutes: minutes,
        report_pages: pages,
        research_model: researchModel || undefined,
        synthesis_model: synthesisModel || undefined,
      });
      router.push(`/runs/${run.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <textarea
        value={idea}
        onChange={(e) => setIdea(e.target.value)}
        rows={4}
        placeholder="Describe your business idea in 1–3 sentences …"
        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 font-mono resize-y"
      />

      {config && (
        <div className="grid grid-cols-1 lg:grid-cols-2 2xl:grid-cols-4 gap-4">
          <div className="border border-slate-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Research time per agent: {minutes} min
            </label>
            <input
              type="range"
              min={config.min_research_minutes}
              max={config.max_research_minutes}
              value={minutes}
              onChange={(e) => setMinutes(Number(e.target.value))}
              className="w-full accent-blue-600"
            />
            {estimatedTokens && (
              <p className="text-xs text-slate-500 mt-2">
                Estimated usage: ~{formatTokens(estimatedTokens)} tokens (
                {config.dimension_count} agents × {minutes} min + synthesis)
              </p>
            )}
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Report length: {pages} page{pages > 1 ? "s" : ""}
            </label>
            <input
              type="range"
              min={config.min_report_pages}
              max={config.max_report_pages}
              value={pages}
              onChange={(e) => setPages(Number(e.target.value))}
              className="w-full accent-blue-600"
            />
            <p className="text-xs text-slate-500 mt-2">
              {pages === 1
                ? "Very concise one-pager"
                : pages <= 5
                  ? "Straight to the point"
                  : pages <= 12
                    ? "Detailed report"
                    : "Exhaustive deep-dive"}{" "}
              (~{(pages * 500).toLocaleString("en")} words)
            </p>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Research model
            </label>
            <select
              value={researchModel}
              onChange={(e) => setResearchModel(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            >
              {config.available_models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <p className="text-xs text-slate-500 mt-2">
              Runs the 6 parallel deep-research agents.
            </p>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Synthesis model
            </label>
            <select
              value={synthesisModel}
              onChange={(e) => setSynthesisModel(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            >
              {config.available_models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <p className="text-xs text-slate-500 mt-2">
              Writes the final report from all briefs.
            </p>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={idea.trim().length < 10 || submitting}
          className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {submitting ? "Starting deep research …" : "Start Deep Research"}
        </button>
        <span className="text-xs text-slate-500">
          6 parallel deep-research agents + synthesis
        </span>
      </div>
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          {error}
        </div>
      )}
    </form>
  );
}
