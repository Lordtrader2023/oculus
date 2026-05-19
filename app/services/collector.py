import asyncio
import re
from collections.abc import Iterable
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.schemas import CollectionResult, SourceItem
from app.services.bottlenecks_store import list_bottlenecks
from app.services.sources import (
    fetch_arxiv_items,
    fetch_crossref_items,
    fetch_newsapi_items,
    fetch_openalex_items,
    fetch_rss_items,
    fetch_semantic_scholar_items,
)


async def collect_daily_items(*, settings: Settings, session: AsyncSession) -> CollectionResult:
    active_bottlenecks = await list_bottlenecks(session, active_only=True)
    if not active_bottlenecks:
        return CollectionResult(items=[], total_fetched=0, total_unique=0)

    tasks = [
        fetch_arxiv_items(bottlenecks=active_bottlenecks),
        fetch_semantic_scholar_items(bottlenecks=active_bottlenecks),
        fetch_crossref_items(bottlenecks=active_bottlenecks),
        fetch_openalex_items(bottlenecks=active_bottlenecks),
        fetch_newsapi_items(api_key=settings.newsapi_key, bottlenecks=active_bottlenecks),
        fetch_rss_items(bottlenecks=active_bottlenecks),
    ]
    raw_results = await asyncio.gather(*tasks, return_exceptions=True)
    fetched_items: list[SourceItem] = []
    for result in raw_results:
        if isinstance(result, Exception):
            continue
        fetched_items.extend(result)
    unique_items = deduplicate_items(items=fetched_items)
    return CollectionResult(items=unique_items, total_fetched=len(fetched_items), total_unique=len(unique_items))


def deduplicate_items(*, items: Iterable[SourceItem]) -> list[SourceItem]:
    seen: set[str] = set()
    unique: list[SourceItem] = []
    for item in items:
        fingerprint = _build_fingerprint(item=item)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        unique.append(item)
    return unique


def _build_fingerprint(*, item: SourceItem) -> str:
    normalized_title = re.sub(r"\W+", "", item.title.lower())
    parsed = urlparse(str(item.url))
    canonical_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".lower().rstrip("/")
    normalized_url = re.sub(r"\W+", "", canonical_url)
    return f"{normalized_title}:{normalized_url}"

