"""Wrapper around OpenAI Assistants API."""
from __future__ import annotations

import time
from typing import List

from openai import OpenAI


class OpenAIAssistantClient:
    def __init__(self, *, assistant_id: str, api_key: str) -> None:
        self._assistant_id = assistant_id
        self._client = OpenAI(api_key=api_key)

    def create_thread(self, metadata: dict | None = None) -> str:
        thread = self._client.beta.threads.create(metadata=metadata or {})
        return thread.id

    def send_user_message(self, thread_id: str, message: str) -> None:
        self._client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=message,
        )

    def run_assistant(self, thread_id: str) -> str:
        run = self._client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=self._assistant_id,
        )
        return self._wait_for_run(thread_id=thread_id, run_id=run.id)

    def fetch_run_output(self, thread_id: str, run_id: str) -> List[str]:
        messages = self._client.beta.threads.messages.list(
            thread_id=thread_id,
            order="desc",
            limit=20,
        )
        outputs: List[str] = []
        for message in messages.data:
            if message.run_id != run_id or message.role != "assistant":
                continue
            for item in message.content:
                if item.type == "text":
                    outputs.append(item.text.value.strip())
        return list(reversed(outputs)) or ["(assistant returned no text)"]

    def _wait_for_run(self, *, thread_id: str, run_id: str) -> str:
        """Poll the run until completion and return the final run ID."""
        backoff = 1.0
        while True:
            run = self._client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run_id)
            if run.status == "completed":
                return run.id
            if run.status in {"failed", "cancelled", "expired"}:
                raise RuntimeError(f"Run {run.id} ended with status: {run.status}")
            time.sleep(backoff)
            backoff = min(backoff * 1.5, 6.0)
