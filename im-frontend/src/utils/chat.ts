import { useEffect } from "react";
import { Conversation, Message } from "./types";
import { request, wrapQueryString } from "./network";

const resolveWebsocketUrl = () => {
  if (process.env.NEXT_PUBLIC_WEBSOCKET_URL) {
    return process.env.NEXT_PUBLIC_WEBSOCKET_URL;
  }
  if (process.env.NEXT_PUBLIC_BACKEND_URL) {
    return process.env.NEXT_PUBLIC_BACKEND_URL.replace(/^http/, "ws").replace(/\/$/, "") + "/ws";
  }
  if (typeof window !== "undefined") {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const port = window.location.port === "3000" ? "8000" : window.location.port;
    return `${protocol}://${window.location.hostname}${port ? `:${port}` : ""}/ws`;
  }
  return "ws://127.0.0.1:8000/ws";
};

export interface SendMessageArgs {
  userId: number;
  conversationId: number;
  messageBody: string;
  messageType?: "text" | "image" | "file" | "link";
  metadata?: Record<string, any>;
  clientMessageId?: string;
  replies?: number;
}

export interface PullMessagesArgs {
  userId: number;
  conversationId?: number;
  after?: number;
  limit?: number;
}

export interface GetConversationsArgs {
  userId: number;
}

export interface JoinConversationsArgs {
  userId: number;
  conversationId: number;
}

export interface LeaveConversationsArgs {
  conversationId: number;
  userId: number;
}

export interface MarkReadArgs {
  userId: number;
  conversationId: number;
  readIndex: number;
}

export interface DeleteMessageArgs {
  userId: number;
  messageId: number;
}

// 向服务器添加一条消息
export async function sendMessage({
  userId,
  conversationId,
  messageBody,
  messageType,
  metadata,
  clientMessageId,
  replies
}: SendMessageArgs) {
  const baseRequest = {
    userId,
    conversationId,
    messageBody,
    messageType,
    metadata,
    clientMessageId: clientMessageId || `${conversationId}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
  };
  const data = await request(
        //"http://127.0.0.1:4523/m1/4182071-0-default/message/send",
        "/api/message/send",
        "POST",
        true,
        userId,
        replies ? {...baseRequest, replyToId: replies} : baseRequest,
    );
  return data;
}

// 从服务器获取消息列表
export async function pullMessages({
  userId,
  conversationId,
  after,
  limit,
}: PullMessagesArgs) {
  const messages: Message[] = [];
  while (true) {
    // 使用循环来处理分页，直到没有下一页
    const data = await request(
      wrapQueryString(
        //"http://127.0.0.1:4523/m1/4182071-0-default/message/pull",
            "/api/message/pull",
        {
          userId,
          conversationId,
          after,
          limit
        }
      ),
        "GET",
        true,
        userId
    );
    data.messages.forEach((item: Message) => messages.push(item)); // 将获取到的消息添加到列表中
    if (!data.hasNext) break; // 如果没有下一页，则停止循环
    after = messages[messages.length - 1].updatedTime || messages[messages.length - 1].createTime; // 更新游标为最后一条消息的时间戳，用于下轮查询
  }
  return messages;
}

export async function deleteServerMessage({
  userId,
  messageId,
}: DeleteMessageArgs) {
  await request(
    "/api/message/delete",
    "POST",
    true,
    userId,
    { messageId }
  );
}

// 从服务器查询会话列表
export async function getConversations({
    userId
}: GetConversationsArgs) {
    const data = await request(
        wrapQueryString(
            "/api/conversation/list",
            { userId }
        ),
        "GET",
        true,
        userId
    );
    return data.conversations as Conversation[];
}

export async function joinConversation({
    userId,
    conversationId,
}: JoinConversationsArgs) {
    await request(
        "/api/conversation/join",
        "POST",
        true,
        userId,
        {
            userId,
            conversationId
        }
    );
}

export async function markRead({
  userId,
  conversationId,
  readIndex,
}: MarkReadArgs) {
  await request(
    "/api/conversation/markread",
    "POST",
    true,
    userId,
    {
      userId,
      conversationId,
      readIndex
    }
  );
}

// 使用React的useEffect钩子来监听WebSocket消息
export const useMessageListener = (
  fn: (wsmessage: any, activeChat:number,conversations:Conversation[]) => void,
  jwtToken: string,
  activeChat:number,
  conversations:Conversation[],
  onReady?: () => void,
) => {
  useEffect(() => {
    let ws: WebSocket | null = null;
    let closed = false;

    const connect = () => {
      if (!jwtToken) {
        return;
      }
      ws = new WebSocket(resolveWebsocketUrl()+`/?user_jwt=${jwtToken}`);

      ws.onopen = () => {
        console.log("WebSocket Connected");
      };

      ws.onmessage = async (event) => {
        if (event.data) {
          const data = JSON.parse(event.data);
          if (data.type === "session.ready") {
            onReady?.();
          }
          else if (data.type === "message.created" || data.type === "message.updated" || data.type === "message.deleted") {
            fn({ type: "message", message: data.message },activeChat,conversations);
          }
          else if (data.type === "conversation.read") {
            fn({
              type: "read",
              message: {
                conversationId: data.conversationId,
                userId: data.userId,
                readIndex: data.readAt ? new Date(data.readAt).getTime() : Date.now(),
              },
            }, activeChat, conversations);
          }
          else if (data.type?.startsWith("conversation.") || data.type?.startsWith("contact.")) {
            fn(data, activeChat, conversations);
          }
        }
      };

      ws.onclose = () => {
        console.log("WebSocket Disconnected");
        if (!closed) {
          console.log("Attempting to reconnect...");
          setTimeout(() => {
            connect(); // 当WebSocket连接关闭时，尝试重新连接
          }, 1000);
        }
      };
    };

    connect();

    return () => {
      if (ws) {
        closed = true;
        ws.close(); // 组件卸载时关闭WebSocket连接
      }
    };
  }, [jwtToken, fn, activeChat, conversations, onReady]); // 当前用户或回调函数(fn)变化时，重新执行Effect
};
