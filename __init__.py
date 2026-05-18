"""
haltio — Human-in-the-loop approval SDK for AI agents.

Usage
-----
    import haltio

    haltio.configure(slack_webhook_url="https://hooks.slack.com/...")

    approved = haltio.checkpoint(
        task="Issue refund",
        description="Issue $2,400 refund to customer #8821",
        risk_level="HIGH",
    )

    if approved:
        print("Action executed.")
    else:
        print("Action blocked by human.")
"""

import logging

from .config import set_config, get_config
from .core import checkpoint

__all__ = ["configure", "checkpoint", "get_config"]

# Set up a library-level logger (NullHandler by default — apps configure handlers)
logging.getLogger("haltio").addHandler(logging.NullHandler())


def configure(
    slack_webhook_url: str = None,
    agent_id: str = None,
    timeout_seconds: int = None,
    dashboard_url: str = None,
    approvals_file: str = None,
) -> None:
    """
    Configure the Haltio SDK.  Call this once at the start of your agent script.

    Parameters
    ----------
    slack_webhook_url : Incoming webhook URL for your Slack workspace.
    agent_id          : Human-readable identifier for this agent instance.
    timeout_seconds   : How long to wait for a human decision before timing out (default 300 s).
    dashboard_url     : URL shown in Slack messages pointing to the approval dashboard.
    approvals_file    : Path to the shared approvals JSON file (default "approvals.json").
    """
    updates = {}
    if slack_webhook_url is not None:
        updates["slack_webhook_url"] = slack_webhook_url
    if agent_id is not None:
        updates["agent_id"] = agent_id
    if timeout_seconds is not None:
        updates["timeout_seconds"] = timeout_seconds
    if dashboard_url is not None:
        updates["dashboard_url"] = dashboard_url
    if approvals_file is not None:
        updates["approvals_file"] = approvals_file

    if updates:
        set_config(**updates)
