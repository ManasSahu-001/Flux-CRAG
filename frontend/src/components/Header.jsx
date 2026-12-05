import { Cpu, Database, Layers } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import CountUp from "@/components/CountUp";

function BrandMark() {
  return (
    <div className="grid size-8 place-items-center rounded-lg bg-indigo-600 text-white shadow-xs">
      <svg viewBox="0 0 24 24" className="size-4.5" aria-hidden="true">
        <path
          d="M4 16c3-7 6-7 8-3s5 4 8-5"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle cx="20" cy="8" r="2" fill="currentColor" />
      </svg>
    </div>
  );
}

export default function Header({ health }) {
  const online = health && health.status === "ok";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <BrandMark />
          <div className="flex items-baseline gap-2.5">
            <h1 className="text-base font-semibold tracking-tight text-slate-900">Flux-CRAG</h1>
            <span className="hidden text-xs text-slate-400 sm:inline">Corrective RAG Inspector</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={online ? "success" : health ? "warn" : "muted"}>
            <span className={`size-1.5 rounded-full bg-current ${online ? "animate-pulse" : ""}`} />
            {health ? health.status : "connecting"}
          </Badge>
          <span className="hidden items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 font-mono text-[11px] text-slate-600 sm:inline-flex">
            <Cpu className="size-3 text-slate-400" />
            {health?.llm_model ?? "llm"}
          </span>
          <span className="hidden items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 font-mono text-[11px] text-slate-600 md:inline-flex">
            <Layers className="size-3 text-slate-400" />
            {health?.embedding_model ?? "embeddings"}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 font-mono text-[11px] text-slate-600">
            <Database className="size-3 text-slate-400" />
            <CountUp value={health?.chunks_indexed ?? null} /> chunks
          </span>
        </div>
      </div>
    </header>
  );
}
