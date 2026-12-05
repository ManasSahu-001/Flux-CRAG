import { useEffect, useMemo, useState } from "react";
import AgentGraph from "@/components/AgentGraph";
import AnswerPanel from "@/components/AnswerPanel";
import ChunkLedger from "@/components/ChunkLedger";
import CommandBar from "@/components/CommandBar";
import Header from "@/components/Header";
import KnowledgeBase from "@/components/KnowledgeBase";
import RunSummary from "@/components/RunSummary";
import TelemetryTimeline from "@/components/TelemetryTimeline";
import { Card } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAgentRun } from "@/hooks/useAgentRun";
import { fetchGraph, fetchHealth, fetchKnowledgeBase } from "@/lib/api";

export default function App() {
  const { state, run } = useAgentRun();
  const [health, setHealth] = useState(null);
  const [topology, setTopology] = useState(null);
  const [knowledge, setKnowledge] = useState(null);
  const [tab, setTab] = useState("telemetry");

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth({ status: "offline" }));
    fetchGraph().then(setTopology).catch(() => setTopology(null));
    fetchKnowledgeBase().then(setKnowledge).catch(() => setKnowledge(null));
  }, []);

  const labelOf = useMemo(() => {
    const labels = Object.fromEntries((topology?.nodes ?? []).map((node) => [node.id, node.label]));
    return (id) => labels[id] ?? id;
  }, [topology]);

  const handleRun = (question) => {
    setTab("telemetry");
    run(question);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header health={health} />

      <main className="mx-auto grid max-w-[1440px] gap-4 px-4 pb-12 pt-5 sm:px-6 lg:px-8">
        <CommandBar
          onRun={handleRun}
          running={state.status === "running"}
          knowledge={knowledge}
          onOpenKnowledge={() => setTab("knowledge")}
        />

        <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(380px,1fr)]">
          <div className="grid gap-4">
            <AgentGraph topology={topology} nodes={state.nodes} order={state.order} status={state.status} />
            <RunSummary final={state.final} elapsed={state.elapsed} labelOf={labelOf} />
            <AnswerPanel
              question={state.question}
              answer={state.answer}
              status={state.status}
              sources={state.sources}
              error={state.error}
            />
          </div>

          <Card className="xl:sticky xl:top-[72px]">
            <Tabs value={tab} onValueChange={setTab}>
              <TabsList>
                <TabsTrigger value="telemetry">
                  Telemetry
                  {state.timeline.length > 0 && (
                    <span className="rounded-full bg-slate-200/80 px-1.5 py-px font-mono text-[10px] text-slate-700">
                      {state.timeline.length}
                    </span>
                  )}
                </TabsTrigger>
                <TabsTrigger value="ledger">
                  Ledger
                  {state.retrieved.length > 0 && (
                    <span className="rounded-full bg-slate-200/80 px-1.5 py-px font-mono text-[10px] text-slate-700">
                      {state.retrieved.length}
                    </span>
                  )}
                </TabsTrigger>
                <TabsTrigger value="knowledge">
                  Knowledge
                  {knowledge?.sources?.length > 0 && (
                    <span className="rounded-full bg-slate-200/80 px-1.5 py-px font-mono text-[10px] text-slate-700">
                      {knowledge.sources.length}
                    </span>
                  )}
                </TabsTrigger>
              </TabsList>
              <TabsContent value="telemetry">
                <TelemetryTimeline timeline={state.timeline} labelOf={labelOf} />
              </TabsContent>
              <TabsContent value="ledger">
                <ChunkLedger retrieved={state.retrieved} grades={state.grades} webResults={state.webResults} />
              </TabsContent>
              <TabsContent value="knowledge">
                <KnowledgeBase data={knowledge} />
              </TabsContent>
            </Tabs>
          </Card>
        </div>
      </main>
    </div>
  );
}
