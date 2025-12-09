"""Application configuration utilities."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    telegram_token: str
    openai_api_key: str
    assistant_id: str
    storage_path: Path


def load_settings() -> Settings:
    telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    openai_api_key = os.environ.get("OPENAI_API_KEY")
    assistant_id = os.environ.get("OPENAI_ASSISTANT_ID")
    storage_path = Path(os.environ.get("SESSION_STORE_PATH", "data/session_store.json"))

    missing = [
        name
        for name, value in {
            "TELEGRAM_BOT_TOKEN": telegram_token,
            "OPENAI_API_KEY": openai_api_key,
            "OPENAI_ASSISTANT_ID": assistant_id,
        }.items()
        if not value
    ]

    if missing:
        missing_str = ", ".join(missing)
        raise RuntimeError(f"Missing required environment variables: {missing_str}")

    return Settings(
        telegram_token=telegram_token,
        openai_api_key=openai_api_key,
        assistant_id=assistant_id,
        storage_path=storage_path,
    )
