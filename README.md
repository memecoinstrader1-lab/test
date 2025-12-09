# Telegram AI Mod Bot

一个简单的 Telegram 机器人示例：把群聊或私聊里收到的文本消息转发给 OpenAI Assistants API，然后把模型回复再发回原来的对话。机器人会：

- 记录每个 **Telegram 会话（chat）** 的上下文，使用 OpenAI 线程保持多轮对话。
- 在发给 Assistant 的内容里包含消息来源用户名，方便模型识别是谁发言。

## 快速开始

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```
2. **配置环境变量**（可复制 `.env.example` 后自行填入）。至少需要：
   - `TELEGRAM_BOT_TOKEN`：在 BotFather 创建机器人后得到的 token。
   - `OPENAI_API_KEY`：可访问 Assistants API 的 OpenAI key。
   - `OPENAI_ASSISTANT_ID`：已在 OpenAI 平台创建好的 assistant ID。
3. **启动机器人**
   ```bash
   python -m bot.main
   ```

运行后，机器人会使用轮询的方式监听消息。将机器人加入群组或者直接私聊即可开始对话。

## 文件结构

- `bot/main.py`：Telegram 事件循环与消息处理逻辑。
- `bot/openai_client.py`：对 OpenAI Assistants API 的轻量封装。
- `bot/context_store.py`：简易 JSON 存储，用于保存 chat → thread 的映射。
- `bot/config.py`：加载环境变量与配置。
- `data/session_store.json`：默认会在首次运行时创建，用于保存上下文。

## 常见自定义

- **改用 Webhook**：目前示例使用 `run_polling`，如果需要部署到服务器，可根据 python-telegram-bot 文档替换为 Webhook。
- **消息过滤**：当前仅处理纯文本，其他消息类型会提示“暂时只支持文本消息”，可根据需要扩展。
- **多 Assistant 支持**：若想按照群组或命令切换不同 assistant，可扩展 `ContextStore` 记录更多元数据。

## 故障排查

- 确保 OpenAI 账户具有 Assistants API 权限。
- 如果上游模型处理时间较长，`bot/openai_client.py` 中的轮询间隔与超时时间可以按需调整。
- Telegram 机器人需要保持在线运行，可使用 `systemd`、`supervisor` 或 Docker 来守护进程。
