"""
haltio/core.py
Core logic: checkpoint evaluation, approval file management, polling loop.
"""

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from .config import get_config
from .notifier import send_slack_notification

logger = logging.getLogger("haltio")

# Risk tiers that require human approval
_HUMAN_REQUIRED = {"MEDIUM", "HIGH"}


# ---------------------------------------------------------------------------
# File I/O helpers (with a simple retry-based "lock" to avoid race conditions)
# ---------------------------------------------------------------------------

def _read_approvals(filepath: str) -> list:
    """Read approvals.json, returning an empty list on any error."""
    for attempt in range(5):
        try:
            with open(filepath, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                return data if isinstance(data, list) else []
        except (FileNotFoundError, json.JSONDecodeError):
            return []
        except OSError:
            time.sleep(0.1)
    return []


def _write_approvals(filepath: str, data: list) -> None:
    """Write approvals.json atomically using a temp-file rename trick."""
    tmp = filepath + ".tmp"
    for attempt in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp, filepath)
            return
        except OSError:
            time.sleep(0.1)
    logger.error("Haltio: Failed to write approvals file after 5 attempts.")


def _append_approval(filepath: str, entry: dict) -> None:
    """Append a new approval entry to approvals.json."""
    data = _read_approvals(filepath)
    data.append(entry)
    _write_approvals(filepath, data)


def _get_approval_status(filepath: str, approval_id: str) -> Optional[str]:
    """Return the current status of a specific approval, or None if not found."""
    data = _read_approvals(filepath)
    for entry in data:
        if entry.get("id") == approval_id:
            return entry.get("status")
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def checkpoint(task: str, description: str, risk_level: str = "HIGH") -> bool:
    """
    Haltio checkpoint.

    Parameters
    ----------
    task        : Short name of the action the agent wants to perform.
    description : Full description of what will happen.
    risk_level  : "LOW", "MEDIUM", or "HIGH".

    Returns
    -------
    True  → action approved (or auto-approved for LOW risk)
    False → action rejected or timed out
    """
    cfg = get_config()
    risk_level = risk_level.upper()
    approvals_filepath = cfg.approvals_file
    now_utc = datetime.now(timezone.utc)
    timestamp = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    # ------------------------------------------------------------------
    # LOW risk → auto-approve immediately
    # ------------------------------------------------------------------
    if risk_level not in _HUMAN_REQUIRED:
        approval_id = str(uuid.uuid4())
        entry = {
            "id": approval_id,
            "task": task,
            "description": description,
            "risk_level": risk_level,
            "status": "auto-approved",
            "agent_id": cfg.agent_id,
            "timestamp": timestamp,
            "resolved_at": timestamp,
        }
        _append_approval(approvals_filepath, entry)
        logger.info("Haltio: AUTO-APPROVED (LOW risk) — '%s'", task)
        return True

    # ------------------------------------------------------------------
    # MEDIUM / HIGH → register pending approval + notify Slack
    # ------------------------------------------------------------------
    approval_id = str(uuid.uuid4())
    entry = {
        "id": approval_id,
        "task": task,
        "description": description,
        "risk_level": risk_level,
        "status": "pending",
        "agent_id": cfg.agent_id,
        "timestamp": timestamp,
        "resolved_at": None,
    }
    _append_approval(approvals_filepath, entry)

    logger.info(
        "Haltio: PENDING approval [%s] for '%s' (risk: %s)",
        approval_id,
        task,
        risk_level,
    )

    # Send Slack notification (non-fatal if it fails)
    send_slack_notification(
        approval_id=approval_id,
        task=task,
        description=description,
        risk_level=risk_level,
        timestamp=timestamp,
    )

    # ------------------------------------------------------------------
    # Poll approvals.json until approved / rejected / timeout
    # ------------------------------------------------------------------
    deadline = time.time() + cfg.timeout_seconds
    poll = cfg.poll_interval_seconds

    while time.time() < deadline:
        time.sleep(poll)
        status = _get_approval_status(approvals_filepath, approval_id)

        if status == "approved":
            logger.info("Haltio: APPROVED — '%s'", task)
            _set_resolved_at(approvals_filepath, approval_id, "approved")
            return True

        if status == "rejected":
            logger.info("Haltio: REJECTED — '%s'", task)
            _set_resolved_at(approvals_filepath, approval_id, "rejected")
            return False

        # still "pending" — keep polling
        logger.debug("Haltio: still waiting for approval '%s' …", approval_id)

    # ------------------------------------------------------------------
    # Timed out
    # ------------------------------------------------------------------
    logger.warning(
        "Haltio: TIMEOUT — no response received for '%s' after %d seconds. Blocking action.",
        task,
        cfg.timeout_seconds,
    )
    _mark_timed_out(approvals_filepath, approval_id)
    return False


def _set_resolved_at(filepath: str, approval_id: str, status: str) -> None:
    """Update the resolved_at timestamp once a decision is made."""
    resolved = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    data = _read_approvals(filepath)
    for entry in data:
        if entry.get("id") == approval_id:
            entry["resolved_at"] = resolved
            entry["status"] = status
            break
    _write_approvals(filepath, data)


def _mark_timed_out(filepath: str, approval_id: str) -> None:
    """Mark an approval as timed-out."""
    resolved = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    data = _read_approvals(filepath)
    for entry in data:
        if entry.get("id") == approval_id:
            entry["status"] = "timed-out"
            entry["resolved_at"] = resolved
            break
    _write_approvals(filepath, data)
