"""
RedditProvider — pulls today's top discussion titles from a handful of
public subreddits via Reddit's unauthenticated `.json` endpoints (no API
key required, subject to Reddit's own rate limiting and terms of use).

This is meant as a second free, credential-free signal alongside Google
Trends — good for catching marketing/culture chatter that hasn't shown up
in search yet. Like GoogleTrendsProvider, it raises on any failure so the
caller can fall back to DemoTrendProvider.

To turn this on: set TREND_PROVIDER=reddit in .env
"""
from typing import List

import httpx

from .base import TrendData, TrendProvider

_SUBREDDITS = ["marketing", "OutOfTheLoop", "trendingsubreddits"]
_HEADERS = {"User-Agent": "yisi-hackathon-app/1.0"}


class RedditProvider(TrendProvider):
    name = "reddit"

    def get_trending(self, limit: int = 12) -> List[TrendData]:
        trends: List[TrendData] = []
        per_sub = max(1, limit // len(_SUBREDDITS))

        with httpx.Client(timeout=8.0, headers=_HEADERS) as client:
            for sub in _SUBREDDITS:
                try:
                    resp = client.get(f"https://www.reddit.com/r/{sub}/top.json?t=day&limit={per_sub}")
                    resp.raise_for_status()
                    data = resp.json()
                except (httpx.HTTPError, ValueError):
                    continue

                for child in data.get("data", {}).get("children", []):
                    post = child.get("data", {})
                    title = post.get("title")
                    if not title:
                        continue
                    upvotes = post.get("ups", 0)
                    # Cheap normalization of upvotes into a 0-100 momentum band —
                    # a real implementation would compare against subreddit baselines.
                    momentum = max(20, min(95, int(upvotes / 20)))
                    status = "Rising" if momentum >= 70 else ("Peaking" if momentum >= 45 else "Cooling")
                    trends.append(
                        TrendData(
                            name=title[:80],
                            category="Cultural / Social Media",
                            status=status,
                            momentum=momentum,
                            source=f"Reddit r/{sub} (Top, 24h)",
                            summary=f"Top discussion post today in r/{sub} with {upvotes} upvotes.",
                            keywords=[sub],
                        )
                    )

        if not trends:
            raise RuntimeError("Reddit provider returned no data.")
        return trends[:limit]
