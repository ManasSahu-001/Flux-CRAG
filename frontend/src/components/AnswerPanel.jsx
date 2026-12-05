import { useState } from "react";
import { ExternalLink, FileText, Globe } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const STATUS_VARIANT = { idle: "muted", running: "default", done: "success", error: "danger" };

function renderWithCitations(text, setActive) {
  return text.split(/(\[\d+\]|【\d+】)/g).map((part, index) => {
    const match = part.match(/^(?:\[(\d+)\]|【(\d+)】)$/);
    if (!match) return <span key={index}>{part}</span>;
    const id = Number(match[1] ?? match[2]);
    return (
      <button
        key={index}
        type="button"
        onMouseEnter={() => setActive(id)}
        onMouseLeave={() => setActive(null)}
        onFocus={() => setActive(id)}
        onBlur={() => setActive(null)}
        className="mx-0.5 inline-flex h-[1.3em] min-w-[1.5em] -translate-y-[0.1em] items-center justify-center rounded border border-indigo-200 bg-indigo-50 px-1 font-mono text-[0.72em] font-medium text-indigo-700 transition-colors hover:bg-indigo-600 hover:text-white"
      >
        {id}
      </button>
    );
  });
}

export default function AnswerPanel({ question, answer, status, sources, error }) {
  const [active, setActive] = useState(null);
  const running = status === "running";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2.5">
          <CardTitle>Answer</CardTitle>
          {sources.length > 0 && (
            <span className="text-xs text-slate-400">
              {sources.length} {sources.length === 1 ? "source" : "sources"} cited
            </span>
          )}
        </div>
        <Badge variant={STATUS_VARIANT[status] ?? "muted"}>{status}</Badge>
      </CardHeader>

      <CardContent className="space-y-4">
        {question && (
          <p className="rounded-lg border border-slate-100 bg-slate-50 px-3.5 py-2 text-xs font-medium text-slate-600">
            {question}
          </p>
        )}

        {status === "idle" && (
          <p className="text-sm leading-relaxed text-slate-500">
            Ask a question above to run the Corrective RAG pipeline. Retrieved chunks are graded locally before
            generating a grounded answer, falling back to web search only when local context is insufficient.
          </p>
        )}

        {running && !answer && (
          <div className="space-y-2.5 py-1">
            <div className="shimmer h-3.5 w-11/12 rounded" />
            <div className="shimmer h-3.5 w-9/12 rounded" />
            <div className="shimmer h-3.5 w-7/12 rounded" />
          </div>
        )}

        {answer && (
          <div
            className={cn(
              "whitespace-pre-wrap text-[15px] leading-7 text-slate-800",
              running && "caret"
            )}
          >
            {renderWithCitations(answer, setActive)}
          </div>
        )}

        {error && (
          <p className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 font-mono text-xs leading-relaxed text-rose-700">
            {error}
          </p>
        )}

        {sources.length > 0 && (
          <div className="border-t border-slate-100 pt-4">
            <p className="mb-2.5 text-xs font-semibold text-slate-700">Verified sources</p>
            <ul className="grid gap-2.5 sm:grid-cols-2">
              {sources.map((source) => (
                <li
                  key={source.id}
                  className={cn(
                    "rounded-lg border p-3 transition-colors duration-150",
                    active === source.id
                      ? "border-indigo-400 bg-indigo-50/50"
                      : "border-slate-200 bg-slate-50/50"
                  )}
                >
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-indigo-600">[{source.id}]</span>
                    <Badge variant={source.origin === "web" ? "warn" : "success"}>
                      {source.origin === "web" ? <Globe className="size-3" /> : <FileText className="size-3" />}
                      {source.origin}
                    </Badge>
                  </div>
                  <p className="mt-2 truncate text-sm font-medium text-slate-900" title={source.title}>
                    {source.title}
                  </p>
                  {source.origin === "web" ? (
                    <a
                      href={source.location}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 flex items-center gap-1 font-mono text-[11px] text-slate-500 transition-colors hover:text-indigo-600"
                    >
                      <ExternalLink className="size-3 shrink-0" />
                      <span className="truncate">{source.location}</span>
                    </a>
                  ) : (
                    <p className="mt-1 truncate font-mono text-[11px] text-slate-500">{source.location}</p>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
