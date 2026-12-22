import { ExternalLink } from "lucide-react";
import type { ReactNode } from "react";
import type { ReportFinding, RunDetail } from "@/lib/api/types";
import { dateLabel, label, safeCitation } from "@/lib/formatting";

export function SourceLink({ url, children }: { url?: string | null; children: ReactNode }) {
  const safe = safeCitation(url);
  return safe ? <a className="inline-flex max-w-full items-baseline gap-1 text-accent-text underline-offset-3 hover:underline"
    href={safe} target="_blank" rel="noopener noreferrer"><span className="min-w-0 wrap-anywhere">{children}</span><ExternalLink className="size-3 shrink-0" aria-hidden="true" /></a>
    : <span className="wrap-anywhere">{children}</span>;
}

export function FindingList({ items, showCitations }: { items: ReportFinding[]; showCitations?: (index: number) => void }) {
  return <ul className="space-y-2">
    {items.map((finding) => <li key={finding.finding_id} className="rounded-lg border border-border bg-surface p-3 text-xs leading-relaxed">
      <p className="wrap-anywhere">{finding.statement}</p>
      <p className="mt-1.5 text-[10px] text-muted-foreground">
        {finding.provenance.map(label).join(" · ")}{finding.independently_verified ? " · Independently verified" : ""}
      </p>
      <Gaps items={finding.limitations} />
      {showCitations && <div className="mt-1.5 flex flex-wrap gap-1">{finding.citation_numbers.map((index) =>
        <button type="button" key={index} className="cursor-pointer rounded-sm bg-primary/10 px-1 text-[10px] text-accent-text"
          onClick={() => showCitations(index)} aria-label={"View citation " + index}>[{index}]</button>)}</div>}
    </li>)}
  </ul>;
}

export function Gaps({ items = [] }: { items?: string[] }) {
  return items.length > 0 && <ul className="mt-1 space-y-1 pl-3 text-[11px] leading-relaxed text-muted-foreground">
    {items.map((item, index) => <li className="list-disc wrap-anywhere" key={index}>{item}</li>)}
  </ul>;
}

export function Evidence({ detail }: { detail: RunDetail }) {
  const report = detail.result;
  if (!report) return <p className="text-sm text-muted-foreground">Evidence will appear when a result is available.</p>;
  return <div className="space-y-5">
    {report.supported_findings.length > 0 && <EvidenceSection title="Supported findings"><FindingList items={report.supported_findings} /></EvidenceSection>}
    {report.disputed_findings.length > 0 && <EvidenceSection title="Disputed findings"><FindingList items={report.disputed_findings} /></EvidenceSection>}
    {!!report.research_leads?.length && <EvidenceSection title="Research leads">
      <p className="mb-2 text-[11px] text-muted-foreground">Discoveries for further investigation.</p>
      <FindingList items={report.research_leads} />
    </EvidenceSection>}
    {report.open_questions.length > 0 && <EvidenceSection title="Unresolved information"><Gaps items={report.open_questions} /></EvidenceSection>}
    <EvidenceSection title="Source citations">
      {!report.citations.length && <p className="text-xs text-muted-foreground">No cited sources available.</p>}
      <ul className="space-y-2">
        {report.citations.map((citation) => <li key={citation.number} id={"citation-" + citation.number} tabIndex={-1}
          className="scroll-m-3 rounded-lg border border-border bg-surface p-3 text-xs">
          <div className="wrap-anywhere font-medium leading-relaxed"><span className="mr-1.5 text-muted-foreground">[{citation.number}]</span>
            <SourceLink url={citation.url}>{citation.title || (safeCitation(citation.url) ? new URL(citation.url!).hostname : "Research citation")}</SourceLink>
          </div>
          <div className="mt-2 space-y-0.5 text-[11px] text-muted-foreground">
            <p>{label(citation.provenance)}</p>
            {citation.published_at && <p>Published {dateLabel(citation.published_at)}</p>}
            {citation.retrieved_at && <p>Retrieved {dateLabel(citation.retrieved_at)}</p>}
            {citation.records.some((record) => record.evidence_ids.length > 0) &&
              <p className="wrap-anywhere">Evidence {Array.from(new Set(citation.records.flatMap((record) => record.evidence_ids))).join(", ")}</p>}
          </div>
        </li>)}
      </ul>
    </EvidenceSection>
    {!!detail.evidence?.length && <EvidenceSection title="Evidence records">
      <ul className="space-y-2">{detail.evidence.map((entry) => <li key={entry.evidence_id}
        className="wrap-anywhere rounded-lg border border-border bg-surface p-2.5 text-xs leading-relaxed">
        <code className="text-[10px] text-accent-text">{entry.evidence_id}</code>
        <p className="mt-1">{entry.claim}</p>
        <p className="mt-1 text-[10px] text-muted-foreground">{label(entry.evidence_type)}
          {entry.event_at && " · Event " + dateLabel(entry.event_at)}
          {entry.retrieved_at && " · Retrieved " + dateLabel(entry.retrieved_at)}</p>
      </li>)}</ul>
    </EvidenceSection>}
    {report.coverage.length > 0 && <EvidenceSection title="Source coverage and limitations">
      <ul className="space-y-2">{report.coverage.map((entry) => <li key={entry.observation_id} className="rounded-lg border border-border bg-surface p-2.5 text-xs leading-relaxed">
        <p className="font-medium">{label(entry.tool)} · {label(entry.completeness)}</p>
        <p className="mt-1 text-muted-foreground">{label(entry.provenance)}{entry.truncated && " · Truncated"}</p>
        {entry.research_summary && <p className="mt-1 wrap-anywhere">{entry.research_summary}</p>}
        <Gaps items={entry.limitations} />
        {entry.web_sources?.map((source) => <div key={source.source_id + source.stage} className="mt-2 space-y-0.5 border-t border-border pt-2">
          <SourceLink url={source.url}>{source.title || source.domain || "Web source"}</SourceLink>
          <p className="text-[11px] text-muted-foreground">{[source.publisher, source.provider, label(source.stage), label(source.content_status)].filter(Boolean).join(" · ")}</p>
          {source.publication && <p className="text-[11px] text-muted-foreground">Published {dateLabel(source.publication.day)}</p>}
          {source.retrieved_at && <p className="text-[11px] text-muted-foreground">Retrieved {dateLabel(source.retrieved_at)}</p>}
        </div>)}
      </li>)}</ul>
    </EvidenceSection>}
  </div>;
}

export function EvidenceSection({ title, children }: { title: string; children: ReactNode }) {
  return <section>
    <h3 className="mb-2 text-xs font-semibold tracking-tight">{title}</h3>
    {children}
  </section>;
}

export function Hypotheses({ detail }: { detail: RunDetail }) {
  if (!detail.result?.hypotheses.length) return <p className="text-sm text-muted-foreground">No hypotheses were recorded for this run.</p>;
  return <div className="space-y-3">
    <p className="text-xs leading-relaxed text-muted-foreground">Hypotheses are proposed explanations. Evidence associations show what the research considered.</p>
    {detail.result.hypotheses.map((item) => {
      const links = detail.hypothesis_evidence?.find((link) => link.hypothesis_id === item.hypothesis_id);
      return <article key={item.hypothesis_id} className="space-y-2 rounded-lg border border-border bg-surface p-3 text-xs leading-relaxed">
        <p className="font-medium wrap-anywhere">{item.statement}</p>
        <p className="text-[11px] text-warning">Unverified · {label(item.planner_status)}</p>
        {item.depends_on_contradicted_premise && <p className="text-warning">Depends on a contradicted premise.</p>}
        {item.support_to_seek && <p className="wrap-anywhere"><span className="font-semibold">Evidence to seek</span> {item.support_to_seek}</p>}
        {item.counterevidence_to_seek && <p className="wrap-anywhere"><span className="font-semibold">Counterevidence to seek</span> {item.counterevidence_to_seek}</p>}
        {!!links?.supporting_evidence_ids.length && <p className="wrap-anywhere"><span className="font-semibold">Supporting references</span> {links.supporting_evidence_ids.join(", ")}</p>}
        {!!links?.countervailing_evidence_ids.length && <p className="wrap-anywhere"><span className="font-semibold">Countervailing references</span> {links.countervailing_evidence_ids.join(", ")}</p>}
        {item.evidence_needed.length > 0 && <div><p className="font-semibold">Remaining gaps</p><Gaps items={item.evidence_needed} /></div>}
      </article>;
    })}
  </div>;
}
