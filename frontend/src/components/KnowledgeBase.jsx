import { ScrollArea } from "@/components/ui/scroll-area";
import EmptyState from "@/components/EmptyState";
import CountUp from "@/components/CountUp";

export default function KnowledgeBase({ data }) {
  if (!data) {
    return (
      <div className="p-4 sm:p-5">
        <EmptyState text="Loading indexed knowledge base..." />
      </div>
    );
  }

  const max = Math.max(...data.sources.map((s) => s.chunks), 1);

  return (
    <ScrollArea className="h-[580px]">
      <div className="space-y-5 p-4 sm:p-5">
        <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-4">
          <p className="text-xs font-medium text-slate-500">Local ChromaDB collection</p>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-3xl font-semibold tracking-tight text-slate-900">
              <CountUp value={data.total_chunks} />
            </span>
            <span className="text-xs text-slate-500">
              chunks across {data.sources.length} {data.sources.length === 1 ? "document" : "documents"}
            </span>
          </div>
        </div>

        <ul className="space-y-3">
          {data.sources.map((source) => (
            <li key={source.source}>
              <div className="flex items-center justify-between font-mono text-xs text-slate-700">
                <span className="truncate">{source.source}</span>
                <span className="tabular-nums text-slate-500">{source.chunks}</span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-200">
                <div className="bar-fill h-full rounded-full" style={{ width: `${(source.chunks / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </ScrollArea>
  );
}
