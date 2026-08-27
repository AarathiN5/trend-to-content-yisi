"""
TrendProvider — the pluggable interface every trend data source implements.

Adding a new source (TikTok Creative Center, a paid trends API, an internal
social-listening feed, etc.) only requires implementing `get_trending()`
below and registering the class in `services/trend_providers/__init__.py`.
Nothing else in the app needs to change.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


@dataclass
class TrendData:
    """Provider-agnostic shape for a single trend. Everything here is treated
    as RETRIEVED data (not AI-authored) — the LLM only ever *interprets* it,
    it never invents these fields."""
    name: str
    category: str
    status: str            # "Rising" | "Peaking" | "Cooling"
    momentum: int           # 0-100
    source: str             # human-readable source label, e.g. "Google Trends"
    summary: str             # one short factual sentence about the trend
    keywords: List[str] = field(default_factory=list)


class TrendProvider(ABC):
    """Base interface for any trend data source."""

    name: str = "base"

    @abstractmethod
    def get_trending(self, limit: int = 12) -> List[TrendData]:
        """Return up to `limit` currently trending items. Implementations
        should raise an exception on failure rather than returning an empty
        list silently, so callers can decide how to fall back."""
        raise NotImplementedError
