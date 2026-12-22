"use client";

import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { MarketMetric, PriceSeries } from "@/lib/api/types";
import { count, dateLabel, label, price, signed } from "@/lib/formatting";
import { cn } from "@/lib/utils";

const chartColors = {
  axis: "#a5a8b7", grid: "#2c2e39", positive: "#75d8ae", negative: "#ff999f", primary: "#a69afa", benchmark: "#9fa4bc",
};

export function FinancialMetric({ metric, series }: { metric: MarketMetric; series?: PriceSeries }) {
  const values = [
    { name: metric.stock.ticker, value: metric.stock.return_pct, benchmark: false },
    ...(metric.benchmark ? [{ name: metric.benchmark.ticker, value: metric.benchmark.return_pct, benchmark: true }] : []),
  ];
  const relative = metric.relative_performance_percentage_points;
  const saved = series?.points ?? [];
  const timeline = saved.map((p) => ({ ...p, time: Date.parse(p.date) }));
  const extent = Math.max(1, ...values.map((v) => Math.abs(v.value)));
  const increment = 10 ** Math.floor(Math.log10(extent));
  const bound = Math.ceil(1.1 * extent / increment) * increment;
  const returnTicks = [-bound, -bound / 2, 0, bound / 2, bound];
  return <section aria-label={metric.stock.ticker + " market metrics"} className="space-y-3">
    <div className="grid grid-cols-2 gap-2.5">
      <MetricTile label={metric.stock.ticker + " return"} value={metric.stock.return_pct} unit="%" />
      {metric.benchmark
        ? <MetricTile label={metric.benchmark.ticker + " return"} value={metric.benchmark.return_pct} unit="%" />
        : <div className="rounded-lg border border-border bg-surface p-3">
          <p className="text-[10px] font-medium text-muted-foreground">Observed sessions</p>
          <p className="mt-1 text-[22px] font-semibold tracking-tight tabular-nums">{count(metric.session_count)}</p>
        </div>}
    </div>
    {relative != null && <MetricTile label="Relative performance" value={relative} unit=" pp" />}
    <figure aria-label="Endpoint return comparison" className="rounded-lg border border-border bg-surface p-3">
      <figcaption className="mb-2 text-xs font-semibold">{metric.benchmark ? "Benchmark return comparison" : "Endpoint return"}</figcaption>
      <div className="h-[105px] w-full">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
          <BarChart accessibilityLayer data={values} layout="vertical" margin={{ left: 0, right: 12, top: 2, bottom: 0 }}>
            <CartesianGrid stroke={chartColors.grid} horizontal={false} strokeDasharray="3 4" />
            <XAxis type="number" domain={[-bound, bound]} ticks={returnTicks} axisLine={false} tickLine={false}
              tick={{ fill: chartColors.axis, fontSize: 10 }} tickFormatter={(n: number) => n + "%"} />
            <YAxis type="category" dataKey="name" width={47} axisLine={false} tickLine={false} tick={{ fill: chartColors.axis, fontSize: 10 }} />
            <ReferenceLine x={0} stroke={chartColors.axis} />
            <Tooltip cursor={{ fill: "#2c2e3950" }} formatter={(v) => typeof v === "number" ? signed(v, "%") : v}
              contentStyle={{ background: "#18191f", border: "1px solid #2c2e39", borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="value" name="Return" maxBarSize={18} radius={3} isAnimationActive={false}>
              {values.map((v) => <Cell key={v.name} fill={v.benchmark ? chartColors.benchmark : v.value < 0 ? chartColors.negative : chartColors.positive} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
    {timeline.length > 2 && <figure aria-label="Historical closing prices" className="rounded-lg border border-border bg-surface p-3">
      <figcaption className="mb-2 text-xs font-semibold">{metric.stock.ticker} closing prices</figcaption>
      <div className="h-[170px]">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
          <LineChart accessibilityLayer data={timeline} margin={{ top: 7, right: 10, bottom: 3, left: 0 }}>
            <CartesianGrid stroke={chartColors.grid} vertical={false} strokeDasharray="3 4" />
            <XAxis type="number" scale="time" dataKey="time" domain={["dataMin", "dataMax"]} tickCount={4}
              tickFormatter={(time: number) => new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" }).format(time)}
              tick={{ fill: chartColors.axis, fontSize: 10 }} tickLine={false} axisLine={false} />
            <YAxis domain={["auto", "auto"]} width={53} tickCount={4} tick={{ fill: chartColors.axis, fontSize: 10 }}
              tickLine={false} axisLine={false} tickFormatter={(tick: number) => price(tick, metric.stock.currency)} />
            <Tooltip contentStyle={{ background: "#18191f", border: "1px solid #2c2e39", borderRadius: 8, fontSize: 12 }}
              labelFormatter={(time) => dateLabel(new Date(Number(time)).toISOString())}
              formatter={(value) => typeof value === "number" ? price(value, metric.stock.currency) : value} />
            <Line type="linear" dataKey="close" name="Observed close" strokeWidth={2} stroke={chartColors.primary}
              dot={{ r: 1.6, fill: chartColors.primary }} connectNulls={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="mt-1 text-[10px] text-muted-foreground">Saved {label(metric.price_basis).toLowerCase()} observations, {count(saved.length)} points.</p>
      <details className="mt-2">
        <summary className="cursor-pointer text-xs text-accent-text">View price observations</summary>
        <div className="mt-2 max-h-52 overflow-auto">
          <table className="w-full text-left text-xs"><thead><tr><th scope="col">Trading date</th><th scope="col">Close</th></tr></thead>
            <tbody>{saved.map((point) => <tr key={point.date} className="border-t border-border"><td className="py-1">{dateLabel(point.date)}</td><td className="py-1 tabular-nums">{price(point.close, metric.stock.currency)}</td></tr>)}</tbody>
          </table>
        </div>
      </details>
    </figure>}
    <dl aria-label="Market scope and methodology" className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.7fr)] gap-x-3 gap-y-2 rounded-lg border border-border bg-surface px-3 py-3 text-[11px] leading-relaxed">
      <dt className="text-muted-foreground">Requested</dt><dd>{dateLabel(metric.requested_start_date)} – {dateLabel(metric.requested_end_date)}</dd>
      <dt className="text-muted-foreground">Effective</dt><dd>{dateLabel(metric.effective_start_date)} – {dateLabel(metric.effective_end_date)}</dd>
      <dt className="text-muted-foreground">Aligned sessions</dt><dd>{count(metric.session_count)}</dd>
      <dt className="text-muted-foreground">Stock endpoints</dt><dd>{price(metric.stock.start_price, metric.stock.currency)} → {price(metric.stock.end_price, metric.stock.currency)}</dd>
      {metric.benchmark && <><dt className="text-muted-foreground">Benchmark endpoints</dt><dd>{price(metric.benchmark.start_price, metric.benchmark.currency)} → {price(metric.benchmark.end_price, metric.benchmark.currency)}</dd></>}
      <dt className="text-muted-foreground">Price basis</dt><dd>{label(metric.price_basis)}</dd>
      <dt className="text-muted-foreground">Provider / feed</dt><dd className="break-words">{label(metric.provider)}{metric.feed ? " · " + metric.feed.toUpperCase() : ""}</dd>
      {(metric.benchmark_provider || metric.benchmark_feed) && <><dt className="text-muted-foreground">Benchmark source</dt><dd>{label(metric.benchmark_provider)}{metric.benchmark_feed && " · " + metric.benchmark_feed.toUpperCase()}</dd></>}
      <dt className="text-muted-foreground">Adjustment</dt><dd className="break-words">{label(metric.adjustment)}</dd>
      {metric.retrieved_at && <><dt className="text-muted-foreground">Retrieved (UTC)</dt><dd>{dateLabel(metric.retrieved_at)}</dd></>}
    </dl>
    {timeline.length <= 2 && <p className="text-[11px] leading-relaxed text-muted-foreground">The result includes endpoint metrics. A historical trend requires more saved observations.</p>}
    {!!metric.coverage_warnings?.length && <ul className="space-y-1 rounded-lg border border-warning/25 bg-warning/5 px-3 py-2 text-xs leading-relaxed text-warning">
      {metric.coverage_warnings.map((warning) => <li key={warning}>{warning}</li>)}
    </ul>}
  </section>;
}

function MetricTile({ label, value, unit }: { label: string; value: number; unit: "%" | " pp" }) {
  return <div className="min-w-0 rounded-lg border border-border bg-surface p-3">
    <p className="text-[10px] font-medium text-muted-foreground">{label}</p>
    <p className={cn("mt-1 text-[22px] font-semibold tracking-tight tabular-nums", value < 0 ? "text-danger" : value > 0 ? "text-success" : "")}>{signed(value, unit)}</p>
  </div>;
}
