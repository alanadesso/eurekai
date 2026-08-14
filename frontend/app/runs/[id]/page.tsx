"use client";

import Link from "next/link";
import { use, useState } from "react";

import { ClarifyForm } from "@/components/ClarifyForm";
import { Header } from "@/components/Header";
import { ReportView } from "@/components/ReportView";
import { RunProgress } from "@/components/RunProgress";
import { api } from "@/lib/api";
import { useRunPolling } from "@/lib/usePolling";

export default function RunPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { run, error, restartPolling } = useRunPolling(id);
  const [researchDoc, setResearchDoc] = useState<string | null>(null);
  const [showResearch, setShowResearch] = useState(false);
  const [researchLoading, setResearchLoading] = useState(false);

  async function toggleResearch() {
    if (showResearch) {
      setShowResearch(false);
      return;
    }
    if (!researchDoc) {
      setResearchLoading(true);
      try {
        setResearchDoc(await api.getResearchText(id));
      } catch {
        setResearchLoading(false);
        return;
      }
      setResearchLoading(false);
    }
    setShowResearch(true);
  }

  return (
    <div className="w-full px-4 sm:px-6 lg:px-10 py-6 space-y-6">
      <Header
        title="eurekai"
        description="AI-powered deep research for business ideas"
        toolstack={["Sonnet 5 (deep research)", "Opus 5 (synthesis)"]}
      >
        <Link href="/" className="text-blue-100 text-sm underline hover:text-white">
          ← Back to overview
        </Link>
      </Header>

      {error && !run && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          {error}
        </div>
      )}

      {run && (
        <>
          <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
            <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">Idea</h3>
            <div className="border-l-4 border-blue-500 bg-blue-50/50 p-4 rounded-r-lg text-sm text-slate-700">
              {run.idea}
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                research: {run.research_model}
              </span>
              <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                synthesis: {run.synthesis_model}
              </span>
              <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                budget: {run.research_minutes} min/agent
              </span>
              <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                report: {run.report_pages} page{run.report_pages > 1 ? "s" : ""}
              </span>
              {run.total_cost_usd != null && (
                <span className="inline-block text-xs px-2 py-0.5 rounded border bg-slate-50 border-slate-200 text-slate-500">
                  actual usage: ${run.total_cost_usd.toFixed(2)} (API-rate equivalent)
                </span>
              )}
            </div>
          </section>

          {run.status === "clarifying" && (
            <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
              <div className="flex items-center gap-3 pt-5">
                <span className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />
                <span className="text-sm text-slate-700">
                  Preparing your research brief and clarifying questions …
                </span>
              </div>
            </section>
          )}

          {run.status === "awaiting_input" && (
            <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
              <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">
                Before the research starts
              </h3>
              <ClarifyForm run={run} onStarted={restartPolling} />
            </section>
          )}

          <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
            <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">
              Research Progress
            </h3>
            <RunProgress run={run} onRetryStarted={restartPolling} />
            {run.status === "failed" && run.error && (
              <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm mt-3">
                {run.error}
              </div>
            )}
          </section>

          {run.report_md && (
            <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
              <div className="flex flex-wrap items-center justify-between pt-5 pb-3 gap-3">
                <h3 className="text-lg font-semibold text-slate-800">Report</h3>
                <span className="flex flex-wrap gap-2">
                  <a href={api.reportUrl(run.id)} download className="btn-secondary text-xs">
                    Download report (.md)
                  </a>
                  <a href={api.researchUrl(run.id)} download className="btn-secondary text-xs">
                    Download full research (.md)
                  </a>
                </span>
              </div>
              {run.status === "partial" && (
                <div className="bg-yellow-50 border border-yellow-200 text-yellow-700 rounded-lg px-4 py-3 text-sm mb-3">
                  Partial report — at least one dimension is missing. Failed dimensions can be retried above.
                </div>
              )}
              <ReportView markdown={run.report_md} />
            </section>
          )}

          {run.dimensions.some((d) => d.status === "completed") && (
            <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
              <div className="flex flex-wrap items-center justify-between pt-5 pb-3 gap-3">
                <h3 className="text-lg font-semibold text-slate-800">Full Research</h3>
                <button onClick={toggleResearch} className="btn-secondary text-xs">
                  {researchLoading
                    ? "Loading …"
                    : showResearch
                      ? "Hide full research"
                      : "Show full research"}
                </button>
              </div>
              <p className="text-xs text-slate-500 mb-3">
                The complete, unabridged output of all research agents — the report above
                is the condensed version of this material.
              </p>
              {showResearch && researchDoc && <ReportView markdown={researchDoc} />}
            </section>
          )}
        </>
      )}
    </div>
  );
}
