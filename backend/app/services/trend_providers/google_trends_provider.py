"""
GoogleTrendsProvider — live, free trend data via the unofficial `pytrends`
client for Google Trends' "daily trending searches" feed.

This is best-effort by design: Google Trends has no official free API,
`pytrends` scrapes a public endpoint that occasionally rate-limits or
changes shape, and trending *searches* (not hashtags/phrases) need light
massaging before they look like the rest of the app's trend cards. If
anything goes wrong, this provider raises and the caller (see
`get_provider()` in `__init__.py`) falls back to DemoTrendProvider so the
app never breaks a demo.

To turn this on:
  1. pip install pytrends
  2. set TREND_PROVIDER=google in .env
  3. optionally set TRENDS_REGION (e.g. IN, US, GB)
"""
import os
from typing import List

from .base import TrendData, TrendProvider

_REGION = os.getenv("TRENDS_REGION", "IN")


def _guess_category(keyword: str) -> str:
    """Very light heuristic categorizer — real deployments should replace
    this with a proper topic classifier or the category pytrends returns
    for interest-over-time queries."""
    kw = keyword.lower()
    beauty = ["skin", "makeup", "beauty", "hair", "glow"]
    fashion = ["fashion", "wear", "outfit", "style", "dress"]
    food = ["recipe", "food", "restaurant", "coffee", "snack"]
    if any(t in kw for t in beauty):
        return "Beauty / Lifestyle"
    if any(t in kw for t in fashion):
        return "Fashion / Lifestyle"
    if any(t in kw for t in food):
        return "Lifestyle / Food"
    return "Cultural / Social Media"


class GoogleTrendsProvider(TrendProvider):
    name = "google"

    def get_trending(self, limit: int = 12) -> List[TrendData]:
        try:
            from pytrends.request import TrendReq  # optional dependency
        except ImportError as exc:
            raise RuntimeError(
                "pytrends is not installed. Run `pip install pytrends` to use "
                "the live Google Trends provider."
            ) from exc

        pytrends = TrendReq(hl="en-US", tz=330)
        df = pytrends.trending_searches(pn=_REGION)

        trends: List[TrendData] = []
        for i, row in enumerate(df[0].tolist()[:limit]):
            # Google Trends' daily trending list doesn't expose a momentum
            # score directly, so we approximate one from rank position —
            # this is clearly a heuristic, not a claim about search volume.
            momentum = max(30, 100 - i * 6)
            status = "Rising" if momentum >= 70 else ("Peaking" if momentum >= 50 else "Cooling")
            trends.append(
                TrendData(
                    name=row,
                    category=_guess_category(row),
                    status=status,
                    momentum=momentum,
                    source=f"Google Trends (Daily Trending Searches, {_REGION})",
                    summary=f"Currently among the top daily trending searches in {_REGION} on Google Trends.",
                    keywords=[row.lower()],
                )
            )
        if not trends:
            raise RuntimeError("Google Trends returned no data.")
        return trends
