import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routers import analysis, financial, market, news, search, stock
from services.stock_data import get_stock_list

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _preload_one(market: str, retries: int = 5, delay: int = 15):
    """Try to load a stock list with retries."""
    import time
    for attempt in range(1, retries + 1):
        df = get_stock_list(market)
        if not df.empty:
            logger.info("Background: %s stock list loaded (%d stocks)", market.upper(), len(df))
            return
        logger.warning("Background: %s stock list attempt %d/%d failed, retrying in %ds...",
                        market.upper(), attempt, retries, delay)
        time.sleep(delay)
    logger.error("Background: %s stock list failed after %d attempts", market.upper(), retries)


def _preload_stock_lists():
    """Preload stock lists in a background thread so the server starts immediately."""
    _preload_one("a")
    _preload_one("hk")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start the server immediately; preload stock lists in background."""
    t = threading.Thread(target=_preload_stock_lists, daemon=True)
    t.start()
    logger.info("Server started. Stock lists loading in background...")
    yield


app = FastAPI(
    title="Quantify - Stock Analysis Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers -- all under /api prefix
app.include_router(search.router, prefix="/api")
app.include_router(stock.router, prefix="/api")
app.include_router(financial.router, prefix="/api")
app.include_router(news.router, prefix="/api")
app.include_router(market.router, prefix="/api")

app.include_router(analysis.router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Simple health-check endpoint."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=settings.api_port)
