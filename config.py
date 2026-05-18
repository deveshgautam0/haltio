"""
haltio/config.py
Stores and manages global SDK configuration.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class HaltioConfig:
    slack_webhook_url: Optional[str] = None
    agent_id: str = "HaltioAgent-01"
    timeout_seconds: int = 300          # 5 minutes
    poll_interval_seconds: int = 3
    dashboard_url: str = "http://localhost:8000"
    approvals_file: str = "approvals.json"


# Module-level singleton — mutated by haltio.configure()
_config = HaltioConfig()


def get_config() -> HaltioConfig:
    return _config


def set_config(**kwargs) -> None:
    """Update one or more config fields."""
    for key, value in kwargs.items():
        if not hasattr(_config, key):
            raise ValueError(f"Unknown config key: '{key}'")
        setattr(_config, key, value)
