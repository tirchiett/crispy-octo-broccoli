import os
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from .scraper import scrape_query, BRANDS

scheduler = AsyncIOScheduler()

async def run_all_brands():
    tasks = []
    for b in BRANDS:
        tasks.append(asyncio.create_task(scrape_query(b)))
    await asyncio.gather(*tasks)

def start_scheduler(interval_minutes: int = 30):
    scheduler.add_job(lambda: asyncio.create_task(run_all_brands()), 'interval', minutes=interval_minutes, id='scrape_job', replace_existing=True)
    scheduler.start()

def stop_scheduler():
    scheduler.remove_all_jobs()
    scheduler.shutdown(wait=False)

def is_running():
    return scheduler.get_jobs() != []
