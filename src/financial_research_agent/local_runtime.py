"""Compose the existing local providers and expose supply-side configuration safely."""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from pathlib import Path

from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.runner import ResearchObserver, ResearchRun, ResearchRunner
from financial_research_agent.config import (
    MarketDataSettings, WebSearchSettings, create_market_data_provider, load_llm_settings,
    load_market_data_settings, load_web_search_settings, open_llm_provider,
)
from financial_research_agent.execution import RunControl
from financial_research_agent.local_models import CreditStatus, ProviderStatus, SystemStatus
from financial_research_agent.models import utc_now
from financial_research_agent.providers.alpaca import AlpacaProvider
from financial_research_agent.providers.doj_press_releases import DoJPressReleaseProvider
from financial_research_agent.providers.sec_edgar import SecEdgarProvider
from financial_research_agent.tools.calculator import CalculatorTool
from financial_research_agent.tools.market_data import MarketDataTool
from financial_research_agent.tools.news import NewsTool
from financial_research_agent.tools.sec_filings import SecFilingsTool
from financial_research_agent.tools.web_search import WEB_CREDIT_LEDGER, WebResearchTool


def _sec_tool() -> SecFilingsTool | None:
    try:
        return SecFilingsTool(SecEdgarProvider(user_agent=os.environ.get("ALPHASCOPE_SEC_USER_AGENT", "")))
    except ValueError:
        return None


def configured_tools(market: MarketDataSettings | None = None, web: WebSearchSettings | None = None) -> ToolRegistry:
    try:
        search = WebResearchTool.configured(settings=web)
    except ValueError:
        search = None
    return ToolRegistry(
        market_data=MarketDataTool(create_market_data_provider(market)), calculator=CalculatorTool(),
        news=NewsTool(DoJPressReleaseProvider()), sec_filings=_sec_tool(), web=search,
    )


def _reserved(month: str, ledger: Path) -> int | None:
    if not ledger.is_file():
        return 0
    try:
        with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            row = db.execute("SELECT reserved FROM usage WHERE month = ?", (month,)).fetchone()
            return row[0] if row else 0
    except sqlite3.Error:
        return None


class ConfiguredRuntime:
    def __init__(self) -> None:
        self.llm = load_llm_settings()
        self.market = load_market_data_settings()
        try:
            self.web = load_web_search_settings()
        except ValueError:
            self.web = WebSearchSettings()
        self.secrets = tuple(
            value for key in ("TAVILY_API_KEY", "ALPACA_API_KEY_ID", "ALPACA_API_SECRET_KEY",
                              "OPENAI_API_KEY", "ANTHROPIC_API_KEY")
            if (value := os.environ.get(key, "").strip())
        )

    def run(self, question: str, control: RunControl, observe: ResearchObserver) -> ResearchRun:
        tools = configured_tools(self.market, self.web)
        with open_llm_provider(self.llm) as provider:
            try:
                return ResearchRunner(provider, tools).run(
                    question, control=control, observer=observe,
                )
            finally:
                # The deadline can end the runner's wait while provider I/O is still active.
                control.drain()
                if tools.market_data is not None and isinstance(tools.market_data.provider, AlpacaProvider):
                    tools.market_data.provider.close()

    def status(self) -> SystemStatus:
        period = utc_now().strftime("%Y-%m")
        alpaca_keys = bool(self.market.api_key_id.get_secret_value() and self.market.api_secret_key.get_secret_value())
        return SystemStatus(
            runtime=ProviderStatus(name="ollama", configured=True), model=self.llm.model,
            market_data=ProviderStatus(name=self.market.provider, configured=True, credentials_present=alpaca_keys),
            sec_edgar=ProviderStatus(name="sec_edgar", configured=_sec_tool() is not None,
                                     credentials_present=None),
            web_search=ProviderStatus(
                name=self.web.provider, configured=self.web.enabled,
                credentials_present=bool(self.web.api_key.get_secret_value()),
            ),
            web_search_enabled=self.web.enabled, web_search_free_only_verified=self.web.free_only_verified,
            web_search_ready=self.web.ready,
            credits=CreditStatus(period_utc=period, reserved=_reserved(period, WEB_CREDIT_LEDGER),
                                 monthly_limit=self.web.max_monthly_credits, per_run_limit=self.web.max_credits),
        )
