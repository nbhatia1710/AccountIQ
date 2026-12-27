from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
from app.routes import accounts, analytics, campaigns, pages, profiles, research


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AccountIQ",
    description="AI-Powered CPG Account Intelligence & Sales Enablement Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(pages.router)
app.include_router(accounts.router)
app.include_router(profiles.router)
app.include_router(research.router)
app.include_router(campaigns.router)
app.include_router(analytics.router)
