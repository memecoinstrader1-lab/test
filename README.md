# Telegram AI Mod Cloudflare Worker

## 项目简介
该 Worker 运行在 Cloudflare Workers 上，用于承接 Telegram Bot 的 Webhook 请求，将用户消息转发给 OpenAI 微调模型处理，并把回复发送回原群聊或私聊。整条链路均运行在边缘节点，延迟低、无需自管服务器。

## 架构流程
1. Telegram 将群聊/私聊消息通过 Webhook POST 到 Worker。
2. Worker 校验可选的 `X-Telegram-Bot-Api-Secret-Token`，确保来源安全。
3. 解析文本后调用 OpenAI Chat Completions（使用微调模型）。
4. 拿到回复后通过 Telegram `sendMessage` 接口原路返回相同 chat。

```
Telegram -> Cloudflare Worker -> OpenAI -> Cloudflare Worker -> Telegram
```

## 运行配置
在 Cloudflare Dashboard 或 `wrangler` 中设置以下变量：

| 变量 | 说明 |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | 你的 Telegram Bot Token |
| `TELEGRAM_SECRET_TOKEN` | （可选）Webhook 校验用的自定义 token |
| `OPENAI_API_KEY` | OpenAI API Key |
| `OPENAI_MODEL` | 微调模型 ID，例如 `ft:gpt-4o-mini-2024-07-18:org:custom` |

`wrangler.toml` 默认提供 `OPENAI_MODEL` 的示例值，请替换为真实 ID。

## 本地开发
```bash
npm install
npm run dev
```
启动后，使用 [Cloudflare Tunnel](https://developers.cloudflare.com/workers/cli-wrangler/tunnel/) 或 [ngrok](https://ngrok.com/) 将本地端点暴露给 Telegram。

## 部署
```bash
npm run deploy
```
部署完成后，Worker URL 可在 Cloudflare 控制台或 `wrangler deploy` 输出中查看。

## Telegram Webhook 绑定
```bash
curl -X POST https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook \\
  -d \"url=https://<worker-url>/\" \\
  -d \"secret_token=<TELEGRAM_SECRET_TOKEN>\"
```
完成绑定后即具备接收群聊/私聊消息并调用 AI 的第一版能力。