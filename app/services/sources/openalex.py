from datetime import UTC, datetime, timedelta

import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem

OPENALEX_WORKS_URL = "https://api.openalex.org/works"


async def fetch_openalex_items(*, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 4) -> list[SourceItem]:
    window_start = datetime.now(UTC) - timedelta(days=30)
    items: list[SourceItem] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for bottleneck in bottlenecks:
            if not bottleneck.is_active:
                continue

            query = " OR ".join(bottleneck.search_keywords[:3]).strip()
            if not query:
                continue

            params = {
                "search": query,
                "per-page": limit_per_bottleneck,
                "sort": "publication_date:desc",
                "filter": f"from_publication_date:{window_start.date().isoformat()}",
            }
            try:
                response = await client.get(OPENALEX_WORKS_URL, params=params)
            except httpx.HTTPError:
                continue
            if response.status_code >= 400:
                continue

            payload = response.json()
            for record in payload.get("results", []):
                title = (record.get("title") or "").strip()
                link = record.get("id")
                if not title or not link:
                    continue
                published = _safe_parse_datetime(record.get("publication_date"))
                if published and published < window_start:
                    continue
                items.append(
                    SourceItem(
                        title=title,
                        summary=(record.get("abstract") or "").strip(),
                        url=link,
                        source="OpenAlex",
                        topic=bottleneck.category,
                        kind=ContentKind.paper,
                        published_at=published,
                        authors=_extract_authors(record=record),
                        bottleneck_id=bottleneck.id,
                    )
                )
    return items


def _extract_authors(*, record: dict) -> list[str]:
    authorships = record.get("authorships", [])
    names: list[str] = []
    for authorship in authorships:
        author = authorship.get("author", {})
        name = (author.get("display_name") or "").strip()
        if name:
            names.append(name)
    return names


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
