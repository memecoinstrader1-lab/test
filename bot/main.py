"""Entry point for the Telegram ↔ OpenAI Assistants bridge."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Dict

from telegram import Update
from telegram.constants import ChatType
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .config import Settings, load_settings
from .context_store import ContextStore
from .openai_client import OpenAIAssistantClient


@dataclass(slots=True)
class BotDependencies:
    settings: Settings
    store: ContextStore
    assistant: OpenAIAssistantClient


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "你好，我是一个可将 Telegram 消息转发至 OpenAI Assistant 的机器人。"
        " 直接发送文字消息即可开始。"
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat:
        return

    deps = _get_dependencies(context)
    chat = update.effective_chat
    user = update.effective_user

    chat_key = str(chat.id)
    username = _format_username(user.username, user.full_name if user else None)
    chat_label = _chat_label(chat.type, chat.title, chat.full_name if chat else None)
    message_text = update.message.text or ""

    logging.info("Received message from %s in chat %s", username, chat_key)

    try:
        response = await asyncio.to_thread(
            _process_message,
            deps,
            chat_key,
            chat_label,
            username,
            message_text,
        )
    except Exception as exc:  # pylint: disable=broad-except
        logging.exception("Failed to process message: %%s", exc)
        await update.message.reply_text("处理请求时出错，请稍后再试。")
        return

    await update.message.reply_text(response)


def _process_message(
    deps: BotDependencies,
    chat_id: str,
    chat_label: str,
    username: str,
    message_text: str,
) -> str:
    thread_id = deps.store.get(chat_id)
    if not thread_id:
        thread_id = deps.assistant.create_thread(
            metadata={
                "telegram_chat_id": chat_id,
                "telegram_chat_label": chat_label,
            }
        )
        deps.store.set(chat_id, thread_id)

    payload = f"[chat: {chat_label}] [user: {username}]\n{message_text}"
    deps.assistant.send_user_message(thread_id=thread_id, message=payload)
    run_id = deps.assistant.run_assistant(thread_id=thread_id)
    outputs = deps.assistant.fetch_run_output(thread_id=thread_id, run_id=run_id)
    return "\n\n".join(outputs)


def _format_username(username: str | None, fallback: str | None) -> str:
    if username:
        return f"@{username}"
    if fallback:
        return fallback
    return "unknown-user"


def _chat_label(chat_type: str, title: str | None, fallback: str | None) -> str:
    if chat_type == ChatType.PRIVATE:
        return fallback or "private-chat"
    return title or fallback or chat_type


def _get_dependencies(context: ContextTypes.DEFAULT_TYPE) -> BotDependencies:
    deps = context.application.bot_data.get("deps")
    if not deps:
        raise RuntimeError("Bot dependencies not initialized")
    return deps


def build_application() -> Application:
    settings = load_settings()
    deps = BotDependencies(
        settings=settings,
        store=ContextStore(settings.storage_path),
        assistant=OpenAIAssistantClient(
            assistant_id=settings.assistant_id,
            api_key=settings.openai_api_key,
        ),
    )

    application = Application.builder().token(settings.telegram_token).build()
    application.bot_data["deps"] = deps

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text))
    application.add_handler(MessageHandler(~filters.TEXT, reply_unsupported))

    return application


async def reply_unsupported(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text("暂时只支持文本消息。")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    application = build_application()
    application.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
