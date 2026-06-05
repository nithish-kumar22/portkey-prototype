import { useState } from "react";

function renderInline(text: string) {
  // Bold **x** and inline `code`.
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((p, i) => {
    if (p.startsWith("**") && p.endsWith("**"))
      return (
        <strong key={i} className="font-semibold text-slate-100">
          {p.slice(2, -2)}
        </strong>
      );
    if (p.startsWith("`") && p.endsWith("`"))
      return (
        <code key={i} className="rounded bg-slate-800 px-1 py-0.5 font-mono text-[11px] text-emerald-300">
          {p.slice(1, -1)}
        </code>
      );
    return <span key={i}>{p}</span>;
  });
}

function Markdown({ md }: { md: string }) {
  const lines = md.split("\n");
  return (
    <div className="space-y-1.5">
      {lines.map((line, i) => {
        if (line.startsWith("### "))
          return (
            <h3 key={i} className="mt-3 text-[12px] font-bold uppercase tracking-wide text-slate-400">
              {line.slice(4)}
            </h3>
          );
        if (line.startsWith("## "))
          return (
            <h2 key={i} className="mt-4 text-sm font-bold text-slate-100">
              {line.slice(3)}
            </h2>
          );
        if (line.startsWith("# "))
          return (
            <h1 key={i} className="text-base font-bold text-slate-50">
              {line.slice(2)}
            </h1>
          );
        if (line.startsWith("- "))
          return (
            <div key={i} className="flex gap-2 pl-1 text-[12px] text-slate-300">
              <span className="text-slate-600">·</span>
              <span>{renderInline(line.slice(2))}</span>
            </div>
          );
        if (line.trim() === "") return <div key={i} className="h-1" />;
        return (
          <p key={i} className="text-[12px] leading-relaxed text-slate-300">
            {renderInline(line)}
          </p>
        );
      })}
    </div>
  );
}

export default function ReportButton({ markdown }: { markdown: string }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-[12px] font-semibold text-slate-200 hover:bg-slate-700"
      >
        Incident Report
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/50" onClick={() => setOpen(false)}>
          <div
            className="h-full w-full max-w-xl overflow-y-auto border-l border-slate-800 bg-[#0c0f17] p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-4 flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-widest text-slate-500">
                Generated Incident Report
              </span>
              <div className="flex gap-2">
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(markdown);
                    setCopied(true);
                    setTimeout(() => setCopied(false), 1500);
                  }}
                  className="rounded border border-slate-700 px-2 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
                >
                  {copied ? "Copied!" : "Copy MD"}
                </button>
                <button
                  onClick={() => setOpen(false)}
                  className="rounded border border-slate-700 px-2 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
                >
                  Close
                </button>
              </div>
            </div>
            <Markdown md={markdown} />
          </div>
        </div>
      )}
    </>
  );
}
