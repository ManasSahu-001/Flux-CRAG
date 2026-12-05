import { ArrowRight, Clock, Globe, Route } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import CountUp from "@/components/CountUp";

export default function RunSummary({ final, elapsed, labelOf }) {
  if (!final) return null;

  return (
    <Card className="px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <Route className="mr-1 size-4 text-indigo-600" />
          {final.path.map((id, index) => (
            <span key={`${id}-${index}`} className="flex items-center gap-1.5">
              {index > 0 && <ArrowRight className="size-3 text-slate-300" />}
              <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-medium text-slate-700">
                {labelOf(id)}
              </span>
            </span>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={final.relevance === "relevant" ? "success" : "warn"}>
            Local: {final.relevance ?? "n/a"}
          </Badge>
          <Badge variant={final.used_web_search ? "warn" : "muted"}>
            <Globe className="size-3" />
            {final.used_web_search ? "Web fallback" : "Local only"}
          </Badge>
          <Badge variant="muted" className="font-mono">
            <Clock className="size-3" />
            <CountUp value={elapsed} decimals={2} suffix="s" />
          </Badge>
        </div>
      </div>
    </Card>
  );
}
