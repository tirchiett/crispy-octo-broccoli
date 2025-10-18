from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
import logging

from .db import init_db, async_session
from .models import Listing
from sqlmodel import select
from . import scraper
import asyncio
from typing import Optional, List
from sqlalchemy import and_
from . import scheduler as my_scheduler
from . import vinted_client

# Logging di base
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# CORS: permette al frontend di chiamare l'API. Modifica allow_origins per restringere l'accesso.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files from frontend_static directory (mounted into container at /app/static)
app.mount("/static", StaticFiles(directory="/app/static"), name="static")

@app.get("/")
async def root():
    return RedirectResponse(url='/static/index.html')

@app.on_event("startup")
async def on_startup():
    await init_db()
    # start scheduler with interval from env or default 30
    import os
    interval = int(os.getenv('SCRAPE_INTERVAL_MINUTES', '30'))
    my_scheduler.start_scheduler(interval_minutes=interval)
    logger.info(f"Scheduler started with interval {interval} minutes")

@app.on_event("shutdown")
async def on_shutdown():
    try:
        my_scheduler.stop_scheduler()
    except Exception:
        pass

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/scrape")
async def trigger_scrape(q: str = "nike"):
    # fire and forget background scrape
    loop = asyncio.get_event_loop()
    loop.create_task(scraper.scrape_query(q))
    return {"started": True, "query": q}

@app.post("/vinted_search")
async def vinted_search(q: str = "nike", limit: int = 20):
    # cerca tramite client (API pubbliche se disponibili, altrimenti fallback a Playwright)
    res = await vinted_client.search_and_save(q, limit=limit)
    return res

@app.post("/scrape_all")
async def trigger_scrape_all():
    loop = asyncio.get_event_loop()
    loop.create_task(my_scheduler.run_all_brands())
    return {"started": True}

@app.post("/scheduler/start")
async def start_scheduler(minutes: int = 30):
    my_scheduler.start_scheduler(interval_minutes=minutes)
    return {"started": True, "minutes": minutes}

@app.post("/scheduler/stop")
async def stop_scheduler():
    my_scheduler.stop_scheduler()
    return {"stopped": True}

@app.get("/scheduler/status")
async def scheduler_status():
    return {"running": my_scheduler.is_running()}

@app.get("/brands")
async def get_brands():
    # Default initial brands; can be extended later or stored in DB
    return ["Nike", "Adidas", "Zara", "H&M", "Gucci"]

@app.get("/listings")
async def get_listings(
    q: Optional[str] = None,
    brand: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    size: Optional[str] = None,
    condition: Optional[str] = None,
    limit: int = 50,
):
    async with async_session() as session:
        stmt = select(Listing)
        filters = []
        if q:
            filters.append(Listing.title.ilike(f"%{q}%"))
        if brand:
            filters.append(Listing.brand.ilike(f"%{brand}%"))
        if size:
            filters.append(Listing.size.ilike(f"%{size}%"))
        if condition:
            filters.append(Listing.condition.ilike(f"%{condition}%"))
        if price_min is not None:
            filters.append(Listing.price >= price_min)
        if price_max is not None:
            filters.append(Listing.price <= price_max)
        if filters:
            stmt = stmt.where(and_(*filters))
        stmt = stmt.order_by(Listing.created_at.desc()).limit(limit)
        res = await session.execute(stmt)
        items = res.scalars().all()
        return items
