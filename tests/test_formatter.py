from datetime import UTC, datetime

from app.models.schemas import DailyReport, ReportEntry, TopicCategory
from app.services.formatter import format_report_for_slack


def test_format_report_for_slack_contains_sections() -> None:
    report = DailyReport(
        generated_at=datetime.now(UTC),
        date_label="2026-05-18",
        executive_summary="Panorama diario",
        entries=[
            ReportEntry(
                rank=1,
                title="Test",
                category=TopicCategory.technology,
                summary="Resumen",
                key_impact="Impacto",
                source="arXiv",
                url="https://arxiv.org/abs/1234.5678",
            )
        ],
        cross_connections=["Conexion 1"],
    )
    message = format_report_for_slack(report=report)
    assert "*TECNOLOGIA*" in message
    assert "*Conexiones clave:*" in message

