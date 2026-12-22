import type { EvidenceQuality, ExecutionStatus } from "@/lib/api/types";

const execution: Record<ExecutionStatus, string> = {
  queued: "Queued", running: "Researching", completed: "Completed",
  awaiting_input: "Awaiting clarification", failed: "Failed", cancellation_requested: "Cancellation requested",
  cancelled: "Cancelled", interrupted: "Interrupted",
};
const quality: Record<EvidenceQuality, string> = {
  sufficient: "Sufficient evidence", partial: "Partial evidence", insufficient: "Insufficient evidence",
  conflicted: "Conflicting evidence", unsupported: "Unsupported question",
};

export const isActive = (status?: string | null) =>
  status === "queued" || status === "running" || status === "cancellation_requested";
export const executionLabel = (status?: ExecutionStatus | null) =>
  status ? (Object.hasOwn(execution, status) ? execution[status] : "Unknown execution status") : "No runs";
export const evidenceLabel = (status?: EvidenceQuality | null) =>
  status ? (Object.hasOwn(quality, status) ? quality[status] : "Unknown evidence quality") : "Evidence not assessed";
export const label = (value?: string | null) =>
  value ? value.replace(/_/g, " ").replace(/^./, (initial) => initial.toUpperCase()) : "Unavailable";

const numbers = new Intl.NumberFormat("en-US");
const decimals = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const utcDate = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const localDate = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" });
const clock = new Intl.DateTimeFormat("en-US", { hour: "numeric", minute: "2-digit", second: "2-digit" });

export const count = (value: number) => numbers.format(value);
export const signed = (value: number, unit: "%" | " pp") =>
  (value > 0 ? "+" : value < 0 ? "−" : "") + decimals.format(Math.abs(value)) + unit;
export const timeLabel = (value: string) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Time unavailable" : clock.format(date);
};
export const dateLabel = (value?: string | null) => {
  if (!value) return "Unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unavailable" : utcDate.format(date);
};
export const localDateLabel = (value: string) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unavailable" : localDate.format(date);
};

export function price(value: number, currency?: string | null) {
  if (currency && /^[A-Z]{3}$/.test(currency)) {
    return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(value);
  }
  return decimals.format(value);
}

export function safeCitation(raw?: string | null) {
  if (!raw || !/^https?:\/\//i.test(raw) || /[\u0000-\u0020\u007f]/.test(raw)) return undefined;
  try {
    const url = new URL(raw);
    if ((url.protocol !== "http:" && url.protocol !== "https:") || url.username || url.password) return undefined;
    return url.href;
  } catch {
    return undefined;
  }
}
