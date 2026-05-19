import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.schemas import DailyReport, SlackMessage
from app.models.tables import DailyReportTable
from app.services.analyzer import build_daily_report
from app.services.bottlenecks_store import list_bottlenecks
from app.services.collector import collect_daily_items
from app.services.formatter import format_report_for_slack
from app.services.slack import send_slack_message

logger = logging.getLogger(__name__)


async def run_daily_pipeline(*, settings: Settings, session: AsyncSession) -> tuple[DailyReport, bool]:
    active_bottlenecks = await list_bottlenecks(session, active_only=True)
    collection_result = await collect_daily_items(settings=settings, session=session)
    report = await build_daily_report(
        items=collection_result.items,
        bottlenecks=active_bottlenecks,
        settings=settings,
    )
    formatted = format_report_for_slack(report=report)
    message = SlackMessage(text=formatted)
    was_sent = await send_slack_message(message=message, settings=settings)

    await _persist_report(session=session, report=report, was_sent=was_sent)

    return report, was_sent


async def _persist_report(*, session: AsyncSession, report: DailyReport, was_sent: bool) -> None:
    try:
        row = DailyReportTable(
            date_label=report.generated_at.strftime("%Y-%m-%d"),
            executive_summary=report.executive_summary,
            final_ceo_brief=report.final_ceo_brief or "",
            full_payload=report.model_dump(mode="json"),
            was_sent=was_sent,
        )
        session.add(row)
        await session.commit()
    except Exception:
        logger.exception("Failed to persist daily report")
        await session.rollback()
