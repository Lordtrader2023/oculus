from datetime import datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl


class TopicCategory(str, Enum):
    technology = "technology"
    regulatory = "regulatory"
    fintech = "fintech"


class ContentKind(str, Enum):
    paper = "paper"
    news = "news"


# ---------------------------------------------------------------------------
# Bottleneck management — temas dinámicos que Oculus rastrea
# ---------------------------------------------------------------------------

class Bottleneck(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    name: str = Field(min_length=2, description="Nombre corto del cuello de botella")
    description: str = Field(default="", description="Contexto para que GPT entienda qué buscar")
    category: TopicCategory = TopicCategory.technology
    search_keywords: list[str] = Field(min_length=1, description="Keywords para buscar en fuentes")
    arxiv_categories: list[str] = Field(default_factory=list, description="Categorías arXiv opcionales, ej: cs.AI")
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BottleneckCreate(BaseModel):
    name: str = Field(min_length=2)
    description: str = Field(default="")
    category: TopicCategory = TopicCategory.technology
    search_keywords: list[str] = Field(min_length=1)
    arxiv_categories: list[str] = Field(default_factory=list)


class BottleneckUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: TopicCategory | None = None
    search_keywords: list[str] | None = None
    arxiv_categories: list[str] | None = None
    is_active: bool | None = None


# ---------------------------------------------------------------------------
# Source items & collection
# ---------------------------------------------------------------------------

class SourceItem(BaseModel):
    title: str = Field(min_length=3)
    summary: str = Field(default="")
    url: HttpUrl
    source: str
    topic: TopicCategory
    kind: ContentKind
    published_at: datetime | None = None
    authors: list[str] = Field(default_factory=list)
    bottleneck_id: str | None = Field(default=None, description="Cuello de botella que disparó este resultado")


class CollectionResult(BaseModel):
    items: list[SourceItem]
    total_fetched: int
    total_unique: int


class ReportEntry(BaseModel):
    rank: int = Field(ge=1)
    title: str
    category: TopicCategory
    summary: str
    key_impact: str
    source: str
    url: HttpUrl


class StrategicInsight(BaseModel):
    title: str
    why_it_matters: str
    relevance_to: list[str] = Field(default_factory=list)
    opportunity: str
    risk: str
    recommended_action: str
    priority: str = Field(default="medium")


class BottleneckRow(BaseModel):
    bottleneck: str
    category: str
    affected_business: list[str] = Field(default_factory=list)
    evidence: str
    impact: str
    urgency: str = Field(default="medium")
    recommended_response: str


class BusinessFocusSection(BaseModel):
    opportunities: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    strategic_questions: list[str] = Field(default_factory=list)
    product_or_infrastructure_ideas: list[str] = Field(default_factory=list)
    growth_or_product_ideas: list[str] = Field(default_factory=list)


class TechnologyWatchItem(BaseModel):
    topic: str
    signal: str
    why_track_it: str
    possible_application: str


class RegulatoryWatchItem(BaseModel):
    jurisdiction: str
    topic: str
    signal: str
    business_implication: str


class DailyReport(BaseModel):
    generated_at: datetime
    date_label: str
    executive_summary: str
    entries: list[ReportEntry]
    cross_connections: list[str] = Field(default_factory=list)
    top_insights: list[StrategicInsight] = Field(default_factory=list)
    bottlenecks_table: list[BottleneckRow] = Field(default_factory=list)
    miwa_specific: BusinessFocusSection = Field(default_factory=BusinessFocusSection)
    billions_specific: BusinessFocusSection = Field(default_factory=BusinessFocusSection)
    dropipay_specific: BusinessFocusSection = Field(default_factory=BusinessFocusSection)
    technology_watchlist: list[TechnologyWatchItem] = Field(default_factory=list)
    regulatory_watchlist: list[RegulatoryWatchItem] = Field(default_factory=list)
    final_ceo_brief: str = Field(default="")


class SlackMessage(BaseModel):
    text: str = Field(min_length=1, max_length=30000)

