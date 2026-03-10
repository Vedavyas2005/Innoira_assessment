"""
utils/tracer.py
Observability and logging utility.
- Logs all agent steps to console with timestamps.
- Optionally sends traces to LangSmith if configured.
"""

import os
import json
import time
from datetime import datetime
from typing import Any, Optional


# ANSI color codes for terminal output
COLORS = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "cyan": "\033[96m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "red": "\033[91m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "gray": "\033[90m",
}

AGENT_COLORS = {
    "Planner": "cyan",
    "Researcher": "blue",
    "Writer": "green",
    "Orchestrator": "magenta",
    "Tool": "yellow",
    "Error": "red",
}


def _color(text: str, color: str) -> str:
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def _timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


class AgentTracer:
    """
    Traces and logs all steps in the multi-agent pipeline.
    If LangSmith env vars are set, enables LangSmith tracing via environment.
    """

    def __init__(self, session_name: str = "research-agent"):
        self.session_name = session_name
        self.steps: list[dict] = []
        self.start_time = time.time()
        self.langsmith_enabled = self._setup_langsmith()

    def _setup_langsmith(self) -> bool:
        """Check if LangSmith is configured and enable tracing."""
        api_key = os.getenv("LANGCHAIN_API_KEY")
        tracing = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"

        if api_key and tracing:
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_PROJECT"] = os.getenv(
                "LANGCHAIN_PROJECT", "autonomous-research-agent"
            )
            print(_color(f"✓ LangSmith tracing enabled → project: {os.environ['LANGCHAIN_PROJECT']}", "green"))
            return True
        else:
            print(_color("ℹ  LangSmith not configured (optional). Logging to console only.", "gray"))
            return False

    def log(
        self,
        agent: str,
        action: str,
        detail: str = "",
        data: Optional[Any] = None,
        level: str = "info",
    ):
        """Log a step from any agent."""
        ts = _timestamp()
        elapsed = round(time.time() - self.start_time, 1)
        color = AGENT_COLORS.get(agent, "reset")
        level_icon = {"info": "→", "success": "✓", "warning": "⚠", "error": "✗"}.get(level, "→")

        # Store step
        step = {
            "timestamp": ts,
            "elapsed_s": elapsed,
            "agent": agent,
            "action": action,
            "detail": detail,
            "level": level,
        }
        self.steps.append(step)

        # Console output
        agent_tag = _color(f"[{agent}]", color)
        action_text = _color(action, "bold")
        detail_text = f" — {detail}" if detail else ""
        time_text = _color(f"  +{elapsed}s", "gray")

        print(f"{_color(ts, 'gray')} {level_icon} {agent_tag} {action_text}{detail_text}{time_text}")

        if data and os.getenv("VERBOSE", "false").lower() == "true":
            preview = json.dumps(data, indent=2)[:300]
            print(_color(f"   {preview}", "gray"))

    def summary(self):
        """Print a summary of all steps taken."""
        total = round(time.time() - self.start_time, 1)
        print("\n" + _color("─" * 60, "gray"))
        print(_color(f"  Pipeline completed in {total}s  |  {len(self.steps)} steps logged", "bold"))
        if self.langsmith_enabled:
            project = os.environ.get("LANGCHAIN_PROJECT", "autonomous-research-agent")
            print(_color(f"  View trace → https://smith.langchain.com/  (project: {project})", "cyan"))
        print(_color("─" * 60, "gray") + "\n")