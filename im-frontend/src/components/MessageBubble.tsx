import React, { useMemo, useState } from "react";
import styles from "./MessageBubble.module.css";
import { Avatar, Popover, Button } from "antd";
import { User, Conversation } from "../utils/types";
import { RepliedTextDisplayBubble, replyButton } from "./ReplyComponent";

export interface MessageBubbleProps {
  sender: User | undefined;
  content: string;
  timestamp: number;
  messageId: number;
  isMe: boolean;
  messageType?: "text" | "image" | "file" | "link" | "system";
  metadata?: Record<string, any>;
  setReplyMessage: (messageId: number) => void;
  jumpToReply: () => void;
  replyText?: string;
  replyUserName?: string;
  replyCount?: number;
  conversation?: Conversation;
  deleteMessage: (messageId: number) => Promise<void>
}

const highlightMentions = (content: string) => {
  const tokens = content.split(/(@[A-Za-z0-9_\-\u4e00-\u9fa5]+)/g);
  return tokens.map((token, index) => (
    token.startsWith("@") ? <span key={`${token}-${index}`} style={{ color: "#173187", fontWeight: 600 }}>{token}</span> : <React.Fragment key={`${token}-${index}`}>{token}</React.Fragment>
  ));
};

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  sender,
  content,
  timestamp,
  isMe,
  messageId,
  messageType = "text",
  metadata,
  setReplyMessage,
  replyText,
  replyUserName,
  replyCount,
  jumpToReply,
  conversation,
  deleteMessage,
}) => {
  const formattedTime = new Date(timestamp).toLocaleTimeString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const [popOverOpen, setPopOverOpen] = useState(false);

  const renderedContent = useMemo(() => {
    if (messageType === "system") {
      return <div style={{ textAlign: "center", color: "#6b7280" }}>{content}</div>;
    }
    if (messageType === "image" && metadata?.dataUrl) {
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <img src={metadata.dataUrl} alt={metadata.name || "image"} style={{ maxWidth: 240, borderRadius: 12 }} />
          {content && content !== metadata.name && <div>{highlightMentions(content)}</div>}
        </div>
      );
    }
    if (messageType === "file" && metadata?.dataUrl) {
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <a href={metadata.dataUrl} download={metadata.name || content} style={{ fontWeight: 600 }}>
            {metadata.name || content}
          </a>
          <span style={{ color: "#6b7280", fontSize: "12px" }}>{metadata.mimeType || "文件"}</span>
        </div>
      );
    }
    if ((messageType === "link" || content.includes("http://") || content.includes("https://")) && metadata?.preview) {
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div>{highlightMentions(content)}</div>
          <a href={metadata.preview.url} target="_blank" rel="noreferrer" style={{ display: "block", border: "1px solid #dbe4ff", borderRadius: 12, padding: 10, backgroundColor: "#f8fbff" }}>
            <div style={{ fontWeight: 600 }}>{metadata.preview.title}</div>
            <div style={{ color: "#6b7280", fontSize: 12 }}>{metadata.preview.host}</div>
          </a>
        </div>
      );
    }
    return <div>{highlightMentions(content)}</div>;
  }, [content, messageType, metadata]);

  if (messageType === "system") {
    return (
      <div style={{ display: "flex", justifyContent: "center", margin: "12px 0" }}>
        <div style={{ padding: "6px 12px", backgroundColor: "#eef2ff", borderRadius: 999, color: "#6b7280", fontSize: 13 }}>
          {content}
        </div>
      </div>
    );
  }

  return (
    <div className={`${styles.container} ${isMe ? styles.me : styles.others}`}>
      <div style={{ display: "flex", justifyContent: "space-between", margin: "5px", maxWidth: "80%", flexDirection: isMe ? "row-reverse" : "row" }}>
        <div className={styles.sender} style={{ marginLeft: isMe ? "10px" : "0", marginRight: isMe ? "0" : "10px" }}>
          {sender?.username}
        </div>
        <div className={styles.time} style={{ marginTop: "5px" }}>
          @ {formattedTime}
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: isMe ? "row-reverse" : "row", gap: "8px" }}>
        <div>
          <Avatar src={sender?.avatar} size={35} />
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ alignSelf: isMe ? "flex-end" : "flex-start", display: "flex", flexDirection: isMe ? "row" : "row-reverse", gap: "8px" }}>
            <div style={{ alignContent: "center", marginTop: "8px" }}>
              {conversation?.conversationType === "group" ? (
                <Popover
                  placement={isMe ? "leftTop" : "rightTop"}
                  content={conversation?.members
                    .filter((member) => timestamp <= (conversation?.readIndex[member.userId] ?? 0))
                    .map((member) => (
                      <div key={member.userId} style={{ display: "flex", alignItems: "center" }}>
                        <Avatar size={24} src={member.avatar} style={{ margin: "6px" }} />
                        <span style={{ padding: "7px" }}>{member.username}</span>
                      </div>
                    ))}>
                  <a style={{ color: "gray", fontSize: "90%" }}>已读成员列表</a>
                </Popover>
              ) : (isMe ? (
                <div style={{ color: "gray", fontSize: "90%" }}>
                  {timestamp > (conversation?.readIndex?.[
                    conversation.members
                      .filter((member) => member.userId !== sender?.userId)
                      .map((member) => member.userId)[0]
                  ] ?? 0) ? "未读" : "已读"}
                </div>
              ) : <div />)}
            </div>
            <Popover placement="bottom" content={replyButton({ setReplyMessage, closePopOver: () => setPopOverOpen(false), messageId, replyCount, deleteMessage, canDelete: isMe })} open={popOverOpen} onOpenChange={setPopOverOpen}>
              <div className={`${styles.bubble} ${isMe ? styles.meBubble : styles.othersBubble}`}>
                {renderedContent}
              </div>
            </Popover>
          </div>
          <div style={{ alignSelf: isMe ? "flex-end" : "flex-start" }}>
            {replyText && replyUserName && <RepliedTextDisplayBubble repliedUsername={replyUserName} repliedText={replyText} jumpToReply={jumpToReply}></RepliedTextDisplayBubble>}
          </div>
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
