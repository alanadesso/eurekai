"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export function ReportView({ markdown }: { markdown: string }) {
  return (
    <div className="border border-slate-200 rounded-lg p-6 bg-slate-50 overflow-x-auto">
      <div className="report-markdown text-sm text-slate-700">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{markdown}</ReactMarkdown>
      </div>
    </div>
  );
}
