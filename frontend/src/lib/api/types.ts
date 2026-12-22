import type { components } from "./schema";

type Schemas = components["schemas"];
export type ActivityEvent = Schemas["ActivityEvent"];
export type ActivityType = ActivityEvent["type"];
export type EvidenceQuality = Schemas["QualityStatus"];
export type ExecutionStatus = Schemas["ExecutionStatus"];
export type MarketMetric = Schemas["MarketMetric"];
export type Overview = Schemas["Overview"];
export type PriceSeries = Schemas["PriceSeries"];
export type ProviderStatus = Schemas["ProviderStatus"];
export type ReportFinding = Schemas["ReportFinding"];
export type ResearchReport = Schemas["ResearchReport"];
export type RunDetail = Schemas["RunDetail"];
export type RunSummary = Schemas["RunSummary"];
export type SessionFilter = Schemas["SessionFilter"];
export type SessionSummary = Schemas["SessionSummary"];
export type SubmitRun = Schemas["SubmitRun"];
export type SystemStatus = Schemas["SystemStatus"];
