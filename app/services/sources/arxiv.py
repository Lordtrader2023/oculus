from datetime import UTC, datetime, timedelta

import feedparser
import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem, TopicCategory

ARXIV_API_URL = "https://export.arxiv.org/api/query"
TOPIC_DEFAULT_CATEGORIES: dict[TopicCategory, list[str]] = {
    TopicCategory.technology: ["cs.AI", "cs.CR", "cs.DC"],
    TopicCategory.regulatory: ["econ.GN", "q-fin.RM"],
    TopicCategory.fintech: ["q-fin.TR", "q-fin.GN"],
}


async def fetch_arxiv_items(*, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 8) -> list[SourceItem]:
    window_start = datetime.now(UTC) - timedelta(days=1)
    items: list[SourceItem] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for bottleneck in bottlenecks:
            if not bottleneck.is_active:
                continue
            query = _build_query(bottleneck=bottleneck)
            params = {
                "search_query": query,
                "start": 0,
                "max_results": limit_per_bottleneck,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            response = await client.get(ARXIV_API_URL, params=params)
            if response.status_code >= 400:
                continue
            feed = feedparser.parse(response.text)
            for entry in feed.entries:
                published = _safe_parse_datetime(entry.get("published"))
                if published and published < window_start:
                    continue
                title = (entry.get("title") or "").replace("\n", " ").strip()
                summary = (entry.get("summary") or "").replace("\n", " ").strip()
                link = entry.get("link")
                if not title or not link:
                    continue
                items.append(
                    SourceItem(
                        title=title,
                        summary=summary,
                        url=link,
                        source="arXiv",
                        topic=bottleneck.category,
                        kind=ContentKind.paper,
                        published_at=published,
                        authors=[author.get("name", "") for author in entry.get("authors", []) if author.get("name")],
                        bottleneck_id=bottleneck.id,
                    )
                )
    return items


def _build_query(*, bottleneck: Bottleneck) -> str:
    categories = bottleneck.arxiv_categories or TOPIC_DEFAULT_CATEGORIES.get(bottleneck.category, ["cs.AI"])
    category_clause = " OR ".join(f"cat:{value}" for value in categories[:3])
    keyword_clause = " OR ".join(f'all:"{value}"' for value in bottleneck.search_keywords[:2])
    if category_clause and keyword_clause:
        return f"({category_clause}) AND ({keyword_clause})"
    if category_clause:
        return category_clause
    if keyword_clause:
        return keyword_clause
    return "cat:cs.AI"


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

