import httpx

from app.config import Settings
from app.models.schemas import SlackMessage


async def send_slack_message(*, message: SlackMessage, settings: Settings) -> bool:
    if not settings.slack_webhook_url:
        return False
    payload = {"text": message.text}
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(settings.slack_webhook_url, json=payload)
    return response.status_code < 300
