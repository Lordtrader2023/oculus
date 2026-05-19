import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import Settings
from app.db import async_session
from app.services.report_runner import run_daily_pipeline

logger = logging.getLogger(__name__)


async def _scheduled_pipeline(settings: Settings) -> None:
    factory = async_session()
    async with factory() as session:
        report, was_sent = await run_daily_pipeline(settings=settings, session=session)
        logger.info("Scheduled report generated (sent=%s, entries=%d)", was_sent, len(report.entries))


def create_scheduler(*, settings: Settings) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.timezone)
    scheduler.add_job(
        _scheduled_pipeline,
        trigger=CronTrigger(hour=settings.report_hour, minute=settings.report_minute, timezone=settings.timezone),
        kwargs={"settings": settings},
        id="daily_report_job",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    return scheduler
