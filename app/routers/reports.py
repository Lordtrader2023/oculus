from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import get_session
from app.models.tables import DailyReportTable
from app.services.report_runner import run_daily_pipeline

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/health")
async def reports_health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/trigger")
async def trigger_report(
    settings: Settings = Depends(get_settings),
    session: AsyncSession = Depends(get_session),
) -> dict:
    report, was_sent = await run_daily_pipeline(settings=settings, session=session)
    return {
        "sent": was_sent,
        "generated_at": report.generated_at.isoformat(),
        "items_count": len(report.entries),
        "summary": report.executive_summary,
        "entries_preview": [
            {
                "rank": entry.rank,
                "title": entry.title,
                "source": entry.source,
                "url": str(entry.url),
            }
            for entry in report.entries[:10]
        ],
    }


@router.get("/")
async def list_reports(
    limit: int = 30,
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    stmt = (
        select(DailyReportTable)
        .order_by(DailyReportTable.created_at.desc())
        .limit(min(limit, 100))
    )
    result = await session.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": r.id,
            "date_label": r.date_label,
            "executive_summary": r.executive_summary,
            "was_sent": r.was_sent,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/{report_id}")
async def get_report(
    report_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    row = await session.get(DailyReportTable, report_id)
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": row.id,
        "date_label": row.date_label,
        "executive_summary": row.executive_summary,
        "final_ceo_brief": row.final_ceo_brief,
        "was_sent": row.was_sent,
        "full_payload": row.full_payload,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }
