from datetime import UTC, datetime, timedelta

import httpx
from dateutil import parser as date_parser

from app.models.schemas import Bottleneck, ContentKind, SourceItem, TopicCategory

NEWSAPI_URL = "https://newsapi.org/v2/everything"


async def fetch_newsapi_items(*, api_key: str, bottlenecks: list[Bottleneck], limit_per_bottleneck: int = 4) -> list[SourceItem]:
    if not api_key:
        return []
    window_start = datetime.now(UTC) - timedelta(days=7)
    all_items: list[SourceItem] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for bottleneck in bottlenecks:
            if not bottleneck.is_active:
                continue
            seen_urls: set[str] = set()
            for query in _build_newsapi_queries(bottleneck=bottleneck):
                if len(seen_urls) >= limit_per_bottleneck:
                    break
                params = {
                    "q": query,
                    "sortBy": "publishedAt",
                    "pageSize": limit_per_bottleneck,
                    "from": window_start.date().isoformat(),
                }
                response = await client.get(NEWSAPI_URL, params=params, headers={"X-Api-Key": api_key})
                if response.status_code >= 400:
                    continue
                payload = response.json()
                for article in payload.get("articles", []):
                    title = (article.get("title") or "").strip()
                    link = article.get("url")
                    if not title or not link or link in seen_urls:
                        continue
                    seen_urls.add(link)
                    all_items.append(
                        SourceItem(
                            title=title,
                            summary=(article.get("description") or article.get("content") or "").strip(),
                            url=link,
                            source="NewsAPI",
                            topic=bottleneck.category,
                            kind=ContentKind.news,
                            published_at=_safe_parse_datetime(article.get("publishedAt")),
                            bottleneck_id=bottleneck.id,
                        )
                    )
                    if len(seen_urls) >= limit_per_bottleneck:
                        break
    return all_items


def _build_newsapi_queries(*, bottleneck: Bottleneck) -> list[str]:
    clean_keywords = [keyword.strip() for keyword in bottleneck.search_keywords if keyword.strip()]
    if not clean_keywords:
        return []

    queries: list[str] = []
    top_keywords = clean_keywords[:4]

    # Query estricta para mayor precision.
    queries.append(" OR ".join(f'"{keyword}"' for keyword in top_keywords[:3]))

    # Query amplia para mejorar recall cuando la estricta no devuelve resultados.
    queries.append(" OR ".join(top_keywords[:3]))

    # Query contextual por categoria para capturar señales de mercado.
    context_terms = _context_terms_for_category(category=bottleneck.category)
    if context_terms:
        keyword_clause = " OR ".join(f'"{keyword}"' for keyword in top_keywords[:2])
        context_clause = " OR ".join(f'"{term}"' for term in context_terms)
        queries.append(
            f"({keyword_clause}) AND ({context_clause})"
        )

    unique_queries: list[str] = []
    for query in queries:
        if query not in unique_queries:
            unique_queries.append(query)
    return unique_queries


def _context_terms_for_category(*, category: TopicCategory) -> list[str]:
    if category == TopicCategory.regulatory:
        return ["regulation", "compliance", "policy", "superintendencia", "dian"]
    if category == TopicCategory.fintech:
        return ["payments", "wallet", "cross-border", "stablecoin"]
    return ["fraud", "security", "infrastructure", "ai"]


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

