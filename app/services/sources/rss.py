from datetime import UTC, datetime, timedelta
from urllib.parse import quote_plus

import feedparser
import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem


async def fetch_rss_items(*, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 4) -> list[SourceItem]:
    window_start = datetime.now(UTC) - timedelta(days=3)
    items: list[SourceItem] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for bottleneck in bottlenecks:
            if not bottleneck.is_active:
                continue
            query = " OR ".join(bottleneck.search_keywords[:4])
            rss_url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"
            response = await client.get(rss_url)
            if response.status_code >= 400:
                continue
            feed = feedparser.parse(response.text)
            for entry in feed.entries[:limit_per_bottleneck]:
                title = (entry.get("title") or "").strip()
                link = entry.get("link")
                if not title or not link:
                    continue
                published = _safe_parse_datetime(entry.get("published"))
                if published and published < window_start:
                    continue
                items.append(
                    SourceItem(
                        title=title,
                        summary=(entry.get("summary") or "").strip(),
                        url=link,
                        source="Google News RSS",
                        topic=bottleneck.category,
                        kind=ContentKind.news,
                        published_at=published,
                        bottleneck_id=bottleneck.id,
                    )
                )
    return items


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

