import { ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import EmptyState from "@/components/EmptyState";

// Squared-L2 distance: smaller means closer. Map to a 0..1 bar for display.
const proximity = (distance) => Math.max(0.04, Math.min(1, 1 - distance / 1.5));

function Verdict({ grade }) {
  if (!grade) {
    return (
      <Badge variant="muted">
        <span className="size-1.5 animate-pulse rounded-full bg-current" />
        grading
      </Badge>
    );
  }
  return grade.relevant ? <Badge variant="success">relevant</Badge> : <Badge variant="danger">rejected</Badge>;
}

export default function ChunkLedger({ retrieved, grades, webResults }) {
  const verified = grades.filter((grade) => grade.relevant).length;

  return (
    <ScrollArea className="h-[580px]">
      <div className="space-y-5 p-4 sm:p-5">
        {retrieved.length === 0 ? (
          <EmptyState text="Retrieved local chunks, distance scores, and grader verdicts appear here." />
        ) : (
          <>
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700">Local retrieval</span>
              <span className="font-mono text-xs text-slate-500">
                {grades.length > 0 ? `${verified}/${retrieved.length} verified` : "grading..."}
              </span>
            </div>
            <ul className="space-y-2.5">
              {retrieved.map((chunk, index) => (
                <li
                  key={`${chunk.source}-${index}`}
                  className="rounded-lg border border-slate-200 bg-slate-50/50 p-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-mono text-xs font-medium text-slate-700">
                      <span className="mr-2 text-slate-400">{String(index + 1).padStart(2, "0")}</span>
                      {chunk.source}
                    </span>
                    <Verdict grade={grades[index]} />
                  </div>
                  <div className="mt-2.5 flex items-center gap-3">
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200">
                      <div className="bar-fill h-full rounded-full" style={{ width: `${proximity(chunk.distance) * 100}%` }} />
                    </div>
                    <span className="font-mono text-[11px] tabular-nums text-slate-500">d={chunk.distance.toFixed(3)}</span>
                  </div>
                  <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-600">{chunk.preview}</p>
                  {grades[index] && (
                    <p className="mt-1.5 border-t border-slate-200/70 pt-1.5 text-[11px] leading-relaxed text-slate-500">
                      {grades[index].reason}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}

        {webResults.length > 0 && (
          <div>
            <p className="mb-2.5 text-xs font-semibold text-amber-700">Web fallback results</p>
            <ul className="space-y-2">
              {webResults.map((result) => (
                <li key={result.url} className="rounded-lg border border-amber-200/80 bg-amber-50/40 p-3">
                  <a
                    href={result.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1.5 text-sm font-medium text-slate-900 transition-colors hover:text-indigo-600"
                  >
                    <ExternalLink className="size-3.5 shrink-0 text-slate-400" />
                    <span className="truncate">{result.title}</span>
                  </a>
                  <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-600">{result.snippet}</p>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </ScrollArea>
  );
}
