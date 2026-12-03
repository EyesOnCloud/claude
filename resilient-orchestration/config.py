
import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

REPO_ROOT = BASE_DIR.parent

RUNS_DIR = BASE_DIR / "runs"

RUNS_DIR.mkdir(exist_ok=True)


MODELS = {
    "haiku": os.getenv(
        "HAIKU_MODEL",
        "claude-haiku-4-5-20251001"
    ),
    "sonnet": os.getenv(
        "SONNET_MODEL",
        "claude-sonnet-4-6"
    ),
    "opus": os.getenv(
        "OPUS_MODEL",
        "claude-opus-4-6"
    )
}


MAX_CONCURRENCY = 3

MAX_RETRIES = 2

TASK_TIMEOUT_SECONDS = 120

INITIAL_BACKOFF_SECONDS = 2

MAX_AGENT_TURNS = 5

TASK_BUDGET_USD = 0.25


TERMINAL_STATES = {
    "COMPLETED",
    "FAILED",
    "BLOCKED"
}
