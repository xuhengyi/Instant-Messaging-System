import React, { useState } from "react";
import styles from "./MessageBubble.module.css";
import { Space, Avatar, Popover, Button } from "antd";
import { User, Conversation } from "../utils/types";
import { RepliedTextDisplayBubble, replyButton } from "./ReplyComponent";

export interface MessageBubbleProps {
  sender: User | undefined; // 消息发送者
  content: string; // 消息内容
  timestamp: number; // 消息时间戳
  messageId: number;
  isMe: boolean; // 判断消息是否为当前用户发送
  setReplyMessage: (messageId: number) => void;
  jumpToReply: () => void;
  replyText?: string;
  replyUserName?: string;
  replyCount?: number;
  conversation?: Conversation;
  deleteMessage: (messageId: number) => Promise<void>
}
// 消息气泡组件
export const MessageBubble: React.FC<MessageBubbleProps> = ({
  sender,
  content,
  timestamp,
  isMe,
  messageId,
  setReplyMessage,
  replyText, //待加
  replyUserName,
  replyCount, //考虑在哪里加上
  jumpToReply,
  conversation,
  deleteMessage,
}) => {
  // 格式化时间戳为易读的时间格式
  const formattedTime = new Date(timestamp).toLocaleTimeString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const [popOverOpen, setPopOverOpen] = useState(false);
  const handlePopOverOpenChange = (newOpen: boolean) => {
    setPopOverOpen(newOpen);
  };
  const closePopOver = () => {
    setPopOverOpen(false);
  };

  /*if (replyCount && replyCount > 0) {
    content += "| repliedCount: " + replyCount;
  }*/

  return (
    <div className={`${styles.container} ${isMe ? styles.me : styles.others}`}>
      {/* 根据消息发送者显示不同的气泡样式 */}
      <div style={{ display: "flex", justifyContent: "space-between", margin: "5px", maxWidth: "80%", flexDirection: isMe ? "row-reverse" : "row" }}>
        <div className={styles.sender} style={{ marginLeft: isMe ? "10px" : "0", marginRight: isMe ? "0" : "10px"}}>
          {sender?.username}
        </div>
        <div className={styles.time}style={{marginTop:"5px"}}>
          @ {formattedTime} {/* 显示发送者和消息时间 */}
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: isMe ? "row-reverse" : "row", gap: "8px" }}>
            <div>
              <Avatar src={sender?.avatar} size={35} />
            </div>
            <div style={{ display: "flex", flexDirection: "column"}}>
            <div style={{alignSelf: isMe? "flex-end" : "flex-start", display: "flex", flexDirection: isMe ? "row" : "row-reverse", gap: "8px" }}>
              {<div style={{alignContent: "center", marginTop: "8px"}}>
                  {conversation?.conversationType === "group" ? (
                    // 群聊显示已读列表
                <Popover
                  placement={isMe ? "leftTop" : "rightTop"}
                      content={conversation?.members
                        .filter(member => timestamp <= conversation?.readIndex[member.userId])
                        .map(member => (
                          <div key={ member.userId} style={{  display: "flex", alignItems: "center" }}>
                                    <Avatar size={24} src={member.avatar} style={{ margin: "6px" }} />
                                    <span style={{ padding: "7px"}}>{member.username}</span>
                                </div>))}>
                            <a style={{ color: "gray", fontSize: "90%"}}>已读成员列表</a>
                    </Popover>
                   ) : (isMe ? (
                  // 私聊判断对方是否已读
                <div style={{ color: "gray", fontSize: "90%" }}>
                  {timestamp > (conversation?.readIndex?.[
                    conversation.members
                      .filter(member => member.userId !== sender?.userId)
                      .map(member => member.userId)[0]
                  ] ?? 0) ? "未读" : "已读"}
                </div>) : (<div></div>)
              )}
            </div>}
              <Popover placement="bottom" content={replyButton({ setReplyMessage, closePopOver, messageId,replyCount,deleteMessage })} open={popOverOpen} onOpenChange={handlePopOverOpenChange}>
                <div className={`${styles.bubble} ${isMe ? styles.meBubble : styles.othersBubble}`}>
              {content}{/* 显示消息内容 */}
                </div>
              </Popover>
            </div>
            <div style={{alignSelf: isMe? "flex-end" : "flex-start"}}>
            {replyText && replyUserName && <RepliedTextDisplayBubble repliedUsername={replyUserName} repliedText={replyText} jumpToReply={jumpToReply}  ></RepliedTextDisplayBubble>}
            </div>
            </div>
      </div>
    </div>
  );
};

export default MessageBubble;
