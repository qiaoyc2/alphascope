"use client";

import { useState } from "react";
import { Activity, BookOpen, Download, Lightbulb, PanelsTopLeft, TrendingUp } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { downloadReport, messageFor } from "@/lib/api/client";
import type { ActivityEvent, RunDetail } from "@/lib/api/types";
import type { ConnectionState } from "@/lib/api/activity";
import { count, isActive, label, signed } from "@/lib/formatting";
import { ActivityView } from "@/features/research/activity-view";
import { Evidence, EvidenceSection, FindingList, Gaps, Hypotheses } from "./evidence";
import { FinancialMetric } from "./financial";

export function Board({ detail, events, connection, reconnect, tab, changeTab, showCitation }: {
  detail?: RunDetail;
  events: ActivityEvent[];
  connection: ConnectionState;
  reconnect: () => void;
  tab: string;
  changeTab: (tab: string) => void;
  showCitation: (number: number) => void;
}) {
  const [download, setDownload] = useState<"md" | "json" | null>(null);
  const [error, setError] = useState("");
  const report = detail?.result;
  const markets = report?.metrics.filter((metric) => metric.kind === "market_return") ?? [];
  const calculations = report?.metrics.filter((metric) => metric.kind === "calculation") ?? [];
  const active = isActive(detail?.status);

  async function exportReport(format: "md" | "json") {
    if (!detail?.report_available || download) return;
    setError("");
    setDownload(format);
    try {
      await downloadReport(detail.id, format);
    } catch (failure) {
      setError(messageFor(failure));
    } finally {
      setDownload(null);
    }
  }

  return <div className="min-w-0">
    <div className="border-b border-border px-4 py-4 sm:px-5">
      <div className="flex items-center gap-2">
        <PanelsTopLeft className="size-4 text-accent-text" aria-hidden="true" />
        <h2 className="text-sm font-semibold tracking-tight">Research board</h2>
        {detail?.scope?.ticker && <span className="ml-auto rounded border border-border bg-surface px-1.5 py-0.5 font-mono text-[10px] text-accent-text">{detail.scope.ticker}</span>}
      </div>
      {detail?.report_available && <div className="mt-3 flex flex-wrap gap-2" aria-label="Report exports">
        <Button variant="outline" size="sm" type="button" disabled={Boolean(download)} onClick={() => void exportReport("md")}><Download />{download === "md" ? "Downloading…" : "Markdown"}</Button>
        <Button variant="outline" size="sm" type="button" disabled={Boolean(download)} onClick={() => void exportReport("json")}><Download />{download === "json" ? "Downloading…" : "JSON"}</Button>
      </div>}
      {error && <p className="mt-2 text-xs text-danger" role="alert">{error}</p>}
    </div>
    {!detail ? <p className="px-5 py-4 text-sm text-muted-foreground">Select a research run to see its results.</p> :
      <Tabs value={tab} onValueChange={changeTab} className="px-4 sm:px-5">
        <TabsList aria-label="Research board sections" className="flex-wrap gap-y-0">
          <TabsTrigger value="overview"><TrendingUp className="size-3" />Overview</TabsTrigger>
          <TabsTrigger value="evidence"><BookOpen className="size-3" />Evidence</TabsTrigger>
          <TabsTrigger value="hypotheses"><Lightbulb className="size-3" />Hypotheses</TabsTrigger>
          <TabsTrigger value="activity"><Activity className="size-3" />Activity</TabsTrigger>
        </TabsList>
        <TabsContent value="overview" className="space-y-4 py-4">
          {markets.length === 0 && report && <EvidenceSection title="Research summary">
            <p className="wrap-anywhere text-xs leading-relaxed text-muted-foreground">{report.executive_summary}</p>
          </EvidenceSection>}
          {markets.map((metric) => <FinancialMetric key={metric.finding_id + metric.result_id} metric={metric}
            series={detail.price_series?.find((series) => series.result_id === metric.result_id)} />)}
          {markets.length > 0 && !!report?.methodology?.length && <EvidenceSection title="Methodology">
            <Gaps items={report.methodology} />
          </EvidenceSection>}
          {calculations.length > 0 && <EvidenceSection title="Validated calculations">
            <ul className="space-y-2">{calculations.map((metric) => <li key={metric.result_id} className="rounded-lg border border-border bg-surface p-3 text-xs">
              <p className="font-semibold">{label(metric.operation)} · {metric.value == null ? "Unavailable" :
                metric.unit === "percentage_points" ? signed(metric.value, " pp") :
                  metric.unit.includes("percent") ? signed(metric.value, "%") : String(metric.value)}</p>
              <p className="mt-1 wrap-anywhere text-muted-foreground">{metric.formula}</p>
            </li>)}</ul>
          </EvidenceSection>}
          {markets.length === 0 && !!report?.supported_findings.length && <EvidenceSection title="Supported findings">
            <FindingList items={report.supported_findings} showCitations={showCitation} />
          </EvidenceSection>}
          {!report && <p className="text-xs leading-relaxed text-muted-foreground">{active ?
            "Findings and reports will appear as the run finishes. Follow observed activity in the Activity tab." :
            "A report is unavailable for this run."}</p>}
        </TabsContent>
        <TabsContent value="evidence" className="py-4"><Evidence detail={detail} /></TabsContent>
        <TabsContent value="hypotheses" className="py-4"><Hypotheses detail={detail} /></TabsContent>
        <TabsContent value="activity" className="space-y-4 py-4">
          <ActivityView events={events} connection={connection} reconnect={reconnect} />
          {detail.usage && <EvidenceSection title="Run usage"><dl className="grid grid-cols-[1fr_auto] gap-y-1.5 text-xs">
            <dt className="text-muted-foreground">Elapsed research</dt><dd>{detail.usage.elapsed_seconds.toFixed(2)} s</dd>
            <dt className="text-muted-foreground">Tool calls</dt><dd>{count(detail.usage.tool_calls)}</dd>
            <dt className="text-muted-foreground">Model requests</dt><dd>{count(detail.usage.llm_requests)}</dd>
            <dt className="text-muted-foreground">Reported input / output tokens</dt><dd>{count(detail.usage.input_tokens_reported)} / {count(detail.usage.output_tokens_reported)}</dd>
            <dt className="text-muted-foreground">Provider calls reported</dt><dd>{count(detail.usage.provider_calls_reported)}</dd>
            <dt className="text-muted-foreground">Search credits reserved</dt><dd>{count(detail.usage.search_credits_reserved)}</dd>
            <dt className="text-muted-foreground">Search credits reported</dt><dd>{detail.usage.search_credits_reported ?? "Unavailable"}</dd>
          </dl></EvidenceSection>}
        </TabsContent>
      </Tabs>}
  </div>;
}
