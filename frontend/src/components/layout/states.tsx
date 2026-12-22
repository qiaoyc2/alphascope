import { CircleAlert, LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { messageFor } from "@/lib/api/client";

export function Loading({ children = "Loading…" }: { children?: string }) {
  return <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
    <LoaderCircle className="size-4 motion-safe:animate-spin" aria-hidden="true" />{children}
  </p>;
}

export function ApiFailure({ error, retry }: { error: unknown; retry: () => unknown }) {
  return <div className="rounded-lg border border-danger/25 bg-danger/5 p-4">
    <p role="alert" className="flex items-start gap-2 text-sm text-danger"><CircleAlert className="mt-0.5 size-4 shrink-0" />{messageFor(error)}</p>
    <Button type="button" variant="outline" size="sm" className="mt-3" onClick={() => retry()}>Refresh information</Button>
  </div>;
}
