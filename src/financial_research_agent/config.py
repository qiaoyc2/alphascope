"""Explicit configuration loading, independent of terminal/editor settings."""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from financial_research_agent.providers.llm import LLMProvider


class LLMSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    provider: Literal["ollama"] = "ollama"
    model: str = Field(default="qwen3:8b", min_length=1, pattern=r"^\S+$")
    temperature: float = Field(default=0, ge=0, le=2, allow_inf_nan=False)
    num_ctx: int = Field(default=4096, ge=512, le=131072)
    base_url: str = "http://localhost:11434"
    thinking: bool = False
    timeout_seconds: float = Field(default=60, gt=0, le=600, allow_inf_nan=False)
    max_retries: int = Field(default=1, ge=0, le=2)
    num_predict: int = Field(default=512, ge=64, le=4096)

    @model_validator(mode="after")
    def local_endpoint_only(self) -> Self:
        """Remote research transmission is outside this milestone's authorization."""
        parsed = urlsplit(self.base_url)
        host = parsed.hostname or ""
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host.lower() == "localhost"
        if (
            parsed.scheme not in {"http", "https"}
            or not loopback
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("OLLAMA_BASE_URL must be a loopback HTTP(S) origin")
        # Accessing .port also validates malformed/out-of-range ports.
        parsed.port
        return self


_ENV_FIELDS = {
    "LLM_PROVIDER": "provider",
    "LLM_MODEL": "model",
    "LLM_TEMPERATURE": "temperature",
    "LLM_NUM_CTX": "num_ctx",
    "OLLAMA_BASE_URL": "base_url",
    "LLM_THINKING": "thinking",
    "LLM_TIMEOUT_SECONDS": "timeout_seconds",
    "LLM_MAX_RETRIES": "max_retries",
    "LLM_NUM_PREDICT": "num_predict",
}


def load_llm_settings(env_file: Path | str | None = None) -> LLMSettings:
    """Load the source checkout's .env (or an explicit file); shell values win.

    Loading is explicit, not an import side effect. Unrelated settings, including
    the SEC User-Agent, are preserved. No configuration values are logged.
    """
    path = Path(env_file) if env_file is not None else Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(path, override=False, interpolate=False, encoding="utf-8-sig")
    return LLMSettings.model_validate(
        {field: os.environ[key] for key, field in _ENV_FIELDS.items() if key in os.environ}
    )


@contextmanager
def open_llm_provider(settings: LLMSettings) -> Iterator[LLMProvider]:
    """Open the configured provider at the application boundary."""
    from financial_research_agent.providers.ollama import OllamaProvider

    with OllamaProvider(LLMSettings.model_validate(settings.model_dump())) as provider:
        yield provider


class MarketDataSettings(BaseModel):
    """Explicit opt-in; absence of Alpaca credentials never changes Yahoo selection."""
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    provider: Literal["yahoo", "alpaca"] = "yahoo"
    api_key_id: SecretStr = Field(default_factory=lambda: SecretStr(""))
    api_secret_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    base_url: str = "https://data.alpaca.markets"
    feed: Literal["sip", "iex"] = "sip"
    adjustment: Literal["raw", "all"] = "all"
    timeout_seconds: float = Field(default=10, gt=0, le=60, allow_inf_nan=False)
    max_retries: int = Field(default=1, ge=0, le=2)
    max_pages: int = Field(default=20, ge=1, le=100)
    page_limit: int = Field(default=1000, ge=1, le=10000)

    @model_validator(mode="after")
    def data_origin_only(self) -> Self:
        if self.base_url.rstrip("/") != "https://data.alpaca.markets":
            raise ValueError("ALPACA_DATA_BASE_URL must be the official HTTPS market-data origin")
        return self


def load_market_data_settings(env_file: Path | str | None = None) -> MarketDataSettings:
    path = Path(env_file) if env_file is not None else Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(path, override=False, interpolate=False, encoding="utf-8-sig")
    fields = {
        "MARKET_DATA_PROVIDER": "provider", "ALPACA_API_KEY_ID": "api_key_id",
        "ALPACA_API_SECRET_KEY": "api_secret_key", "ALPACA_DATA_BASE_URL": "base_url",
        "ALPACA_STOCK_FEED": "feed", "ALPACA_ADJUSTMENT": "adjustment",
    }
    return MarketDataSettings.model_validate({field: os.environ[key] for key, field in fields.items() if key in os.environ})


def create_market_data_provider(settings: MarketDataSettings | None = None):
    settings = settings or load_market_data_settings()
    if settings.provider == "alpaca":
        from financial_research_agent.providers.alpaca import AlpacaProvider
        return AlpacaProvider(settings)
    from financial_research_agent.providers.yahoo_finance import YahooFinanceProvider
    return YahooFinanceProvider(timeout_seconds=settings.timeout_seconds)


class WebSearchSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    enabled: bool = False
    provider: Literal["tavily"] = "tavily"
    api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    free_only_verified: bool = False
    base_url: str = "https://api.tavily.com"
    search_depth: Literal["basic", "advanced"] = "basic"
    max_results: int = Field(default=5, ge=1, le=10)
    max_search_calls: int = Field(default=3, ge=1, le=10)
    max_extract_urls: int = Field(default=5, ge=1, le=10)
    max_credits: int = Field(default=5, ge=1, le=20)
    max_monthly_credits: int = Field(default=1000, ge=1, le=1000)
    timeout_seconds: float = Field(default=10, ge=2, le=30, allow_inf_nan=False)

    @model_validator(mode="after")
    def official_origin_only(self) -> Self:
        if self.base_url.rstrip("/") != "https://api.tavily.com":
            raise ValueError("TAVILY_BASE_URL must be the official HTTPS API origin")
        return self

    @property
    def ready(self) -> bool:
        key = self.api_key.get_secret_value()
        return self.enabled and self.free_only_verified and bool(key) and not any(c.isspace() for c in key)


def load_web_search_settings(env_file: Path | str | None = None) -> WebSearchSettings:
    path = Path(env_file) if env_file is not None else Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(path, override=False, interpolate=False, encoding="utf-8-sig")
    fields = {
        "WEB_SEARCH_ENABLED": "enabled", "WEB_SEARCH_PROVIDER": "provider",
        "TAVILY_API_KEY": "api_key", "WEB_SEARCH_FREE_ONLY_VERIFIED": "free_only_verified",
        "TAVILY_BASE_URL": "base_url", "TAVILY_SEARCH_DEPTH": "search_depth",
        "WEB_SEARCH_MAX_RESULTS": "max_results", "WEB_SEARCH_MAX_CALLS_PER_RUN": "max_search_calls",
        "WEB_EXTRACT_MAX_URLS_PER_RUN": "max_extract_urls",
        "WEB_SEARCH_MAX_CREDITS_PER_RUN": "max_credits",
        "WEB_SEARCH_MAX_MONTHLY_CREDITS": "max_monthly_credits",
        "TAVILY_TIMEOUT_SECONDS": "timeout_seconds",
    }
    return WebSearchSettings.model_validate({field: os.environ[key] for key, field in fields.items() if key in os.environ})
