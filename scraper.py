import os
import asyncio
import io
import logging
from playwright.async_api import async_playwright
from sqlmodel import select
from .db import async_session
from .models import Listing
from PIL import Image
import imagehash
import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SEARCH_URL_TEMPLATE = "https://www.vinted.it/vetements?search_text={query}"
BRANDS = ["Nike", "Adidas", "Zara", "H&M", "Gucci"]

# Limite di concorrenza per i browser (default 2)
MAX_CONCURRENCY = int(os.getenv('SCRAPE_MAX_CONCURRENCY', '2'))
semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

async def fetch_image_hash(url: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content)).convert('RGB')
            h = imagehash.phash(img)
            return str(h)
    except Exception:
        return ""

async def detect_brand(title: str) -> str:
    if not title:
        return ""
    for b in BRANDS:
        if b.lower() in title.lower():
            return b
    return ""

async def scrape_query(query: str, limit: int = 20):
    results = []
    async with semaphore:
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=True)
                page = await browser.new_page()
                url = SEARCH_URL_TEMPLATE.format(query=query)
                await page.goto(url)
                await page.wait_for_timeout(2000)
                items = await page.query_selector_all('div.feed-grid__item')
                for it in items[:limit]:
                    try:
                        title = await it.query_selector_eval('a.item__title', 'el => el.innerText')
                        link = await it.query_selector_eval('a.item__link', 'el => el.href')
                        price_text = await it.query_selector_eval('span[itemprop="price"]', 'el => el.innerText')
                        price = None
                        try:
                            price = float(''.join(c for c in price_text if (c.isdigit() or c=='.' or c==',' )).replace(',','.'))
                        except Exception:
                            price = None
                        image_el = await it.query_selector('img')
                        image_url = None
                        if image_el:
                            image_url = await image_el.get_attribute('src')
                        brand = await detect_brand(title)
                        image_hash = await fetch_image_hash(image_url) if image_url else ""

                        async with async_session() as session:
                            stmt = select(Listing).where(Listing.source_id == link)
                            res = await session.execute(stmt)
                            existing = res.scalars().first()
                            if existing:
                                existing.title = title
                                existing.price = price
                                existing.image_url = image_url
                                existing.image_hash = image_hash
                                existing.brand = brand
                                await session.commit()
                                results.append(existing)
                            else:
                                listing = Listing(
                                    source_id=link,
                                    title=title,
                                    price=price,
                                    url=link,
                                    image_url=image_url,
                                    brand=brand,
                                    image_hash=image_hash,
                                )
                                session.add(listing)
                                await session.commit()
                                await session.refresh(listing)
                                results.append(listing)
                    except Exception as e:
                        logger.exception('Item parse error')
                        continue
                await browser.close()
        except Exception as e:
            logger.exception('Scrape error')
    return results
