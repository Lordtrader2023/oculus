from app.models.schemas import DailyReport

MAX_MESSAGE_LENGTH = 30000


def format_report_for_slack(*, report: DailyReport) -> str:
    lines: list[str] = [
        "*OCULUS - Informe Diario Inteligente*",
        f"_{report.date_label}_",
        "",
        f"*Resumen ejecutivo:* {report.executive_summary}",
        "",
    ]
    grouped_entries = {"technology": [], "regulatory": [], "fintech": []}
    for entry in report.entries:
        grouped_entries[entry.category.value].append(entry)

    lines.extend(_render_group(title="TECNOLOGIA", entries=grouped_entries["technology"]))
    lines.extend(_render_group(title="REGULATORIO", entries=grouped_entries["regulatory"]))
    lines.extend(_render_group(title="FINTECH", entries=grouped_entries["fintech"]))
    if report.cross_connections:
        lines.append("*Conexiones clave:*")
        for point in report.cross_connections[:3]:
            lines.append(f"- {point}")
    if report.final_ceo_brief:
        lines.extend(["", f"*CEO brief (24-72h):* {report.final_ceo_brief}"])
    message = "\n".join(lines).strip()
    if len(message) <= MAX_MESSAGE_LENGTH:
        return message
    return f"{message[:MAX_MESSAGE_LENGTH - 20].strip()}...\n[truncated]"


def _render_group(*, title: str, entries: list) -> list[str]:
    if not entries:
        return [f"*{title}*", "- Sin novedades destacadas hoy.", ""]
    lines = [f"*{title}*"]
    for entry in entries[:3]:
        lines.append(f"{entry.rank}. *{entry.title}*")
        lines.append(f"   {entry.summary}")
        lines.append(f"   Impacto: {entry.key_impact}")
        lines.append(f"   {entry.url}")
        lines.append("")
    return lines

