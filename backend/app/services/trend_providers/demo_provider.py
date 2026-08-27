"""
DemoTrendProvider — a curated, realistic-looking trend dataset.

This is what powers the app out of the box, with zero external API keys or
network calls required. Every field is hand-set to look like what a real
provider (Google Trends / Reddit / a social listening tool) would return, so
GoogleTrendsProvider and RedditProvider can be dropped in later as
plug-compatible replacements — see get_provider() in __init__.py.

The `summary` field for each trend is deliberately short and factual
(what/when/who) — it is retrieved-style data, not AI opinion. All brand
interpretation happens later, in llm_service.py, and is stored separately
on TrendAnalysis so the UI can distinguish "what we know" from "what the AI
thinks about it."
"""
import datetime as dt
from typing import List

from .base import TrendData, TrendProvider

_NOW = dt.datetime.utcnow()


def _hours_ago(h):
    return _NOW - dt.timedelta(hours=h)


_DEMO_TRENDS: List[TrendData] = [
    TrendData(
        name="Demure",
        category="Cultural / Social Media",
        status="Rising",
        momentum=92,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Phrase popularized by creator Jools Lebron ('very demure, very mindful') "
            "describing understated, composed, low-key behavior; resurfaces regularly "
            "as a flexible caption/meme format."
        ),
        keywords=["very demure", "very mindful", "understated", "clean girl"],
    ),
    TrendData(
        name="Clean Girl Aesthetic",
        category="Beauty / Lifestyle",
        status="Peaking",
        momentum=88,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Minimalist beauty look built around dewy skin, slicked-back buns and "
            "'your skin but better' makeup; consistently one of the top beauty aesthetics "
            "on short-form video."
        ),
        keywords=["slicked bun", "dewy skin", "minimal makeup", "skin barrier"],
    ),
    TrendData(
        name="Brainrot",
        category="Internet Culture",
        status="Peaking",
        momentum=85,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Gen Z/Alpha slang for chaotic, low-effort, extremely online humor, often "
            "used self-deprecatingly about excessive short-form video consumption."
        ),
        keywords=["skibidi", "gen alpha slang", "short-form video", "chaotic humor"],
    ),
    TrendData(
        name="Coquette Aesthetic",
        category="Fashion / Lifestyle",
        status="Peaking",
        momentum=83,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Hyper-feminine fashion and content aesthetic built around bows, lace and "
            "pastels, popular across TikTok and Pinterest moodboards."
        ),
        keywords=["bows", "coquette", "feminine aesthetic", "pastel"],
    ),
    TrendData(
        name="De-influencing",
        category="Consumer / Beauty",
        status="Rising",
        momentum=81,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Creators publicly recommending AGAINST overhyped products and "
            "overconsumption, pushing more selective, needs-based purchasing."
        ),
        keywords=["overconsumption", "product dupes", "mindful spending", "anti-haul"],
    ),
    TrendData(
        name="Underconsumption Core",
        category="Lifestyle / Sustainability",
        status="Rising",
        momentum=76,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Aesthetic and movement celebrating using up what you already own instead "
            "of buying new — a direct reaction to haul culture."
        ),
        keywords=["use what you have", "anti-haul", "sustainable living"],
    ),
    TrendData(
        name="Monsoon Skincare",
        category="Seasonal / Lifestyle",
        status="Rising",
        momentum=78,
        source="Demo Dataset (Seasonal Search)",
        summary=(
            "Seasonal spike in search and content around adapting skincare routines to "
            "humidity, sweat and rain — recurring annually in South Asian markets during "
            "monsoon months."
        ),
        keywords=["monsoon skin", "humidity skincare", "oily skin routine"],
    ),
    TrendData(
        name="Back To School",
        category="Seasonal / Retail",
        status="Rising",
        momentum=74,
        source="Demo Dataset (Seasonal Search)",
        summary=(
            "Annual spike in shopping and routine-planning content tied to the start of "
            "the school/college year."
        ),
        keywords=["school supplies", "dorm room", "study routine"],
    ),
    TrendData(
        name="Performance Everything",
        category="Fitness / Wellness",
        status="Rising",
        momentum=70,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Trend of applying athletic 'performance' framing — protocols, tracking, "
            "recovery — to everyday non-sport routines like skincare, sleep or work."
        ),
        keywords=["biohacking", "protocol", "optimize routine", "recovery"],
    ),
    TrendData(
        name="Girl Dinner",
        category="Lifestyle / Food",
        status="Cooling",
        momentum=40,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Trend of assembling a meal from small snack items instead of cooking, "
            "framed humorously; usage volume has been declining for several months."
        ),
        keywords=["snack plate", "no-cook meal"],
    ),
    TrendData(
        name="Roman Empire",
        category="Internet Culture",
        status="Cooling",
        momentum=35,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Meme format asking how often people think about the Roman Empire, used as "
            "a joke template for any niche obsession; past its peak."
        ),
        keywords=["niche obsession meme", "how often do you think about"],
    ),
    TrendData(
        name="Corecore",
        category="Internet Culture",
        status="Cooling",
        momentum=30,
        source="Demo Dataset (Social Listening)",
        summary=(
            "Surreal video-editing trend juxtaposing unrelated clips with music to evoke "
            "a mood or a critique of modern life; niche and declining in mainstream reach."
        ),
        keywords=["core aesthetic edit", "video essay"],
    ),
]


class DemoTrendProvider(TrendProvider):
    """Always available, always deterministic. This is the default provider
    and the one used for the hackathon demo flow."""

    name = "demo"

    def get_trending(self, limit: int = 12) -> List[TrendData]:
        return _DEMO_TRENDS[:limit]
