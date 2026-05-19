import asyncio
import random
from datetime import UTC, datetime, timedelta

import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
MAX_RETRIES = 3
BASE_BACKOFF_SECONDS = 1.5


async def fetch_semantic_scholar_items(*, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 6) -> list[SourceItem]:
    window_start = datetime.now(UTC) - timedelta(days=7)
    items: list[SourceItem] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for bottleneck in bottlenecks:
            if not bottleneck.is_active:
                continue
            query = " OR ".join(bottleneck.search_keywords[:4])
            params = {
                "query": query,
                "limit": limit_per_bottleneck,
                "fields": "title,abstract,url,publicationDate,authors",
                "sort": "publicationDate:desc",
            }
            response = await _get_with_backoff(client=client, params=params)
            if response is None:
                continue
            if response.status_code >= 400:
                continue
            payload = response.json()
            records = payload.get("data", [])
            for record in records:
                title = (record.get("title") or "").strip()
                link = record.get("url")
                if not title or not link:
                    continue
                published = _safe_parse_datetime(record.get("publicationDate"))
                if published and published < window_start:
                    continue
                item = SourceItem(
                    title=title,
                    summary=(record.get("abstract") or "").strip(),
                    url=link,
                    source="Semantic Scholar",
                    topic=bottleneck.category,
                    kind=ContentKind.paper,
                    published_at=published,
                    authors=[author.get("name", "") for author in record.get("authors", []) if author.get("name")],
                    bottleneck_id=bottleneck.id,
                )
                items.append(item)
    return items


async def _get_with_backoff(*, client: httpx.AsyncClient, params: dict) -> httpx.Response | None:
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await client.get(SEMANTIC_SCHOLAR_URL, params=params)
        except httpx.HTTPError:
            response = None

        if response is None:
            if attempt == MAX_RETRIES:
                return None
            await asyncio.sleep(_compute_backoff_seconds(attempt=attempt, retry_after_header=None))
            continue

        if response.status_code != 429:
            return response

        if attempt == MAX_RETRIES:
            return response
        await asyncio.sleep(
            _compute_backoff_seconds(
                attempt=attempt,
                retry_after_header=response.headers.get("Retry-After"),
            )
        )
    return None


def _compute_backoff_seconds(*, attempt: int, retry_after_header: str | None) -> float:
    if retry_after_header:
        try:
            retry_after_seconds = float(retry_after_header)
            return max(retry_after_seconds, 0.5)
        except ValueError:
            pass
    exponential_delay = BASE_BACKOFF_SECONDS * (2**attempt)
    jitter = random.uniform(0, 0.75)
    return min(exponential_delay + jitter, 20.0)


def _safe_parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = date_parser.parse(value)
    except (ValueError, TypeError):
        return None
    if not parsed.tzinfo:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)

