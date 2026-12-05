import { useEffect, useRef } from "react";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import EmptyState from "@/components/EmptyState";

const STATUS_VARIANT = { started: "muted", progress: "default", completed: "success", failed: "danger" };

const DOT = {
  muted: "border-slate-300 bg-slate-200",
  default: "border-indigo-500 bg-indigo-100",
  success: "border-emerald-500 bg-emerald-100",
  warn: "border-amber-500 bg-amber-100",
  danger: "border-rose-500 bg-rose-100",
};

function variantFor(event) {
  if (event.status === "decision") return event.data?.relevance === "relevant" ? "success" : "warn";
  return STATUS_VARIANT[event.status] ?? "muted";
}

function Quote({ label, text }) {
  return (
    <p className="mt-2 rounded-md border border-slate-200 border-l-2 border-l-indigo-500 bg-slate-50 px-3 py-1.5 font-mono text-[11px] leading-relaxed text-slate-700">
      <span className="mr-2 font-semibold uppercase text-slate-400">{label}</span>
      {text}
    </p>
  );
}

function Extras({ event }) {
  const data = event.data ?? {};
  if (event.status === "started" && data.query) return <Quote label="query" text={data.query} />;
  if (event.node === "rewrite_query" && event.status === "completed" && data.rewritten) {
    return <Quote label="rewritten" text={data.rewritten} />;
  }
  if (event.node === "web_search" && event.status === "completed" && data.results?.length) {
    return (
      <ul className="mt-2 space-y-1">
        {data.results.map((result) => (
          <li key={result.url} className="truncate font-mono text-[11px] text-slate-600">
            · {result.title}
          </li>
        ))}
      </ul>
    );
  }
  if (event.status === "progress" && data.reason) {
    return <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{data.reason}</p>;
  }
  if (event.status === "failed" && data.error) {
    return <p className="mt-1.5 font-mono text-[11px] leading-relaxed text-rose-600">{data.error}</p>;
  }
  return null;
}

function Entry({ event, label }) {
  const variant = variantFor(event);

  return (
    <div className="relative pl-5">
      <span className={`absolute -left-[5px] top-1.5 size-2.5 rounded-full border-2 ${DOT[variant]}`} />
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={variant}>{event.status}</Badge>
        <span className="text-xs font-semibold text-slate-700">{label}</span>
        <span className="ml-auto font-mono text-[11px] tabular-nums text-slate-400">+{event.t.toFixed(2)}s</span>
      </div>
      <p className="mt-1 text-sm leading-snug text-slate-800">{event.message}</p>
      <Extras event={event} />
    </div>
  );
}

export default function TelemetryTimeline({ timeline, labelOf }) {
  const endRef = useRef(null);

  useEffect(() => {
    const viewport = endRef.current?.closest("[data-radix-scroll-area-viewport]");
    if (viewport) viewport.scrollTo({ top: viewport.scrollHeight, behavior: "smooth" });
  }, [timeline.length]);

  return (
    <ScrollArea className="h-[580px]">
      <div className="p-4 sm:p-5">
        {timeline.length === 0 ? (
          <EmptyState text="Agent telemetry events stream here step by step during execution." />
        ) : (
          <ol className="relative ml-1.5 space-y-4 border-l border-slate-200">
            {timeline.map((event) => (
              <li key={event.id}>
                <Entry event={event} label={labelOf(event.node)} />
              </li>
            ))}
          </ol>
        )}
        <div ref={endRef} />
      </div>
    </ScrollArea>
  );
}
