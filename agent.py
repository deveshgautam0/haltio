"""
demo/agent.py
Simulated AI agent that uses the Haltio SDK for every action.

Run with:
    python demo/agent.py
"""

import os
import sys
import time
import logging

# Allow importing haltio from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import haltio

# -----------------------------------------------------------------------
# CONFIGURE: paste your Slack webhook URL here (or leave blank to skip Slack)
# -----------------------------------------------------------------------
SLACK_WEBHOOK = "https://hooks.slack.com/services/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"

haltio.configure(
    slack_webhook_url=SLACK_WEBHOOK if "YOUR" not in SLACK_WEBHOOK else None,
    agent_id="HaltioAgent-01",
    timeout_seconds=300,
    dashboard_url="http://localhost:8000",
    # approvals.json lives in the project root (one level up from demo/)
    approvals_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "approvals.json"),
)

# -----------------------------------------------------------------------
# Pretty terminal logging
# -----------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("haltio")
logger.setLevel(logging.INFO)

# -----------------------------------------------------------------------
# Task queue — the 5 pre-loaded demo tasks
# -----------------------------------------------------------------------
TASKS = [
    {
        "task": "Issue refund",
        "description": "Issue $2,400 refund to customer #8821 — triggered by auto dispute resolution",
        "risk_level": "HIGH",
    },
    {
        "task": "Delete user accounts",
        "description": "Permanently delete 1,247 inactive user accounts from the database — triggered by GDPR cleanup policy",
        "risk_level": "HIGH",
    },
    {
        "task": "Send bulk email",
        "description": "Send promotional email to 12,000 subscribers — triggered by campaign scheduler",
        "risk_level": "MEDIUM",
    },
    {
        "task": "Place purchase order",
        "description": "Place purchase order for 500 units at $18,000 total — triggered by inventory reorder rule",
        "risk_level": "HIGH",
    },
    {
        "task": "Generate sales report",
        "description": "Generate and export monthly sales report to PDF",
        "risk_level": "LOW",
    },
]

DIVIDER = "─" * 60


def run_agent() -> None:
    print()
    print("=" * 60)
    print("  🤖  Haltio Demo Agent  —  starting task sequence")
    print("=" * 60)
    print()

    for i, task_def in enumerate(TASKS, start=1):
        task        = task_def["task"]
        description = task_def["description"]
        risk_level  = task_def["risk_level"]

        print(DIVIDER)
        print(f"  Task {i}/{len(TASKS)}")
        print(f"  🤖 Agent running task: {task} ...")
        print(f"     Risk level : {risk_level}")
        print(f"     Description: {description}")
        print()

        if risk_level.upper() == "LOW":
            print("  ⚡ LOW risk — calling Haltio checkpoint (auto-approve expected) ...")
        else:
            print("  ⏸  Awaiting human approval via Haltio ...")
            print(f"     👉  Open http://localhost:8000 to approve or reject")

        print()

        approved = haltio.checkpoint(
            task=task,
            description=description,
            risk_level=risk_level,
        )

        if risk_level.upper() == "LOW":
            if approved:
                print(f"  ✅ Auto-approved (LOW risk) — executing task: {task}")
            else:
                print(f"  ⚠️  Unexpected rejection of LOW-risk task: {task}")
        else:
            if approved:
                print(f"  ✅ Approved — executing task: {task}")
            else:
                print(f"  🚫 Rejected — task blocked by Haltio: {task}")

        print()

        # Pause between tasks (skip after last task)
        if i < len(TASKS):
            time.sleep(2)

    print(DIVIDER)
    print()
    print("  🏁  All tasks processed. Agent finished.")
    print()


if __name__ == "__main__":
    run_agent()
