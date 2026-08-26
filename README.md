# Yisi



**An AI assistant that turns emerging trends into brand-specific content opportunities.**

Not "an AI that generates social media posts." The point is the pipeline before generation:

```
TREND → UNDERSTAND TREND → MATCH WITH BRAND → SCORE RELEVANCE → RECOMMEND CONTENT → GENERATE CONTENT
```

What is trending? → Does it matter to my brand? → How can I use it? → What should I create?

Built as a hackathon MVP. Runs entirely locally, works with **zero API keys** out of the box
(demo trend data + template-based content generation), and gets sharper the moment you add an
Anthropic API key.

---

## 1. Project structure

```
trend-to-content/
├── backend/                     FastAPI + SQLite
│   ├── app/
│   │   ├── main.py              App entrypoint, CORS, router registration
│   │   ├── database.py          SQLAlchemy engine/session (SQLite)
│   │   ├── models.py            Brand, Trend, TrendAnalysis, ContentOpportunity,
│   │   │                        GeneratedContent, ContentCalendarItem
│   │   ├── schemas.py           Pydantic request/response contracts
│   │   ├── routers/             brands, trends, analysis, content, calendar, dashboard
│   │   └── services/
│   │       ├── trend_providers/ Modular trend data layer (see §6)
│   │       │   ├── base.py            TrendProvider interface + TrendData shape
│   │       │   ├── demo_provider.py   DemoTrendProvider — curated dataset, default
│   │       │   ├── google_trends_provider.py  Live Google Trends via pytrends
│   │       │   └── reddit_provider.py         Live Reddit trending discussion titles
│   │       ├── trend_sync.py    Upserts provider output into the `trends` table
│   │       ├── scoring.py       Deterministic relevance/opportunity scoring (see §5)
│   │       └── llm_service.py   AI prompts + template fallback (see §4)
│   ├── requirements.txt
│   └── .env.example
└── frontend/                    React (Vite) + Tailwind
    ├── src/
    │   ├── pages/                Onboarding, Dashboard, TrendDiscovery, TrendDetail, ContentCalendar
    │   ├── components/           Sidebar, TrendCard, ScoreDial, PulseBar, ContentGeneratorPanel, ...
    │   ├── context/BrandContext.jsx
    │   └── api/client.js         Thin fetch wrapper around the backend API
    ├── package.json
    └── .env.example
```

---

## 2. Installation

**Requirements:** Python 3.10+, Node 18+.

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # edit if you want live AI or live trends — see §3
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env            # only needed if your backend isn't on localhost:8000
```

---

## 3. Environment variables

**backend/.env**

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | *(empty)* | Enables real AI analysis/content generation. Empty = template fallback, app still fully works. |
| `ANTHROPIC_MODEL` | `claude-sonnet-5` | Model used for all LLM calls. |
| `TREND_PROVIDER` | `demo` | `demo` \| `google` \| `reddit` — see §6. |
| `TRENDS_REGION` | `IN` | Region code used by the Google Trends provider. |
| `DATABASE_URL` | `sqlite:///./trend_to_content.db` | SQLite by default; swappable for Postgres/MySQL later. |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | Allowed CORS origin. |

**frontend/.env**

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend base URL. |

No API keys are ever hardcoded anywhere in the codebase — everything above is read from the
environment at runtime.

---

## 4. Running it

Two terminals:

```bash
# Terminal 1 — backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

```bash
# Terminal 2 — frontend
cd frontend
npm run dev
```

Open **http://localhost:5173**. Health check: `GET http://localhost:8000/api/health`.

---

## 5. The demo flow

This is the flow the app is built to make effortless, end to end:

1. **Create a brand** on the onboarding screen (use the "Use an example brand" shortcut to
   instantly fill in a skincare brand called GlowSkin — India, 18–30 female audience,
   Instagram + YouTube).
2. **Dashboard** loads, auto-scoring the top trends for that brand and surfacing the best
   opportunities and rising trends.
3. Go to **Trend Discovery**, see the trending word/phrase cards — including **"Demure."**
4. Click into it → **Trend Detail** page runs the analysis automatically:
   - what the trend means, why it's trending, how people use it, who's driving it
   - **Brand Relevance Score** (radial gauge) with a Brand fit / Audience fit / Content
     potential / Momentum breakdown and a plain-language explanation
5. Below that, **4 content opportunities** are generated (Reel, Carousel, Short Video, Static
   Post — different angles: humorous+educational, educational, relatable, product-focused).
6. Pick the Instagram Reel → **Generate Content** → get a full package: hook, script, caption,
   CTA, hashtags, visual direction. Edit any field inline, **Regenerate**, or **Copy all**.
7. **Add to calendar** → jump to the **Content Calendar** page and see it queued with a
   suggested date/time and an urgency label.

Every step works with zero configuration. With `ANTHROPIC_API_KEY` set, steps 4–6 are answered
by the model instead of the template fallback — same UI, same shapes, better copy.

---

## 6. How the trend detection layer works

Trend data comes from a small provider interface (`services/trend_providers/base.py`):

```python
class TrendProvider(ABC):
    def get_trending(self, limit: int = 12) -> List[TrendData]: ...
```

Three implementations exist today:

- **`DemoTrendProvider`** (default, `TREND_PROVIDER=demo`) — a curated set of 12 realistic
  trend entries (Demure, Clean Girl Aesthetic, Monsoon Skincare, De-influencing, Coquette, etc.),
  each with a category, status, momentum score, source label, and a short **factual** summary.
  Zero network calls, zero credentials, always available — this is what powers the hackathon
  demo.
- **`GoogleTrendsProvider`** (`TREND_PROVIDER=google`) — uses the free/unofficial `pytrends`
  client against Google Trends' daily trending searches for a region.
- **`RedditProvider`** (`TREND_PROVIDER=reddit`) — pulls today's top post titles from a few
  public subreddits via Reddit's unauthenticated `.json` endpoints.

Both live providers are wrapped in `FallbackTrendProvider`, which catches any failure (rate
limit, network error, schema change) and transparently falls back to the demo dataset, so a
flaky free API can never break a live demo — the trend card's `source` field just gets a
"fallback, live source unavailable" note appended so it's honest about what happened.

`trend_sync.py` upserts whatever the active provider returns into the `trends` SQLite table by
name, so trend IDs stay stable across requests within a session (needed for the
`TrendAnalysis` / `ContentOpportunity` foreign keys).

## 7. Swapping in live Google Trends data

1. `pip install pytrends`
2. In `backend/.env`, set `TREND_PROVIDER=google` and optionally `TRENDS_REGION` (e.g. `US`,
   `GB`, `IN`).
3. Restart the backend. That's it — no other code changes. `GoogleTrendsProvider` already
   implements the same `TrendData` shape as the demo provider, and `FallbackTrendProvider`
   keeps the app safe if the live call fails.

To add a different source entirely (a paid trends API, an internal social-listening feed,
TikTok's Creative Center, etc.), implement `TrendProvider.get_trending()` in a new file under
`trend_providers/`, add it to the `_REGISTRY` dict in `trend_providers/__init__.py`, and point
`TREND_PROVIDER` at its key.

---

## 8. How scoring works (and why it isn't just an LLM guess)

`services/scoring.py` computes four sub-scores and an overall Opportunity Score with an
explicit, documented weighted formula:

```
overall = 0.35 × brand_relevance
        + 0.20 × audience_relevance
        + 0.25 × content_potential
        + 0.20 × trend_momentum
```

- **brand_relevance** — a category↔industry affinity table (e.g. "Beauty / Lifestyle" trends
  score high for a skincare brand) plus a small bonus for literal keyword overlap with the
  brand's product/description text.
- **audience_relevance** — boosts trends that skew toward the audience language the brand
  entered (age/student/Gen Z cues) and checks platform fit (short-form-video trends need
  short-form-video platforms).
- **content_potential** — higher for visually-demonstrable categories (beauty, fashion, food,
  fitness) and brands with multiple products to show.
- **trend_momentum** — the provider's own momentum figure, passed through unchanged.

These numbers are **always** computed this way — never sampled from the LLM — so the score is
reproducible and explainable. When an API key is configured, the LLM is used only for the
*qualitative* interpretation (meaning, why it's trending, brand applications, risks) and to
write a natural-language explanation grounded in the numbers it's given, not to invent the
numbers themselves. Without a key, `scoring.py` also generates a template explanation from the
same sub-scores, so the "why this score" text is never empty.

---

## 9. AI prompts

All prompts live in `services/llm_service.py`, one function per stage:

1. **Trend understanding + brand-trend relevance analysis** (`analyze_trend`) — combined into
   one call: meaning, why it's trending, usage patterns, relevant audience, brand applications,
   risks, suitability, and a score explanation. Returns strict JSON.
2. **Content idea generation** (`generate_content_opportunities`) — 4 distinct opportunities
   (varying platform/format/angle) as a JSON array.
3. **Full content generation** (`generate_full_content`) — hook, main content/script, caption,
   CTA, hashtags, visual direction, optional video script, as JSON.

Every function has a matching deterministic fallback (`_fallback_analysis`,
`_fallback_opportunities`, `_fallback_full_content`) used automatically when no API key is set
or a call fails, so the UI never has to special-case "AI unavailable." Every returned object
carries an `ai_generated: true/false` flag so the frontend can label which mode produced it.

Prompts explicitly instruct the model not to invent factual claims about the trend itself (that
data comes from the TrendProvider), not to fabricate specific product claims, and not to
promise engagement outcomes — matching the product's "recommendation, not guarantee"
positioning for timing and results throughout the calendar and scoring UI.

---

## 10. Notes / honesty about limits

- No paid APIs are used anywhere.
- The Google Trends and Reddit providers are both best-effort, unofficial/free sources and can
  be rate-limited or change shape — that's exactly why they're wrapped in automatic fallback
  rather than being load-bearing for the demo.
- Suggested publishing times in the calendar are explicitly labeled as AI-generated
  recommendations based on trend urgency and simple platform defaults, not a claim of
  statistically optimal timing.
