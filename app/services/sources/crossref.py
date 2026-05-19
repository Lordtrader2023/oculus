import re
from datetime import UTC, datetime, timedelta

import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem

CROSSREF_WORKS_URL = "https://api.crossref.org/works"


async def fetch_crossref_items(*, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 4) -> list[SourceItem]:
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
                "query": query,
                "rows": limit_per_bottleneck,
                "sort": "published",
                "order": "desc",
                "filter": f"from-pub-date:{window_start.date().isoformat()}",
                "select": "DOI,title,abstract,URL,author,published,published-online,created",
            }
            headers = {"User-Agent": "OculusResearchBot/1.0 (mailto:team@miwa.app)"}
            try:
                response = await client.get(CROSSREF_WORKS_URL, params=params, headers=headers)
            except httpx.HTTPError:
                continue
            if response.status_code >= 400:
                continue

            payload = response.json()
            message = payload.get("message", {})
            records = message.get("items", [])
            for record in records:
                title = _extract_title(record=record)
                link = _extract_link(record=record)
                if not title or not link:
                    continue

                published = _extract_published_datetime(record=record)
                if published and published < window_start:
                    continue

                items.append(
                    SourceItem(
                        title=title,
                        summary=_clean_text(record.get("abstract")),
                        url=link,
                        source="Crossref",
                        topic=bottleneck.category,
                        kind=ContentKind.paper,
                        published_at=published,
                        authors=_extract_authors(record=record),
                        bottleneck_id=bottleneck.id,
                    )
                )
    return items


def _extract_title(*, record: dict) -> str:
    title_list = record.get("title", [])
    if not isinstance(title_list, list) or not title_list:
        return ""
    return _clean_text(title_list[0])


def _extract_link(*, record: dict) -> str:
    url = (record.get("URL") or "").strip()
    if url:
        return url
    doi = (record.get("DOI") or "").strip()
    if doi:
        return f"https://doi.org/{doi}"
    return ""


def _extract_authors(*, record: dict) -> list[str]:
    raw_authors = record.get("author", [])
    if not isinstance(raw_authors, list):
        return []
    names: list[str] = []
    for author in raw_authors:
        if not isinstance(author, dict):
            continue
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        full_name = " ".join(part for part in [given, family] if part).strip()
        if full_name:
            names.append(full_name)
    return names


def _extract_published_datetime(*, record: dict) -> datetime | None:
    for key in ["published-online", "published", "created"]:
        raw_value = record.get(key)
        parsed = _parse_crossref_date(raw_value)
        if parsed:
            return parsed
    return None


def _parse_crossref_date(raw_value: dict | None) -> datetime | None:
    if not isinstance(raw_value, dict):
        return None
    date_parts = raw_value.get("date-parts", [])
    if not isinstance(date_parts, list) or not date_parts:
        return None
    first = date_parts[0]
    if not isinstance(first, list) or not first:
        return None
    year = first[0] if len(first) > 0 else 1970
    month = first[1] if len(first) > 1 else 1
    day = first[2] if len(first) > 2 else 1
    iso_value = f"{year:04d}-{month:02d}-{day:02d}"
    return _safe_parse_datetime(iso_value)


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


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
