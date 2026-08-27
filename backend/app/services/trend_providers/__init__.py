"""
Trend provider registry + factory.

    TrendProvider (base.py)
    ├── DemoTrendProvider     — curated local dataset, always available (default)
    ├── GoogleTrendsProvider  — live, via pytrends, best-effort
    └── RedditProvider        — live, via public Reddit JSON, best-effort

get_provider() reads TREND_PROVIDER from the environment and returns the
matching provider. Live providers are wrapped with automatic fallback to
DemoTrendProvider on any failure, so the app is never broken for a demo
even if a free/unofficial source is down or rate-limited.
"""
import logging
import os
from typing import List

from .base import TrendData, TrendProvider
from .demo_provider import DemoTrendProvider
from .google_trends_provider import GoogleTrendsProvider
from .reddit_provider import RedditProvider

logger = logging.getLogger("trend_providers")

_REGISTRY = {
    "demo": DemoTrendProvider,
    "google": GoogleTrendsProvider,
    "reddit": RedditProvider,
}


class FallbackTrendProvider(TrendProvider):
    """Wraps a live provider and transparently falls back to the demo
    dataset if the live call fails for any reason."""

    def __init__(self, primary: TrendProvider):
        self.primary = primary
        self.fallback = DemoTrendProvider()
        self.name = primary.name

    def get_trending(self, limit: int = 12) -> List[TrendData]:
        try:
            trends = self.primary.get_trending(limit=limit)
            for t in trends:
                t.source = f"{t.source} · live"
            return trends
        except Exception as exc:  # noqa: BLE001 — intentionally broad, this is a resilience boundary
            logger.warning("Live trend provider '%s' failed (%s) — falling back to demo dataset.",
                            self.primary.name, exc)
            trends = self.fallback.get_trending(limit=limit)
            for t in trends:
                t.source = f"{t.source} · fallback, live source unavailable"
            return trends


def get_provider() -> TrendProvider:
    provider_key = os.getenv("TREND_PROVIDER", "demo").lower()
    provider_cls = _REGISTRY.get(provider_key, DemoTrendProvider)

    if provider_key == "demo":
        return DemoTrendProvider()
    return FallbackTrendProvider(provider_cls())
