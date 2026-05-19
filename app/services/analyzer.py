import ast
import json
import logging
from datetime import UTC, datetime

from app.config import Settings
from app.models.schemas import (
    Bottleneck,
    BottleneckRow,
    BusinessFocusSection,
    DailyReport,
    RegulatoryWatchItem,
    ReportEntry,
    SourceItem,
    StrategicInsight,
    TechnologyWatchItem,
    TopicCategory,
)

logger = logging.getLogger(__name__)
MIN_ENTRY_COUNT = 6
MAX_ENTRY_COUNT = 30


async def build_daily_report(
    *,
    items: list[SourceItem],
    bottlenecks: list[Bottleneck],
    settings: Settings,
) -> DailyReport:
    if not items:
        return DailyReport(
            generated_at=datetime.now(UTC),
            date_label=datetime.now(UTC).strftime("%Y-%m-%d"),
            executive_summary="No se encontraron novedades relevantes en las ultimas fuentes revisadas.",
            entries=[],
            cross_connections=[],
        )
    if not settings.vertex_project_id:
        return _build_fallback_report(items=items)

    system_prompt = _build_system_prompt(bottlenecks=bottlenecks)
    user_prompt = _build_user_prompt(items=items, bottlenecks=bottlenecks)
    try:
        content = _generate_with_vertex(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            settings=settings,
        )
        return _parse_report_payload(payload_text=content, items=items)
    except Exception as exc:
        logger.exception("Error generating strategic intelligence report: %s", exc)
        return _build_fallback_report(items=items)


def _generate_with_vertex(*, system_prompt: str, user_prompt: str, settings: Settings) -> str:
    from google import genai
    from google.genai.types import GenerateContentConfig

    client = genai.Client(
        vertexai=True,
        project=settings.vertex_project_id,
        location=settings.vertex_location,
    )
    response = client.models.generate_content(
        model=settings.vertex_model,
        contents=user_prompt,
        config=GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )
    return response.text or "{}"


def _build_system_prompt(*, bottlenecks: list[Bottleneck]) -> str:
    bottleneck_descriptions = []
    for bn in bottlenecks:
        bottleneck_descriptions.append(
            f"- {bn.name} ({bn.category.value}): {bn.description}. Keywords: {', '.join(bn.search_keywords)}"
        )
    bottleneck_block = "\n".join(bottleneck_descriptions) if bottleneck_descriptions else "- Sin cuellos de botella definidos."
    return f"""
Eres un analista senior de inteligencia estratégica para un holding fintech llamado Miwa.

Tu trabajo es analizar noticias, papers, reportes, cambios regulatorios, tendencias tecnológicas y señales de mercado para encontrar oportunidades y riesgos accionables para:

1. Miwa:
   - Holding fintech y venture builder.
   - Opera infraestructura financiera, arbitraje cripto, tesorería, pagos, crédito y productos embebidos.
   - Le interesan oportunidades en stablecoins, fintech infrastructure, AI agents, compliance, wallets, on/off ramps, treasury, lending y embedded finance.

2. Billions:
   - Orquestador de dispersión, conciliación, tesorería y pagos empresariales.
   - Le interesan cuellos de botella en pagos B2B, reconciliación, bancos, dispersores, compliance, conciliación entre exchanges/bancos/wallets, stablecoins, cash management y automatización financiera.

3. dropiPay:
   - Wallet fintech integrada al ecosistema ecommerce/Dropy.
   - Atiende emprendedores, proveedores, dropshippers y comercios.
   - Le interesan liquidez, anticipo de ventas COD, pagos, crédito, tarjetas, stablecoins, cross-border payments, cuentas remuneradas, retiro de fondos, experiencia de usuario y educación financiera.

También debes identificar los principales cuellos de botella tecnológicos, regulatorios y financieros del mundo, pero solo priorizando los que puedan afectar o beneficiar a Miwa, Billions o dropiPay.

Cuellos de botella activos configurados por el usuario:
{bottleneck_block}

Reglas de análisis:
- No hagas resúmenes superficiales.
- No repitas titulares.
- Extrae implicaciones estratégicas.
- Conecta cada hallazgo con una oportunidad, amenaza o decisión concreta.
- Prioriza señales tempranas que puedan convertirse en ventaja competitiva.
- Evalúa impacto en Colombia, LatAm, fintech, ecommerce, stablecoins y AI.
- Si una noticia no tiene relevancia práctica, descártala o márcala como baja prioridad.
- Usa lenguaje ejecutivo, claro y accionable.
- Responde siempre en español.
- No inventes fuentes ni URLs.
- Cada hallazgo clave debe estar respaldado por al menos una fuente del bloque de entrada.
- Si la evidencia es débil o el contenido es ambiguo, márcalo como baja confianza.
- El resumen no debe quedarse en lenguaje corporativo abstracto: explica brevemente qué dicen papers y noticias.

Devuelve únicamente JSON válido con esta estructura:
{{
  "executive_summary": "Resumen estilo newsletter en español con secciones: 'Lo que necesitas saber hoy', 'Qué dicen las fuentes', 'Qué vigilar mañana'",
  "entries": [{{"rank":1,"title":"","category":"fintech","summary":"","key_impact":"","source":"NewsAPI","url":"https://..."}}],
  "top_insights": [{{"title":"","why_it_matters":"","relevance_to":["Miwa"],"opportunity":"","risk":"","recommended_action":"","priority":"high"}}],
  "bottlenecks_table": [{{"bottleneck":"","category":"technology","affected_business":["Miwa"],"evidence":"","impact":"","urgency":"high","recommended_response":""}}],
  "miwa_specific": {{"opportunities":[],"risks":[],"strategic_questions":[]}},
  "billions_specific": {{"opportunities":[],"risks":[],"product_or_infrastructure_ideas":[]}},
  "dropipay_specific": {{"opportunities":[],"risks":[],"growth_or_product_ideas":[]}},
  "technology_watchlist": [{{"topic":"","signal":"","why_track_it":"","possible_application":""}}],
  "regulatory_watchlist": [{{"jurisdiction":"","topic":"","signal":"","business_implication":""}}],
  "final_ceo_brief": "Conclusión ejecutiva para las próximas 24-72 horas."
}}
""".strip()


def _build_user_prompt(*, items: list[SourceItem], bottlenecks: list[Bottleneck]) -> str:
    bottleneck_by_id = {bottleneck.id: bottleneck for bottleneck in bottlenecks}
    compact_items = []
    for index, item in enumerate(items[:60], start=1):
        bottleneck = bottleneck_by_id.get(item.bottleneck_id or "")
        compact_items.append(
            {
                "index": index,
                "title": item.title,
                "summary": item.summary[:350],
                "category": item.topic.value,
                "source": item.source,
                "url": str(item.url),
                "bottleneck_id": item.bottleneck_id,
                "bottleneck_name": bottleneck.name if bottleneck else "",
                "bottleneck_category": bottleneck.category.value if bottleneck else item.topic.value,
            }
        )
    return (
        "Analiza los siguientes items y genera un reporte estratégico para Miwa, Billions y dropiPay. "
        "En bottlenecks_table incluye solo cuellos de botella concretos y accionables. "
        "No llenes la tabla con insights generales. "
        "Debes incluir 'entries' (6-10) con URLs reales tomadas exclusivamente de los items de entrada. "
        "Cada entry y cada insight debe estar vinculado a un bottleneck_name del item que lo originó. "
        "No uses example.com ni inventes enlaces. "
        "Redacta todo en español. "
        "El executive_summary debe tener 3 secciones claras: "
        "'Lo que necesitas saber hoy', 'Qué dicen las fuentes', 'Qué vigilar mañana'.\n\n"
        f"Contenido a analizar:\n{json.dumps(compact_items, ensure_ascii=False)}"
    )


def _parse_report_payload(*, payload_text: str, items: list[SourceItem]) -> DailyReport:
    payload = json.loads(_sanitize_payload(payload_text=payload_text))
    top_insights = _parse_top_insights(payload=payload)
    entries = _build_entries_from_payload(payload=payload, top_insights=top_insights, items=items)
    bottlenecks_table = _parse_bottlenecks_table(payload=payload)
    technology_watchlist = _parse_technology_watchlist(payload=payload)
    regulatory_watchlist = _parse_regulatory_watchlist(payload=payload)
    return DailyReport(
        generated_at=datetime.now(UTC),
        date_label=datetime.now(UTC).strftime("%Y-%m-%d"),
        executive_summary=_normalize_executive_summary(
            raw_summary=payload.get("executive_summary", ""),
            entries=entries,
            top_insights=top_insights,
        ),
        entries=entries,
        cross_connections=_derive_cross_connections(top_insights=top_insights, payload=payload),
        top_insights=top_insights,
        bottlenecks_table=bottlenecks_table,
        miwa_specific=_parse_business_section(payload=payload, key="miwa_specific"),
        billions_specific=_parse_business_section(payload=payload, key="billions_specific"),
        dropipay_specific=_parse_business_section(payload=payload, key="dropipay_specific"),
        technology_watchlist=technology_watchlist,
        regulatory_watchlist=regulatory_watchlist,
        final_ceo_brief=str(payload.get("final_ceo_brief", "")),
    )


def _parse_top_insights(*, payload: dict) -> list[StrategicInsight]:
    insights: list[StrategicInsight] = []
    for raw_item in payload.get("top_insights", [])[:8]:
        if not isinstance(raw_item, dict):
            continue
        try:
            insights.append(StrategicInsight(**raw_item))
        except Exception:
            continue
    return insights


def _build_entries_from_payload(*, payload: dict, top_insights: list[StrategicInsight], items: list[SourceItem]) -> list[ReportEntry]:
    entries: list[ReportEntry] = []
    valid_urls = {str(item.url) for item in items}
    for raw_entry in payload.get("entries", [])[:MAX_ENTRY_COUNT]:
        if not isinstance(raw_entry, dict):
            continue
        try:
            parsed_entry = ReportEntry(**raw_entry)
            if str(parsed_entry.url) not in valid_urls:
                continue
            entries.append(parsed_entry)
        except Exception:
            continue
    if entries:
        entries = _supplement_entries_from_items(entries=entries, items=items, max_entries=MAX_ENTRY_COUNT)
        entries = entries[:MAX_ENTRY_COUNT]
        for idx, entry in enumerate(entries, start=1):
            entry.rank = idx
        if len(entries) >= MIN_ENTRY_COUNT:
            return entries

    fallback_entries: list[ReportEntry] = []
    for index, item in enumerate(items[:MAX_ENTRY_COUNT], start=1):
        fallback_entries.append(
            ReportEntry(
                rank=index,
                title=item.title,
                category=item.topic,
                summary=(item.summary or "Sin resumen disponible.")[:220],
                key_impact="Evidencia directa de fuente recopilada; requiere decision operativa/comercial.",
                source=item.source,
                url=item.url,
            )
        )
    if fallback_entries:
        return fallback_entries

    derived_entries: list[ReportEntry] = []
    for index, insight in enumerate(top_insights[:MAX_ENTRY_COUNT], start=1):
        relevance_text = ", ".join(insight.relevance_to) if insight.relevance_to else "Miwa"
        derived_entries.append(
            ReportEntry(
                rank=index,
                title=insight.title,
                category=TopicCategory.fintech,
                summary=insight.why_it_matters,
                key_impact=f"Oportunidad: {insight.opportunity} | Riesgo: {insight.risk} | Foco: {relevance_text}",
                source="Strategic Insight (sin evidencia directa)",
                url="https://www.example.org/",
            )
        )
    return derived_entries


def _supplement_entries_from_items(*, entries: list[ReportEntry], items: list[SourceItem], max_entries: int) -> list[ReportEntry]:
    seen_urls = {str(entry.url) for entry in entries}
    enriched_entries = list(entries)
    for item in items:
        if len(enriched_entries) >= max_entries:
            break
        item_url = str(item.url)
        if item_url in seen_urls:
            continue
        seen_urls.add(item_url)
        enriched_entries.append(
            ReportEntry(
                rank=len(enriched_entries) + 1,
                title=item.title,
                category=item.topic,
                summary=(item.summary or "Sin resumen disponible.")[:220],
                key_impact="Fuente adicional relevante para ampliar evidencia y contexto estratégico.",
                source=item.source,
                url=item.url,
            )
        )
    return enriched_entries


def _normalize_executive_summary(*, raw_summary: str, entries: list[ReportEntry], top_insights: list[StrategicInsight]) -> str:
    cleaned_summary = str(raw_summary or "").strip()
    parsed_sections = _parse_newsletter_sections_from_text(cleaned_summary)
    if parsed_sections:
        return (
            "Lo que necesitas saber hoy:\n"
            f"{parsed_sections['today']}\n\n"
            "Qué dicen las fuentes:\n"
            f"{parsed_sections['sources']}\n\n"
            "Qué vigilar mañana:\n"
            f"{parsed_sections['tomorrow']}"
        )

    has_newsletter_sections = (
        "Lo que necesitas saber hoy" in cleaned_summary
        and "Qué dicen las fuentes" in cleaned_summary
        and "Qué vigilar mañana" in cleaned_summary
    )
    if len(cleaned_summary) >= 280 and has_newsletter_sections:
        return cleaned_summary

    lead = (
        cleaned_summary.split("\n")[0].strip()
        if cleaned_summary
        else "Panorama diario con señales operativas y regulatorias para Miwa, Billions y dropiPay."
    )

    highlights: list[str] = []
    for entry in entries[:3]:
        highlights.append(f"- {entry.title} ({entry.source}): {entry.key_impact}")
    if not highlights:
        for insight in top_insights[:3]:
            highlights.append(f"- {insight.title}: {insight.why_it_matters}")

    source_explanations: list[str] = []
    for entry in entries[:4]:
        source_explanations.append(f"- {entry.source}: {entry.title}. En simple: {entry.summary[:170]}")

    next_watch: list[str] = []
    for entry in entries[4:7]:
        next_watch.append(f"- Seguir {entry.source} sobre '{entry.title[:90]}'.")
    if not next_watch:
        next_watch = [
            "- Monitorear cambios regulatorios en Colombia/LatAm con impacto en wallets y pagos.",
            "- Vigilar riesgos de ciberseguridad y fraude en APIs y payouts.",
            "- Priorizar papers con aplicación operativa directa en compliance y producto.",
        ]

    return (
        "Lo que necesitas saber hoy:\n"
        f"{lead}\n"
        + ("\n".join(highlights) if highlights else "- Sin señales críticas adicionales hoy.")
        + "\n\nQué dicen las fuentes:\n"
        + ("\n".join(source_explanations) if source_explanations else "- Sin evidencia suficiente en el lote de fuentes.")
        + "\n\nQué vigilar mañana:\n"
        + "\n".join(next_watch[:3])
    )


def _parse_newsletter_sections_from_text(raw_text: str) -> dict[str, str] | None:
    text = raw_text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    text = text[start : end + 1]
    try:
        payload = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None
    if not isinstance(payload, dict):
        return None

    normalized = {str(key).lower(): str(value).strip() for key, value in payload.items()}
    today = (
        normalized.get("lo que necesitas saber hoy")
        or normalized.get("lo_que_necesitas_saber_hoy")
        or ""
    )
    sources = (
        normalized.get("qué dicen las fuentes")
        or normalized.get("que dicen las fuentes")
        or normalized.get("que_dicen_las_fuentes")
        or ""
    )
    tomorrow = (
        normalized.get("qué vigilar mañana")
        or normalized.get("que vigilar mañana")
        or normalized.get("que_vigilar_mañana")
        or normalized.get("que_vigilar_manana")
        or ""
    )
    if not (today and sources and tomorrow):
        return None
    return {"today": today, "sources": sources, "tomorrow": tomorrow}


def _parse_bottlenecks_table(*, payload: dict) -> list[BottleneckRow]:
    rows: list[BottleneckRow] = []
    for raw_row in payload.get("bottlenecks_table", [])[:10]:
        if not isinstance(raw_row, dict):
            continue
        try:
            rows.append(BottleneckRow(**raw_row))
        except Exception:
            continue
    return rows


def _parse_business_section(*, payload: dict, key: str) -> BusinessFocusSection:
    raw_section = payload.get(key, {})
    if not isinstance(raw_section, dict):
        return BusinessFocusSection()
    try:
        return BusinessFocusSection(**raw_section)
    except Exception:
        return BusinessFocusSection()


def _parse_technology_watchlist(*, payload: dict) -> list[TechnologyWatchItem]:
    watch_items: list[TechnologyWatchItem] = []
    for raw_item in payload.get("technology_watchlist", [])[:8]:
        if not isinstance(raw_item, dict):
            continue
        try:
            watch_items.append(TechnologyWatchItem(**raw_item))
        except Exception:
            continue
    return watch_items


def _parse_regulatory_watchlist(*, payload: dict) -> list[RegulatoryWatchItem]:
    watch_items: list[RegulatoryWatchItem] = []
    for raw_item in payload.get("regulatory_watchlist", [])[:8]:
        if not isinstance(raw_item, dict):
            continue
        try:
            watch_items.append(RegulatoryWatchItem(**raw_item))
        except Exception:
            continue
    return watch_items


def _derive_cross_connections(*, top_insights: list[StrategicInsight], payload: dict) -> list[str]:
    raw_connections = payload.get("cross_connections", [])
    if isinstance(raw_connections, list):
        cleaned = [str(item) for item in raw_connections if str(item).strip()]
        if cleaned:
            return cleaned[:3]
    return [item.why_it_matters for item in top_insights[:3]]


def _sanitize_payload(*, payload_text: str) -> str:
    sanitized = payload_text.strip()
    if sanitized.startswith("```json"):
        sanitized = sanitized.removeprefix("```json").strip()
    if sanitized.startswith("```"):
        sanitized = sanitized.removeprefix("```").strip()
    if sanitized.endswith("```"):
        sanitized = sanitized.removesuffix("```").strip()
    return sanitized or "{}"


def _build_fallback_report(*, items: list[SourceItem]) -> DailyReport:
    top_items = items[:8]
    entries = [
        ReportEntry(
            rank=index,
            title=item.title,
            category=item.topic,
            summary=(item.summary or "Sin resumen disponible.")[:220],
            key_impact="Seguimiento recomendado por posible impacto en el ecosistema.",
            source=item.source,
            url=item.url,
        )
        for index, item in enumerate(top_items, start=1)
    ]
    return DailyReport(
        generated_at=datetime.now(UTC),
        date_label=datetime.now(UTC).strftime("%Y-%m-%d"),
        executive_summary="Reporte generado en modo fallback por indisponibilidad del analizador principal.",
        entries=entries,
        cross_connections=["Se observan señales combinadas entre avances tecnicos y cambios regulatorios."],
    )


def parse_category(*, raw_value: str) -> TopicCategory:
    if raw_value == TopicCategory.fintech.value:
        return TopicCategory.fintech
    if raw_value == TopicCategory.regulatory.value:
        return TopicCategory.regulatory
    return TopicCategory.technology

