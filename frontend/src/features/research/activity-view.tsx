import { Activity, CircleAlert, Radio } from "lucide-react";
import type { ActivityEvent } from "@/lib/api/types";
import type { ConnectionState } from "@/lib/api/activity";
import { label, timeLabel } from "@/lib/formatting";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const connectionLabels: Record<ConnectionState, string> = {
  connecting: "Connecting to activity", live: "Receiving activity", reconnecting: "Reconnecting",
  complete: "Activity stream closed", unavailable: "Activity connection interrupted",
};

export function ActivityView({ events, connection, reconnect, compact = false }: {
  events: ActivityEvent[]; connection: ConnectionState; reconnect: () => void; compact?: boolean;
}) {
  const displayed = compact ? events.slice(-4) : events;
  return <div className="space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p role="status" className={cn("flex items-center gap-1.5 text-xs text-muted-foreground",
        connection === "unavailable" && "text-warning")}>
        {connection === "unavailable" ? <CircleAlert className="size-3.5" /> :
          connection === "live" ? <Radio className="size-3.5 text-success" /> : <Activity className="size-3.5" />}
        {connectionLabels[connection]}
      </p>
      {connection === "unavailable" && <Button type="button" variant="outline" size="sm" onClick={reconnect}>Reconnect activity</Button>}
    </div>
    {!displayed.length && connection === "complete" && <p className="text-sm text-muted-foreground">No retained activity for this run.</p>}
    <ol aria-label={compact ? "Recent research activity" : "Research activity"} className="space-y-1">
      {displayed.map((item) => <li key={item.id}
        className="grid grid-cols-[auto_1fr] items-baseline gap-x-2.5 rounded-md px-2 py-1.5 text-xs odd:bg-surface">
        <time dateTime={item.timestamp} className="text-[10px] tabular-nums text-muted-foreground">{timeLabel(item.timestamp)}</time>
        <div className="min-w-0">
          <span className="break-words leading-relaxed">{item.description}</span>
          {item.metadata?.tool && <span className="ml-1 text-muted-foreground">· {label(item.metadata.tool)}</span>}
          {item.metadata?.hypothesis_count && <span className="ml-1 text-muted-foreground">· {item.metadata.hypothesis_count} updated</span>}
        </div>
      </li>)}
    </ol>
  </div>;
}
