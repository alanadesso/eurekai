import Link from "next/link";

import { Header } from "@/components/Header";

const STEPS = [
  {
    title: "1 · Idea intake",
    body: "You describe your idea in a few sentences. A fast model (Haiku 4.5) reformulates it into a structured research brief — preserving every detail you gave, inventing nothing — and generates 2–4 clarifying questions ordered by impact (target market, geography, stage, pricing intent …).",
  },
  {
    title: "2 · Clarification checkpoint",
    body: "The run pauses and shows you the refined brief plus the questions. Every answer is optional: answer what matters, or skip entirely. Your answers are merged into the brief as a Clarifications section. Nothing is researched — and no quota spent — until you explicitly start.",
  },
  {
    title: "3 · Six parallel deep-research agents",
    body: "Six agents (Sonnet 5 by default) research simultaneously, one per dimension: Feasibility, Competitors, Market & State of the Art, Technical Challenges, Revenue Potential, Business Model. Each follows a deep-research protocol: plan research angles, run many distinct web searches with iterative refinement, open and read the key pages (not just snippets), cross-verify important figures against 2+ independent sources, and actively hunt for disconfirming evidence. Every factual claim carries an inline source link.",
  },
  {
    title: "4 · Synthesis",
    body: "A synthesis agent (Opus 5 by default) condenses the six briefs into the final report at your chosen length: executive summary, one section per dimension, a verdict table scoring each dimension 1–10 with a pursue / pivot / pass recommendation, and key sources. It uses only the researched material — missing briefs are flagged, never invented.",
  },
  {
    title: "5 · Results",
    body: "You get the condensed report rendered in the app, each agent's full unabridged brief (View brief / Show full research), and two markdown downloads: the report alone, or the full research document with all briefs as an appendix. Everything is stored locally in Postgres.",
  },
];

const TUNABLES = [
  {
    name: "Research time per agent (2–30 min, default 5)",
    body: "Controls research depth: the agent paces itself to its budget, the turn limit scales at ~4 turns/min, the minimum search count at ~2 searches/min, and reasoning effort steps up from high to extra-high above 5 minutes. A hard timeout stops the agent at budget + 2 minutes grace.",
  },
  {
    name: "Report length (1–25 pages, default 5)",
    body: "Sets the synthesis target at ~500 words per page, scaling the total word cap, per-section budgets, and executive-summary bullet count — from a very concise one-pager to an exhaustive deep-dive.",
  },
  {
    name: "Models",
    body: "Research and synthesis models are chosen per run. The list comes from backend configuration, so newly released Claude models become selectable by adding their ID — no code change.",
  },
  {
    name: "Token estimation",
    body: "Before you start, the form estimates usage (~12k tokens per agent-minute × 6 agents + ~30k synthesis). After the run, the detail page shows actual usage as the API-rate dollar equivalent reported by the SDK — informational, since runs execute on the local Claude subscription.",
  },
];

const RESILIENCE = [
  "Each dimension is isolated: one agent failing or timing out never stops the others.",
  "If at least one brief succeeds, synthesis still runs and produces a partial report with gaps flagged.",
  "Failed or timed-out dimensions get a Retry button — retrying re-runs just that agent, then re-synthesizes.",
  "There are no automatic retries; failures wait for you, protecting your quota.",
  "If the intake step fails, research starts directly on your verbatim idea instead of blocking.",
  "Runs interrupted by a backend restart are marked failed rather than hanging forever.",
];

export default function HowItWorksPage() {
  return (
    <div className="w-full px-4 sm:px-6 lg:px-10 py-6 space-y-6">
      <Header
        title="How eurekai works"
        description="What happens between typing an idea and receiving a due-diligence report"
        toolstack={["Claude Agent SDK", "Haiku 4.5 intake", "Sonnet 5 research", "Opus 5 synthesis"]}
      >
        <Link href="/" className="text-blue-100 text-sm underline hover:text-white">
          ← Back to overview
        </Link>
      </Header>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">The pipeline</h3>
        <div className="space-y-3">
          {STEPS.map((s) => (
            <div key={s.title} className="border-l-4 border-blue-500 bg-blue-50/50 p-4 rounded-r-lg">
              <div className="text-sm font-medium text-slate-800 mb-1">{s.title}</div>
              <p className="text-sm text-slate-700">{s.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">What you can tune</h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {TUNABLES.map((t) => (
            <div key={t.name} className="border border-slate-200 rounded-lg p-4">
              <div className="text-sm font-medium text-slate-800 mb-1">{t.name}</div>
              <p className="text-sm text-slate-600">{t.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">
          Failure handling & quota protection
        </h3>
        <ul className="list-disc pl-5 space-y-1 text-sm text-slate-700">
          {RESILIENCE.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      </section>

      <section className="bg-white rounded-xl shadow-sm border border-slate-200 px-6 pb-6">
        <h3 className="text-lg font-semibold text-slate-800 pt-5 pb-3">Under the hood</h3>
        <p className="text-sm text-slate-700 mb-2">
          The backend (FastAPI + Postgres) orchestrates agents through the Claude Agent
          SDK, which drives the locally installed Claude Code CLI — runs execute on the
          local Claude subscription, with no API key. Research agents may only use web
          search and page fetching; the synthesis agent gets no tools at all. The frontend
          polls run status every 2.5 seconds, so progress survives page reloads.
        </p>
        <p className="text-xs text-slate-500">
          Demo data, when loaded, comes from committed fixtures of one real run — demos
          never trigger paid research.
        </p>
      </section>
    </div>
  );
}
