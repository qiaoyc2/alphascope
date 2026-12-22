export interface paths {
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/system/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** System Status */
        get: operations["system_status_api_system_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/overview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Overview */
        get: operations["overview_api_overview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sessions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Sessions */
        get: operations["sessions_api_sessions_get"];
        put?: never;
        /** Create Session */
        post: operations["create_session_api_sessions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sessions/{session_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Session */
        get: operations["session_api_sessions__session_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Rename */
        patch: operations["rename_api_sessions__session_id__patch"];
        trace?: never;
    };
    "/api/sessions/{session_id}/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Submit */
        post: operations["submit_api_sessions__session_id__runs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Run Detail */
        get: operations["run_detail_api_runs__run_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cancel */
        post: operations["cancel_api_runs__run_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Mark Read */
        post: operations["mark_read_api_runs__run_id__read_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}/clarification/dismiss": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Dismiss */
        post: operations["dismiss_api_runs__run_id__clarification_dismiss_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}/report": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Export */
        get: operations["export_api_runs__run_id__report_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/runs/{run_id}/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Events */
        get: operations["events_api_runs__run_id__events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** CalculationMetric */
        CalculationMetric: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "calculation";
            /** Finding Id */
            finding_id: string;
            /** Result Id */
            result_id: string;
            /** Operation */
            operation: string;
            /**
             * Unit
             * @enum {string}
             */
            unit: "percent" | "percentage_points" | "annualized_percent" | "periodic_percent" | "correlation_coefficient" | "input_price_units";
            /** Value */
            value: number | null;
            /** Formula */
            formula: string;
            /** Source Result Ids */
            source_result_ids: string[];
        };
        /** CitationRecord */
        CitationRecord: {
            /** Evidence Ids */
            evidence_ids: string[];
            /** Observation Id */
            observation_id: string;
            /** Result Id */
            result_id: string;
            /** Retrieved At */
            retrieved_at?: string | null;
            /** Published At */
            published_at?: string | null;
        };
        /**
         * ClaimKind
         * @enum {string}
         */
        ClaimKind: "market_return" | "event_record" | "filing_record" | "calculation" | "temporal_association" | "hypothesis" | "causal_conclusion" | "web_discovery" | "web_report";
        /** Clarification */
        Clarification: {
            /** Request */
            request: string;
            /** Resolved At */
            resolved_at: string | null;
            /** Resolution */
            resolution: ("restated" | "dismissed") | null;
            /** Resolving Run Id */
            resolving_run_id: string | null;
        };
        /**
         * Completeness
         * @enum {string}
         */
        Completeness: "complete" | "partial" | "truncated" | "empty" | "failed" | "unvalidated";
        /** CreateSession */
        CreateSession: {
            /**
             * Title
             * @default New research
             */
            title: string;
        };
        /** CreditStatus */
        CreditStatus: {
            /** Period Utc */
            period_utc: string;
            /** Reserved */
            reserved: number | null;
            /** Monthly Limit */
            monthly_limit: number;
            /** Per Run Limit */
            per_run_limit: number;
        };
        /** ErrorDetail */
        ErrorDetail: {
            /** Code */
            code: string;
            /** Message */
            message: string;
        };
        /** ErrorResponse */
        ErrorResponse: {
            error: components["schemas"]["ErrorDetail"];
        };
        /**
         * EventDateStatus
         * @enum {string}
         */
        EventDateStatus: "issuer_schedule" | "unofficial_estimate" | "related_unofficial_estimate" | "historical" | "ambiguous" | "issuer_material_reviewed";
        /** EventTiming */
        EventTiming: {
            status: components["schemas"]["EventDateStatus"];
            /** Start */
            start?: string | null;
            /** End */
            end?: string | null;
            /** Label */
            label?: string | null;
        };
        /** EvidenceRecord */
        EvidenceRecord: {
            /** Evidence Id */
            evidence_id: string;
            /** Claim */
            claim: string;
            /** Evidence Type */
            evidence_type: string;
            /** Observation Ids */
            observation_ids: string[];
            /** Retrieved At */
            retrieved_at: string | null;
            /** Event At */
            event_at: string | null;
        };
        /**
         * ExecutionStatus
         * @enum {string}
         */
        ExecutionStatus: "queued" | "running" | "completed" | "awaiting_input" | "failed" | "cancellation_requested" | "cancelled" | "interrupted";
        /** Health */
        Health: {
            /**
             * Available
             * @default true
             * @constant
             */
            available: true;
        };
        /** HypothesisEvidence */
        HypothesisEvidence: {
            /** Hypothesis Id */
            hypothesis_id: string;
            /** Supporting Evidence Ids */
            supporting_evidence_ids: string[];
            /** Countervailing Evidence Ids */
            countervailing_evidence_ids: string[];
        };
        /**
         * HypothesisStatus
         * @enum {string}
         */
        HypothesisStatus: "unverified" | "supported" | "weakened" | "rejected" | "inconclusive";
        /** MarketMetric */
        MarketMetric: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "market_return";
            /** Finding Id */
            finding_id: string;
            /** Result Id */
            result_id: string;
            /**
             * Requested Start Date
             * Format: date
             */
            requested_start_date: string;
            /**
             * Requested End Date
             * Format: date
             */
            requested_end_date: string;
            /**
             * Effective Start Date
             * Format: date
             */
            effective_start_date: string;
            /**
             * Effective End Date
             * Format: date
             */
            effective_end_date: string;
            /** Session Count */
            session_count: number;
            price_basis: components["schemas"]["PriceBasis"];
            /** Provider */
            provider?: string | null;
            /** Feed */
            feed?: string | null;
            /** Adjustment */
            adjustment?: string | null;
            /** Retrieved At */
            retrieved_at?: string | null;
            /** Coverage Warnings */
            coverage_warnings?: string[];
            /** Benchmark Provider */
            benchmark_provider?: string | null;
            /** Benchmark Feed */
            benchmark_feed?: string | null;
            stock: components["schemas"]["PriceEndpoints"];
            benchmark?: components["schemas"]["PriceEndpoints"] | null;
            /** Relative Performance Percentage Points */
            relative_performance_percentage_points?: number | null;
        };
        /** NarrativeMetadata */
        NarrativeMetadata: {
            /**
             * Mode
             * @default deterministic
             * @enum {string}
             */
            mode: "deterministic" | "llm_assisted" | "fallback";
            /** Validation Succeeded */
            validation_succeeded?: boolean | null;
            /**
             * Fallback Used
             * @default false
             */
            fallback_used: boolean;
            /** Failure Category */
            failure_category?: string | null;
            /**
             * Prompt Bytes
             * @default 0
             */
            prompt_bytes: number;
            /** Model */
            model?: string | null;
            /**
             * Requests
             * @default 0
             */
            requests: number;
            /** Input Tokens */
            input_tokens?: number | null;
            /** Output Tokens */
            output_tokens?: number | null;
            /**
             * Elapsed Seconds
             * @default 0
             */
            elapsed_seconds: number;
        };
        /** NeedsReview */
        NeedsReview: {
            /** Total */
            total: number;
            /** Unread Results */
            unread_results: number;
            /** Awaiting Input */
            awaiting_input: number;
            /** Overlap */
            overlap: number;
        };
        /**
         * ObservationProvenance
         * @enum {string}
         */
        ObservationProvenance: "unspecified" | "live_provider" | "historical_fixture" | "simulated_fixture" | "user_input" | "derived";
        /** Overview */
        Overview: {
            /** Total Sessions */
            total_sessions: number;
            /** Sufficient Sessions */
            sufficient_sessions: number;
            needs_review: components["schemas"]["NeedsReview"];
        };
        /**
         * PriceBasis
         * @enum {string}
         */
        PriceBasis: "raw_close" | "adjusted_close";
        /** PriceEndpoints */
        PriceEndpoints: {
            /** Ticker */
            ticker: string;
            /** Currency */
            currency: string | null;
            /** Start Price */
            start_price: number;
            /** End Price */
            end_price: number;
            /** Return Pct */
            return_pct: number;
        };
        /** PricePoint */
        PricePoint: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Close */
            close: number;
        };
        /** PriceSeries */
        PriceSeries: {
            /** Result Id */
            result_id: string;
            /** Ticker */
            ticker: string;
            price_basis: components["schemas"]["PriceBasis"];
            /** Points */
            points: components["schemas"]["PricePoint"][];
        };
        /** ProviderStatus */
        ProviderStatus: {
            /** Name */
            name: string;
            /** Configured */
            configured: boolean;
            /** Credentials Present */
            credentials_present?: boolean | null;
            /** Reachable */
            reachable?: boolean | null;
            /** Verified */
            verified?: boolean | null;
        };
        /**
         * QualityStatus
         * @enum {string}
         */
        QualityStatus: "sufficient" | "partial" | "insufficient" | "conflicted" | "unsupported";
        /**
         * Relevance
         * @enum {string}
         */
        Relevance: "relevant" | "unrelated" | "unknown";
        /** RenameSession */
        RenameSession: {
            /** Title */
            title: string;
        };
        /** ReportCitation */
        ReportCitation: {
            /** Number */
            number: number;
            /** Url */
            url?: string | null;
            /** Title */
            title?: string | null;
            provenance: components["schemas"]["ObservationProvenance"];
            /** Observation Id */
            observation_id: string;
            /** Result Id */
            result_id: string;
            /** Retrieved At */
            retrieved_at?: string | null;
            /** Published At */
            published_at?: string | null;
            /** Records */
            records: components["schemas"]["CitationRecord"][];
        };
        /** ReportCoverage */
        ReportCoverage: {
            /** Observation Id */
            observation_id: string;
            /** Result Id */
            result_id: string;
            tool: components["schemas"]["ToolName"] | null;
            provenance: components["schemas"]["ObservationProvenance"];
            completeness: components["schemas"]["Completeness"];
            relevance: components["schemas"]["Relevance"];
            /** Limitations */
            limitations?: string[];
            /** Truncated */
            truncated?: boolean | null;
            /** Truncation Reason */
            truncation_reason?: string | null;
            /** Duplicate Of */
            duplicate_of?: string | null;
            /** Web Sources */
            web_sources?: components["schemas"]["WebSourceAssessment"][];
            /** Research Summary */
            research_summary?: string | null;
            /** Error Code */
            error_code?: string | null;
        };
        /** ReportFinding */
        ReportFinding: {
            /** Finding Id */
            finding_id: string;
            /** Statement */
            statement: string;
            support_status: components["schemas"]["SupportStatus"];
            kind: components["schemas"]["ClaimKind"];
            /** Evidence Ids */
            evidence_ids?: string[];
            /** Observation Ids */
            observation_ids?: string[];
            /** Limitations */
            limitations?: string[];
            /** Citation Numbers */
            citation_numbers: number[];
            /** Provenance */
            provenance: components["schemas"]["ObservationProvenance"][];
            /** Independently Verified */
            independently_verified: boolean;
        };
        /** ReportHypothesis */
        ReportHypothesis: {
            /** Hypothesis Id */
            hypothesis_id: string;
            /** Statement */
            statement: string;
            /** Depends On Contradicted Premise */
            depends_on_contradicted_premise: boolean;
            /** Evidence Needed */
            evidence_needed: string[];
            /** Support To Seek */
            support_to_seek?: string | null;
            /** Counterevidence To Seek */
            counterevidence_to_seek?: string | null;
            planner_status: components["schemas"]["HypothesisStatus"];
            /**
             * Support Status
             * @default not_evaluated
             * @constant
             */
            support_status: "not_evaluated";
            /** Supporting Observation Ids */
            supporting_observation_ids: string[];
            /** Contradicting Observation Ids */
            contradicting_observation_ids: string[];
            /** Supporting Web Citations */
            supporting_web_citations?: number[];
            /** Contradicting Web Citations */
            contradicting_web_citations?: number[];
        };
        /** ResearchLimits */
        ResearchLimits: {
            /**
             * Max Steps
             * @default 8
             */
            max_steps: number;
            /**
             * Max Tool Calls
             * @default 8
             */
            max_tool_calls: number;
            /**
             * Max Consecutive Failures
             * @default 2
             */
            max_consecutive_failures: number;
            /**
             * Max Repeated Proposals
             * @default 2
             */
            max_repeated_proposals: number;
            /**
             * Max Llm Requests
             * @default 12
             */
            max_llm_requests: number;
            /**
             * Runtime Seconds
             * @default 240
             */
            runtime_seconds: number;
        };
        /** ResearchReport */
        ResearchReport: {
            /**
             * Schema Version
             * @default 1.0
             * @constant
             */
            schema_version: "1.0";
            /**
             * Report Id
             * Format: uuid
             */
            report_id: string;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /** Question */
            question: string;
            /** Ticker */
            ticker?: string | null;
            /** Company */
            company?: string | null;
            /** Benchmark */
            benchmark?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** As Of Date */
            as_of_date?: string | null;
            /** Event Reference Date */
            event_reference_date?: string | null;
            research_limits?: components["schemas"]["ResearchLimits"] | null;
            /** Executive Summary */
            executive_summary: string;
            /** Executive Finding Id */
            executive_finding_id?: string | null;
            stop_reason: components["schemas"]["StopReason"];
            /** Stop Explanation */
            stop_explanation: string;
            quality_status: components["schemas"]["QualityStatus"];
            research_status: components["schemas"]["ResearchStatus"];
            /** Goal Satisfied */
            goal_satisfied: boolean;
            /** Supported Findings */
            supported_findings: components["schemas"]["ReportFinding"][];
            /** Research Leads */
            research_leads?: components["schemas"]["ReportFinding"][];
            /** Disputed Findings */
            disputed_findings: components["schemas"]["ReportFinding"][];
            /** Hypotheses */
            hypotheses: components["schemas"]["ReportHypothesis"][];
            /** Open Questions */
            open_questions: string[];
            /** Coverage */
            coverage: components["schemas"]["ReportCoverage"][];
            /** Citations */
            citations: components["schemas"]["ReportCitation"][];
            /** Metrics */
            metrics: (components["schemas"]["MarketMetric"] | components["schemas"]["CalculationMetric"])[];
            /** Methodology */
            methodology: string[];
            narrative?: components["schemas"]["NarrativeMetadata"];
        };
        /** ResearchScope */
        ResearchScope: {
            research_type: components["schemas"]["ResearchType"];
            /** Company */
            company: string | null;
            /** Ticker */
            ticker: string | null;
            /** Benchmark */
            benchmark: string | null;
            /** Start Date */
            start_date: string | null;
            /** End Date */
            end_date: string | null;
            /** As Of Date */
            as_of_date: string | null;
        };
        /**
         * ResearchStatus
         * @enum {string}
         */
        ResearchStatus: "initialized" | "in_progress" | "completed" | "stopped" | "failed";
        /**
         * ResearchType
         * @enum {string}
         */
        ResearchType: "causal_price_move" | "price_comparison" | "regulatory" | "filings" | "other";
        /**
         * ReviewState
         * @enum {string}
         */
        ReviewState: "unread" | "read";
        /** RunDetail */
        RunDetail: {
            /** Id */
            id: string;
            /** Session Id */
            session_id: string;
            /** Question */
            question: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Started At */
            started_at: string | null;
            /** Completed At */
            completed_at: string | null;
            status: components["schemas"]["ExecutionStatus"];
            evidence_quality: components["schemas"]["QualityStatus"] | null;
            stop_reason: components["schemas"]["StopReason"] | null;
            review_state: components["schemas"]["ReviewState"] | null;
            clarification: components["schemas"]["Clarification"] | null;
            /** Report Available */
            report_available: boolean;
            /** Error Code */
            error_code: ("research_failed" | "storage_failed") | null;
            usage: components["schemas"]["Usage"] | null;
            /**
             * Operation In Flight
             * @default false
             */
            operation_in_flight: boolean;
            scope?: components["schemas"]["ResearchScope"] | null;
            result?: components["schemas"]["ResearchReport"] | null;
            /** Price Series */
            price_series?: components["schemas"]["PriceSeries"][];
            /** Evidence */
            evidence?: components["schemas"]["EvidenceRecord"][];
            /** Hypothesis Evidence */
            hypothesis_evidence?: components["schemas"]["HypothesisEvidence"][];
        };
        /** RunSummary */
        RunSummary: {
            /** Id */
            id: string;
            /** Session Id */
            session_id: string;
            /** Question */
            question: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Started At */
            started_at: string | null;
            /** Completed At */
            completed_at: string | null;
            status: components["schemas"]["ExecutionStatus"];
            evidence_quality: components["schemas"]["QualityStatus"] | null;
            stop_reason: components["schemas"]["StopReason"] | null;
            review_state: components["schemas"]["ReviewState"] | null;
            clarification: components["schemas"]["Clarification"] | null;
            /** Report Available */
            report_available: boolean;
            /** Error Code */
            error_code: ("research_failed" | "storage_failed") | null;
            usage: components["schemas"]["Usage"] | null;
        };
        /** SessionDetail */
        SessionDetail: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Latest Run Id */
            latest_run_id: string | null;
            latest_run_status: components["schemas"]["ExecutionStatus"] | null;
            /** Sufficient */
            sufficient: boolean;
            /** Unread Results */
            unread_results: boolean;
            /** Awaiting Input */
            awaiting_input: boolean;
            /** Needs Review */
            needs_review: boolean;
            /** Runs */
            runs: components["schemas"]["RunSummary"][];
            /** Total Runs */
            total_runs: number;
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
        };
        /**
         * SessionFilter
         * @enum {string}
         */
        SessionFilter: "all" | "sufficient" | "needs_review";
        /** SessionPage */
        SessionPage: {
            /** Sessions */
            sessions: components["schemas"]["SessionSummary"][];
            /** Total */
            total: number;
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
        };
        /** SessionSummary */
        SessionSummary: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Latest Run Id */
            latest_run_id: string | null;
            latest_run_status: components["schemas"]["ExecutionStatus"] | null;
            /** Sufficient */
            sufficient: boolean;
            /** Unread Results */
            unread_results: boolean;
            /** Awaiting Input */
            awaiting_input: boolean;
            /** Needs Review */
            needs_review: boolean;
        };
        /**
         * SourceClass
         * @enum {string}
         */
        SourceClass: "company_investor_relations" | "sec_filing" | "government_or_regulator" | "financial_journalism" | "analyst_commentary" | "aggregator_or_syndicated" | "unknown";
        /**
         * StopReason
         * @enum {string}
         */
        StopReason: "goal_satisfied" | "needs_clarification" | "insufficient_evidence" | "unsupported_question" | "budget_exhausted" | "repeated_action" | "invalid_proposal" | "tool_failure" | "llm_failure" | "execution_error" | "interrupted" | "cancelled";
        /** SubmitRun */
        SubmitRun: {
            /** Question */
            question: string;
            /** Resolves Run Id */
            resolves_run_id?: string | null;
        };
        /**
         * SupportStatus
         * @enum {string}
         */
        SupportStatus: "supported" | "partially_supported" | "unsupported" | "contradicted" | "not_evaluated";
        /** SystemStatus */
        SystemStatus: {
            /**
             * Available
             * @default true
             * @constant
             */
            available: true;
            runtime: components["schemas"]["ProviderStatus"];
            /** Model */
            model: string | null;
            market_data: components["schemas"]["ProviderStatus"];
            sec_edgar: components["schemas"]["ProviderStatus"];
            web_search: components["schemas"]["ProviderStatus"];
            /** Web Search Enabled */
            web_search_enabled: boolean;
            /** Web Search Free Only Verified */
            web_search_free_only_verified: boolean;
            /** Web Search Ready */
            web_search_ready: boolean;
            credits: components["schemas"]["CreditStatus"];
        };
        /**
         * ToolName
         * @enum {string}
         */
        ToolName: "market_data" | "calculator" | "sec_filings" | "news" | "web_search" | "web_extract";
        /** Usage */
        Usage: {
            /** Llm Requests */
            llm_requests: number;
            /** Input Tokens Reported */
            input_tokens_reported: number;
            /** Output Tokens Reported */
            output_tokens_reported: number;
            /** Tool Calls */
            tool_calls: number;
            /** Provider Calls Reported */
            provider_calls_reported: number;
            /** Elapsed Seconds */
            elapsed_seconds: number;
            /** Search Attempts */
            search_attempts: number;
            /** Extraction Attempts */
            extraction_attempts: number;
            /** Search Credits Reserved */
            search_credits_reserved: number;
            /** Search Credits Reported */
            search_credits_reported: number | null;
            limits?: components["schemas"]["ResearchLimits"] | null;
        };
        /** WebDate */
        WebDate: {
            /**
             * Day
             * Format: date
             */
            day: string;
            /** Timestamp */
            timestamp?: string | null;
            /**
             * Precision
             * @enum {string}
             */
            precision: "day" | "timestamp";
            /**
             * Provenance
             * @enum {string}
             */
            provenance: "provider_publication_or_update" | "provider_reported_publication" | "provider_reported_update";
        };
        /**
         * WebLeadRole
         * @enum {string}
         */
        WebLeadRole: "direct" | "market_context" | "low_relevance" | "administrative" | "inaccessible" | "outside_date_scope";
        /** WebSourceAssessment */
        WebSourceAssessment: {
            /** Source Id */
            source_id: string;
            /** Url */
            url: string;
            /** Title */
            title: string;
            /** Publisher */
            publisher: string | null;
            /** Domain */
            domain: string;
            /** Provider */
            provider: string;
            source_class: components["schemas"]["SourceClass"];
            publication: components["schemas"]["WebDate"] | null;
            updated: components["schemas"]["WebDate"] | null;
            /**
             * Retrieved At
             * Format: date-time
             */
            retrieved_at: string;
            /**
             * Stage
             * @enum {string}
             */
            stage: "search" | "extraction";
            /** Content Status */
            content_status: string;
            /** Date Scope */
            date_scope: string;
            /** As Of Eligible */
            as_of_eligible: boolean;
            /** Relevant */
            relevant: boolean;
            /** @default low_relevance */
            lead_role: components["schemas"]["WebLeadRole"];
            /** Matched Topics */
            matched_topics?: string[];
            /**
             * Truncated
             * @default false
             */
            truncated: boolean;
            /** Duplicate Of */
            duplicate_of?: string | null;
            /** Duplication Basis */
            duplication_basis?: string | null;
            /**
             * Issuer Candidate
             * @default false
             */
            issuer_candidate: boolean;
            event_timing?: components["schemas"]["EventTiming"] | null;
            /**
             * Schedule Lead
             * @default false
             */
            schedule_lead: boolean;
        };
        /** ActivityMetadata */
        ActivityMetadata: {
            tool?: components["schemas"]["ToolName"] | null;
            /** Step */
            step?: number | null;
            /** Hypothesis Count */
            hypothesis_count?: number | null;
        };
        /** ActivityEvent */
        ActivityEvent: {
            /** Id */
            id: number;
            /** Run Id */
            run_id: string;
            /**
             * Timestamp
             * Format: date-time
             */
            timestamp: string;
            /**
             * Type
             * @enum {string}
             */
            type: "run_created" | "run_started" | "goal_interpreted" | "tool_started" | "tool_completed" | "tool_failed" | "observation_recorded" | "hypothesis_updated" | "clarification_required" | "report_generated" | "run_completed" | "run_failed" | "cancellation_requested" | "run_cancelled" | "run_interrupted";
            /** Description */
            description: string;
            metadata?: components["schemas"]["ActivityMetadata"];
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health_api_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Health"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    system_status_api_system_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SystemStatus"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    overview_api_overview_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Overview"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    sessions_api_sessions_get: {
        parameters: {
            query?: {
                filter?: components["schemas"]["SessionFilter"];
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_session_api_sessions_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateSession"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    session_api_sessions__session_id__get: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                session_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionDetail"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    rename_api_sessions__session_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RenameSession"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    submit_api_sessions__session_id__runs_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SubmitRun"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    run_detail_api_runs__run_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunDetail"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_api_runs__run_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    mark_read_api_runs__run_id__read_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    dismiss_api_runs__run_id__clarification_dismiss_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    export_api_runs__run_id__report_get: {
        parameters: {
            query?: {
                format?: "md" | "json";
            };
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ResearchReport"];
                    "text/markdown": string;
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    events_api_runs__run_id__events_get: {
        parameters: {
            query?: {
                after?: number;
            };
            header?: {
                "last-event-id"?: number | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": string;
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Content Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
}
