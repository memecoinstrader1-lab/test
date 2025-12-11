interface Env {
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_SECRET_TOKEN?: string;
  OPENAI_API_KEY: string;
  OPENAI_MODEL: string;
}

const TELEGRAM_API_BASE = "https://api.telegram.org/bot";
const OPENAI_URL = "https://api.openai.com/v1/chat/completions";

export default {
  async fetch(request, env): Promise<Response> {
    if (request.method !== "POST") {
      return new Response("tg-ai-mod worker", { status: 200 });
    }

    if (!(await isTelegramRequestValid(request, env))) {
      return new Response("invalid secret token", { status: 401 });
    }

    let update: TelegramUpdate;
    try {
      update = (await request.json()) as TelegramUpdate;
    } catch (error) {
      console.error("Failed to parse Telegram update", error);
      return new Response("invalid payload", { status: 400 });
    }

    const incoming = extractMessage(update);
    if (!incoming) {
      return new Response("no message to handle", { status: 200 });
    }

    let aiReply: string;
    try {
      aiReply = await createAiReply(incoming.text, env, incoming.meta);
    } catch (error) {
      console.error("OpenAI call failed", error);
      await sendTelegramMessage(env, incoming.chatId, "抱歉，AI 暂时不可用，请稍后再试。", incoming.messageId);
      return new Response("openai error", { status: 502 });
    }

    await sendTelegramMessage(env, incoming.chatId, aiReply, incoming.messageId);
    return new Response("ok", { status: 200 });
  },
} satisfies ExportedHandler<Env>;

async function isTelegramRequestValid(request: Request, env: Env): Promise<boolean> {
  if (!env.TELEGRAM_SECRET_TOKEN) {
    return true;
  }

  const header = request.headers.get("x-telegram-bot-api-secret-token");
  return header === env.TELEGRAM_SECRET_TOKEN;
}

async function createAiReply(prompt: string, env: Env, meta: MessageMeta): Promise<string> {
  const systemPrompt = buildSystemPrompt(meta);
  const response = await fetch(OPENAI_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${env.OPENAI_API_KEY}`,
    },
    body: JSON.stringify({
      model: env.OPENAI_MODEL,
      messages: [
        { role: "system", content: systemPrompt },
        { role: "user", content: prompt },
      ],
      temperature: 0.7,
      max_tokens: 600,
    }),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    throw new Error(`OpenAI API error: ${response.status} ${errorBody}`);
  }

  const data = (await response.json()) as OpenAIChatCompletionResponse;
  const choice = data.choices?.[0]?.message?.content?.trim();
  if (!choice) {
    throw new Error("OpenAI returned empty response");
  }

  return choice;
}

async function sendTelegramMessage(
  env: Env,
  chatId: number,
  text: string,
  replyTo?: number,
): Promise<void> {
  const url = `${TELEGRAM_API_BASE}${env.TELEGRAM_BOT_TOKEN}/sendMessage`;
  const payload: TelegramSendMessagePayload = {
    chat_id: chatId,
    text,
  };

  if (replyTo) {
    payload.reply_to_message_id = replyTo;
  }

  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    console.error("Failed to send message to Telegram", response.status, errorBody);
  }
}

function extractMessage(update: TelegramUpdate): IncomingMessage | null {
  const message = update.message ?? update.edited_message ?? update.channel_post;
  if (!message) {
    return null;
  }

  const text = message.text ?? message.caption;
  if (!text) {
    return null;
  }

  return {
    chatId: message.chat.id,
    messageId: message.message_id,
    text,
    meta: {
      userName: message.from?.username,
      chatType: message.chat.type,
    },
  };
}

function buildSystemPrompt(meta: MessageMeta): string {
  const scope = meta.chatType === "private" ? "私聊" : "群聊";
  const user = meta.userName ? `@${meta.userName}` : "用户";
  return `你是一名部署在 Telegram 上的中文 AI 助手，正位于${scope}中，用户身份为 ${user}。请提供准确、友好的回答，并保持简洁。`;
}

// --- Types ---

type MessageMeta = {
  userName?: string;
  chatType?: string;
};

type IncomingMessage = {
  chatId: number;
  messageId: number;
  text: string;
  meta: MessageMeta;
};

type TelegramUpdate = {
  update_id: number;
  message?: TelegramMessage;
  edited_message?: TelegramMessage;
  channel_post?: TelegramMessage;
};

type TelegramMessage = {
  message_id: number;
  text?: string;
  caption?: string;
  from?: {
    id: number;
    is_bot: boolean;
    first_name?: string;
    username?: string;
  };
  chat: {
    id: number;
    type: string;
    title?: string;
    username?: string;
    first_name?: string;
  };
};

type TelegramSendMessagePayload = {
  chat_id: number;
  text: string;
  reply_to_message_id?: number;
};

type OpenAIChatCompletionResponse = {
  choices: Array<{
    message?: {
      role: string;
      content?: string;
    };
  }>;
};
