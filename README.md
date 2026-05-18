# Haltio MVP

Human-in-the-loop approval layer for AI agents.

## Setup (2 minutes)

**1. Install dependencies:**
```bash
pip install requests
```

**2. Add your Slack webhook URL to `demo/agent.py`:**
```python
SLACK_WEBHOOK = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
```
Get one free at: https://api.slack.com/messaging/webhooks  
*(Skip this step to run without Slack — approvals still work via the dashboard.)*

**3. Open two terminals:**

Terminal 1 — start the dashboard server:
```bash
python demo/server.py
```

Terminal 2 — run the demo agent:
```bash
python demo/agent.py
```

**4. Open http://localhost:8000 in your browser**

The agent will run 5 tasks in sequence. HIGH and MEDIUM risk tasks pause and wait for your decision in the dashboard (and ping Slack if configured). LOW risk tasks execute automatically.

---

## How it works

```
AI Agent
   │
   ├─ haltio.checkpoint(task, description, risk_level="HIGH")
   │
   │  LOW  → auto-approved instantly, returns True
   │
   │  MEDIUM/HIGH →
   │    1. Writes pending entry to approvals.json
   │    2. Sends Slack Block Kit notification
   │    3. Polls approvals.json every 3s
   │    4. Dashboard reads approvals.json, human clicks Approve/Reject
   │    5. Returns True (approved) or False (rejected/timeout)
   │
   └─ Agent continues or stops based on the return value
```

---

## How to integrate in your own agent

```python
import haltio

haltio.configure(
    slack_webhook_url="https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
    agent_id="MyAgent-01",          # optional
    timeout_seconds=300,            # optional, default 5 min
)

approved = haltio.checkpoint(
    task="Delete production database",
    description="Drops all tables in prod DB — triggered by cleanup script",
    risk_level="HIGH",   # LOW, MEDIUM, or HIGH
)

if approved:
    run_dangerous_action()
else:
    print("Action blocked by human.")
```

---

## Risk levels

| Level  | Behaviour |
|--------|-----------|
| LOW    | Auto-approved instantly, logged to dashboard |
| MEDIUM | Pauses agent, requires human approval via dashboard + Slack |
| HIGH   | Same as MEDIUM, with red pulsing card in dashboard |

---

## File structure

```
haltio-mvp/
├── haltio/           ← Python SDK package
│   ├── __init__.py   ← public API: configure(), checkpoint()
│   ├── core.py       ← checkpoint logic + file polling
│   ├── notifier.py   ← Slack Block Kit notifications
│   └── config.py     ← SDK configuration
├── demo/
│   ├── agent.py      ← demo AI agent (5 pre-loaded tasks)
│   ├── server.py     ← stdlib HTTP server + approval API
│   └── dashboard.html← browser approval UI
├── approvals.json    ← shared state between SDK and dashboard
├── requirements.txt
└── README.md
```

---

## Timeout behaviour

If no human responds within `timeout_seconds` (default: 300s / 5 minutes), the checkpoint returns `False` (blocks the action) and marks the entry as `timed-out` in the dashboard.
