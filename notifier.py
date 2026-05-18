"""
haltio/notifier.py
Sends Slack notifications using Block Kit when a checkpoint requires human approval.
"""

import json
import logging
from datetime import datetime
from typing import Optional

try:
    import requests
    _requests_available = True
except ImportError:
    _requests_available = False

from .config import get_config

logger = logging.getLogger("haltio")

# Risk level → emoji + colour hint (used in text)
_RISK_EMOJI = {
    "HIGH": "🔴",
    "MEDIUM": "🟠",
    "LOW": "🟢",
}


def send_slack_notification(
    approval_id: str,
    task: str,
    description: str,
    risk_level: str,
    timestamp: str,
) -> bool:
    """
    POST a Slack Block Kit message to the configured webhook URL.
    Returns True on success, False on failure (non-fatal — agent keeps running).
    """
    cfg = get_config()

    if not cfg.slack_webhook_url:
        logger.warning(
            "Haltio: No Slack webhook URL configured. "
            "Call haltio.configure(slack_webhook_url=...) to enable Slack notifications."
        )
        return False

    if not _requests_available:
        logger.error("Haltio: 'requests' library not installed. Run: pip install requests")
        return False

    risk_emoji = _RISK_EMOJI.get(risk_level.upper(), "⚪")

    payload = {
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🛑 Haltio — Approval Required",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "The AI agent wants to perform the following action:",
                },
            },
            {"type": "divider"},
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Task:*\n`{task}`",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Risk Level:*\n{risk_emoji} *{risk_level.upper()}*",
                    },
                ],
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Description:*\n>{description}",
                },
            },
            {"type": "divider"},
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": (
                            f"*Agent ID:* `{cfg.agent_id}`  |  "
                            f"*Approval ID:* `{approval_id}`  |  "
                            f"*Time:* {timestamp}"
                        ),
                    }
                ],
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"👉 *<{cfg.dashboard_url}|Open the Haltio dashboard to approve or reject>*"
                    ),
                },
            },
        ]
    }

    try:
        response = requests.post(
            cfg.slack_webhook_url,
            json=payload,
            timeout=10,
        )
        if response.status_code == 200:
            logger.info("Haltio: Slack notification sent for approval '%s'.", approval_id)
            return True
        else:
            logger.warning(
                "Haltio: Slack returned status %s — %s",
                response.status_code,
                response.text,
            )
            return False
    except Exception as exc:  # noqa: BLE001
        logger.warning("Haltio: Failed to send Slack notification — %s", exc)
        return False
