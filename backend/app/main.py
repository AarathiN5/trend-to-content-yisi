import os

from dotenv import load_dotenv

load_dotenv()  # must run before any module reads env vars at import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .database import Base, engine
from .routers import analysis, brands, calendar, content, dashboard, trends

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Yisi API",
    description="Turns emerging trends into brand-specific content opportunities.",
    version="1.0.0",
)

_frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[_frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(brands.router)
app.include_router(trends.router)
app.include_router(analysis.router)
app.include_router(content.router)
app.include_router(calendar.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health():
    from .services import llm_service
    return {
        "status": "ok",
        "llm_available": llm_service.llm_available(),
        "trend_provider": os.getenv("TREND_PROVIDER", "demo"),
    }
