"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { Header } from "@/components/Header";
import { IdeaForm } from "@/components/IdeaForm";
import { RunHistoryList } from "@/components/RunHistoryList";
import { api } from "@/lib/api";
import type { RunSummary } from "@/lib/types";

export default function HomePage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [seedMessage, setSeedMessage] = useState<string | null>(null);

  const refresh = useCallback(() => {
    api.listRuns().then(setRuns).catch(() => setRuns([]));
  }, []);

  useEffect(refresh, [refresh]);

  async function loadDemo() {
    try {
      await api.seedDemo();
      setSeedMessage(null);
      refresh();
    } catch (e) {
      setSeedMessage(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <div className="w-full px-4 sm:px-6 lg:px-10 py-6 space-y-6">
      <Header
        title="eurekai"
        description="AI-powered deep research for business ideas — feasibility, competition, market, technology, revenue, business model"
        toolstack={["Next.js", "FastAPI", "Postgres", "Claude Agent SDK", "Sonnet 5 + Opus 5"]}
      >
        <Link
          href="/how-it-works"
          className="text-blue-100 text-sm underline hover:text-white"
        >
          How it works →
        </Link>
      </Header>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">New Research</h3>
        <IdeaForm />
      </section>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <div className="flex flex-wrap items-center justify-between pt-5 pb-3 gap-3">
          <h3 className="text-lg font-semibold text-slate-800">Past Research Runs</h3>
          <button onClick={loadDemo} className="btn-secondary text-xs">
            Load demo data
          </button>
        </div>
        {seedMessage && (
          <div className="bg-yellow-50 border border-yellow-200 text-yellow-700 rounded-lg px-4 py-3 text-sm mb-3">
            {seedMessage}
          </div>
        )}
        <RunHistoryList runs={runs} onChanged={refresh} />
      </section>
    </div>
  );
}
