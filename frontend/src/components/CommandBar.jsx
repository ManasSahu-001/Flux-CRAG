import { useRef, useState } from "react";
import { FileText, LoaderCircle, Play, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

const PRESETS = [
  { label: "LangGraph conditional edges", question: "How do conditional edges work in LangGraph?" },
  { label: "CRAG retrieval evaluator", question: "What does the retrieval evaluator do in CRAG?" },
  { label: "Web fallback: 2022 World Cup", question: "Who won the 2022 FIFA World Cup?" },
];

export default function CommandBar({ onRun, running, knowledge, onOpenKnowledge }) {
  const [value, setValue] = useState("");
  const inputRef = useRef(null);

  const submit = (event) => {
    event.preventDefault();
    const question = value.trim();
    if (!question || running) return;
    onRun(question);
  };

  const pick = (question) => {
    setValue(question);
    inputRef.current?.focus();
  };

  const sources = knowledge?.sources ?? [];
  const visibleSources = sources.slice(0, 3).map((s) => s.source);
  const extraCount = sources.length - visibleSources.length;

  return (
    <Card className="p-3.5 sm:p-4">
      <form onSubmit={submit} className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <div className="flex flex-1 items-center gap-2.5 rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 transition-colors focus-within:border-indigo-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-indigo-500/15">
          <Search className="size-4 shrink-0 text-slate-400" />
          <input
            ref={inputRef}
            value={value}
            onChange={(event) => setValue(event.target.value)}
            maxLength={500}
            placeholder="Ask a question across your local knowledge base or web..."
            aria-label="Question"
            className="h-10 w-full bg-transparent text-sm text-slate-900 outline-none placeholder:text-slate-400"
          />
        </div>
        <Button type="submit" disabled={running || !value.trim()} className="h-10 shrink-0 px-5">
          {running ? <LoaderCircle className="animate-spin" /> : <Play />}
          {running ? "Running..." : "Run agent"}
        </Button>
      </form>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs font-medium text-slate-400">Examples:</span>
          {PRESETS.map((preset) => (
            <button
              key={preset.label}
              type="button"
              onClick={() => pick(preset.question)}
              className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-600 transition-colors hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700"
            >
              {preset.label}
            </button>
          ))}
        </div>

        {sources.length > 0 && (
          <button
            type="button"
            onClick={onOpenKnowledge}
            title="Indexed local documents (click to inspect in Knowledge tab)"
            className="inline-flex max-w-full items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-500 transition-colors hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700"
          >
            <FileText className="size-3.5 shrink-0 text-slate-400" />
            <span className="shrink-0 font-medium text-slate-500">Docs:</span>
            <span className="truncate font-mono text-[11px] text-slate-700">
              {visibleSources.join(" · ")}
              {extraCount > 0 ? ` +${extraCount} more` : ""}
            </span>
          </button>
        )}
      </div>
    </Card>
  );
}
