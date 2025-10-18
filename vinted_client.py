import asyncio
import httpx
from typing import List, Optional
from .db import async_session
from .models import Listing
from sqlmodel import select
from . import scraper
import urllib.parse
import logging
import asyncstdlib

logger = logging.getLogger(__name__)

# Prova vari endpoint noti/pubblici per ricerche Vinted; gli endpoint possono cambiare.
CANDIDATE_ENDPOINTS = [
    "https://www.vinted.it/api/v2/items?search_text={q}",
    "https://www.vinted.it/api/v2/search?search_text={q}",
    "https://www.vinted.it/catalog?search_text={q}&format=json",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}

async def try_api_search(query: str, limit: int = 20) -> Optional[List[dict]]:
    """Prova i candidate endpoint e ritorna lista di item dict se trova dati JSON utili.
       Implementa retry/backoff semplice.
    """
    async with httpx.AsyncClient(timeout=10, headers=HEADERS) as client:
        for ep in CANDIDATE_ENDPOINTS:
            url = ep.format(q=urllib.parse.quote_plus(query))
            attempt = 0
            while attempt < 3:
                try:
                    r = await client.get(url)
                    if r.status_code != 200:
                        attempt += 1
                        await asyncio.sleep(1 * attempt)
                        continue
                    data = r.json()
                    items = None
                    if isinstance(data, dict):
                        if 'items' in data:
                            items = data.get('items')
                        elif 'data' in data and isinstance(data['data'], dict) and 'items' in data['data']:
                            items = data['data']['items']
                        elif 'offers' in data:
                            items = data.get('offers')
                    elif isinstance(data, list):
                        items = data
                    if items:
                        normalized = []
                        for it in items[:limit]:
                            title = it.get('title') or it.get('name') or it.get('description') or ''
                            price = None
                            currency = None
                            try:
                                price_info = it.get('price') or it.get('price_cents') or it.get('price_prefix')
                                if isinstance(price_info, dict):
                                    price = float(price_info.get('amount') or price_info.get('value') or price_info.get('cent_amount') or 0)
                                    currency = price_info.get('currency')
                                elif isinstance(price_info, (int, float)):
                                    price = float(price_info)
                            except Exception:
                                price = None
                            url_field = it.get('url') or it.get('permalink') or None
                            if url_field and url_field.startswith('/'):
                                url_field = 'https://www.vinted.it' + url_field
                            image = None
                            if 'photo' in it:
                                image = it.get('photo')
                            elif 'photos' in it and isinstance(it.get('photos'), list) and len(it.get('photos'))>0:
                                p = it.get('photos')[0]
                                if isinstance(p, dict):
                                    image = p.get('url') or p.get('full') or p.get('thumb')
                                else:
                                    image = str(p)
                            elif it.get('thumb'):
                                image = it.get('thumb')

                            normalized.append({
                                'title': title,
                                'price': price,
                                'currency': currency,
                                'url': url_field,
                                'image_url': image,
                                'raw': it,
                            })
                        return normalized
                    else:
                        break
                except Exception as e:
                    logger.exception('API fetch error')
                    attempt += 1
                    await asyncio.sleep(1 * attempt)
                    continue
    return None

async def search_and_save(query: str, limit: int = 20):
    """Cerca usando API pubbliche se possibile; altrimenti ricade sullo scraper Playwright.
    Salva o aggiorna le inserzioni trovate nel DB.
    Ritorna la lista degli oggetti Listing salvati.
    """
    items = await try_api_search(query, limit=limit)
    if items is None:
        # fallback al scraper che usa Playwright
        return await scraper.scrape_query(query, limit=limit)

    saved = []
    async with async_session() as session:
        for it in items:
            try:
                link = it.get('url') or it.get('raw', {}).get('url')
                if not link:
                    # se manca l'url, skip
                    continue
                # check existing by source_id
                stmt = select(Listing).where(Listing.source_id == link)
                res = await session.execute(stmt)
                existing = res.scalars().first()
                if existing:
                    existing.title = it.get('title')
                    existing.price = it.get('price')
                    existing.currency = it.get('currency')
                    existing.image_url = it.get('image_url')
                    await session.commit()
                    saved.append(existing)
                else:
                    listing = Listing(
                        source_id=link,
                        title=it.get('title'),
                        price=it.get('price'),
                        currency=it.get('currency'),
                        url=link,
                        image_url=it.get('image_url')
                    )
                    session.add(listing)
                    await session.commit()
                    await session.refresh(listing)
                    saved.append(listing)
            except Exception:
                logger.exception('Save error')
                continue
    return saved
