"use client";

import { useQuery } from "@tanstack/react-query";
import { Cpu, Database, Globe2, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ApiFailure, Loading } from "@/components/layout/states";
import { api } from "@/lib/api/client";
import type { ProviderStatus } from "@/lib/api/types";
import { count } from "@/lib/formatting";

const flag = (value?: boolean | null, yes = "Yes", no = "No") => value == null ? "Not checked" : value ? yes : no;

export function SettingsPage() {
  const status = useQuery({ queryKey: ["system"], queryFn: ({ signal }) => api.system(signal) });
  const info = status.data;
  return <section className="mx-auto w-full max-w-[900px] px-5 py-10 sm:px-9 sm:py-14">
    <div className="mb-7 flex flex-wrap items-start justify-between gap-3">
      <div><h1 className="text-[30px] font-semibold leading-tight tracking-[-0.055em]">Settings</h1>
        <p className="mt-2 text-sm text-muted-foreground">Local runtime, provider configuration, and search credit reservations.</p></div>
      <Button type="button" variant="outline" size="sm" disabled={status.isFetching} onClick={() => void status.refetch()}>Refresh status</Button>
    </div>
    {status.isPending && <Loading>Loading system status…</Loading>}
    {status.isError && <ApiFailure error={status.error} retry={status.refetch} />}
    {info && <div className="grid gap-3 sm:grid-cols-2">
      <Card title="Local runtime" Icon={Cpu}><Datum name="API" value={info.available ? "Available" : "Unavailable"} />
        <Datum name="Model" value={info.model ?? "Unavailable"} /><Provider provider={info.runtime} /></Card>
      <Card title="Market data" Icon={Database}><Provider provider={info.market_data} /></Card>
      <Card title="Web search" Icon={Globe2}><Provider provider={info.web_search} />
        <Datum name="Enabled" value={flag(info.web_search_enabled, "Enabled", "Disabled")} />
        <Datum name="Free-only eligibility" value={flag(info.web_search_free_only_verified, "Verified locally", "Unverified")} />
        <Datum name="Ready for research" value={flag(info.web_search_ready, "Eligible", "Unavailable")} /></Card>
      <Card title="Search credit reservations" Icon={ShieldCheck} note="These counts come from the local reservation ledger. Provider-wide usage is separate.">
        <Datum name="UTC month" value={info.credits.period_utc} />
        <Datum name="Locally reserved" value={info.credits.reserved == null ? "Unavailable" : count(info.credits.reserved)} />
        <Datum name="Monthly limit" value={count(info.credits.monthly_limit)} />
        <Datum name="Per-run limit" value={count(info.credits.per_run_limit)} />
      </Card>
      <Card title="SEC EDGAR" Icon={Database}><Provider provider={info.sec_edgar} /></Card>
    </div>}
  </section>;
}

function Provider({ provider }: { provider: ProviderStatus }) {
  return <>
    <Datum name="Provider" value={provider.name} />
    <Datum name="Configuration" value={flag(provider.configured, "Configured", "Unavailable")} />
    {provider.credentials_present != null && <Datum name="Credentials" value={flag(provider.credentials_present, "Present", "Missing")} />}
    <Datum name="Reachability" value={flag(provider.reachable, "Reachable", "Unreachable")} />
    <Datum name="Verification" value={flag(provider.verified, "Verified", "Unverified")} />
  </>;
}

function Card({ title, Icon, children, note }: { title: string; Icon: typeof Cpu; children: React.ReactNode; note?: string }) {
  return <section className="rounded-xl border border-border bg-surface p-4 sm:p-5">
    <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold"><Icon className="size-4 text-accent-text" aria-hidden="true" />{title}</h2>
    <dl>{children}</dl>
    {note && <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{note}</p>}
  </section>;
}

function Datum({ name, value }: { name: string; value: string }) {
  return <div className="flex items-baseline justify-between gap-3 border-t border-border py-2 text-xs">
    <dt className="text-muted-foreground">{name}</dt><dd className="text-right wrap-anywhere">{value}</dd>
  </div>;
}
