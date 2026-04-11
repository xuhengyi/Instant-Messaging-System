import React, { useCallback, useRef, useState } from "react";
import { Input, Button, Layout, message, Space, Popover, Tag } from "antd";
import { EllipsisOutlined, ArrowLeftOutlined, PictureOutlined, PaperClipOutlined } from "@ant-design/icons";
import { Message, Conversation, conversationName, blankUser } from "../utils/types";
import styles from "./HomeLayout.module.css";
import MessageBubble from "./MessageBubble";
const { Header, Footer, Content } = Layout;
import { sendMessage } from "../utils/chat";
import { db } from "../utils/db";
import useRequest from "ahooks/lib/useRequest";
import { RepliedTextDisplay } from "./ReplyComponent";
import { ChatInfo } from "./ChatInfo";

interface PendingAttachment {
    name: string;
    dataUrl: string;
    mimeType: string;
    messageType: "image" | "file";
}

export interface ChatboxProps {
    userId: number;
    conversation?: Conversation;
    lastUpdateTime?: number;
    deleteMessage: (messageId: number) => Promise<void>
    setChatUpdate: (value: number) => void;
    token: string;
    isMobile?: boolean;
    onBack?: () => void;
}

const Chatbox: React.FC<ChatboxProps> = ({
    userId,
    conversation,
    lastUpdateTime,
    deleteMessage,
    setChatUpdate,
    token,
    isMobile,
    onBack,
}) => {
    const containsLink = (value: string) => /https?:\/\/\S+/.test(value);
    const [sending, setSending] = useState(false);
    const [inputValue, setInputValue] = useState("");
    const [replyMessageId, setReplyMessageId] = useState(0);
    const [showDrawer, setShowDrawer] = useState(false);
    const [pendingAttachment, setPendingAttachment] = useState<PendingAttachment | null>(null);
    const messageEndRef = useRef<HTMLDivElement>(null);
    const cachedMessagesRef = useRef<Message[]>([]);
    const messageRefs = useRef<(HTMLDivElement | null)[]>([]);
    const imageInputRef = useRef<HTMLInputElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    const readAttachment = async (file: File, messageType: "image" | "file") => {
        if (file.size > 1.5 * 1024 * 1024) {
            message.error("附件大小不能超过 1.5MB");
            return;
        }
        const reader = new FileReader();
        reader.onload = () => {
            setPendingAttachment({
                name: file.name,
                dataUrl: String(reader.result || ""),
                mimeType: file.type,
                messageType,
            });
        };
        reader.readAsDataURL(file);
    };

    const send = async () => {
        if (!conversation) return;
        const content = inputValue.trim();
        if (!content && !pendingAttachment) {
            message.error("消息内容不能为空");
            return;
        }
        const clientMessageId = `${conversation.conversationId}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
        const optimisticMessage: Message = {
            messageId: -Date.now(),
            conversationId: conversation.conversationId,
            senderId: userId,
            messageBody: content || pendingAttachment?.name || "",
            messageType: pendingAttachment?.messageType || (containsLink(content) ? "link" : "text"),
            metadata: pendingAttachment ? {
                name: pendingAttachment.name,
                dataUrl: pendingAttachment.dataUrl,
                mimeType: pendingAttachment.mimeType,
            } : undefined,
            createTime: Date.now(),
            updatedTime: Date.now(),
            replies: replyMessageId !== 0 ? replyMessageId : undefined,
            clientMessageId,
        };
        setSending(true);
        await db.addMessage(optimisticMessage);
        setChatUpdate(Date.now());
        try {
            const response = await sendMessage({
                userId,
                conversationId: conversation.conversationId,
                messageBody: content || pendingAttachment?.name || "",
                messageType: pendingAttachment?.messageType || (containsLink(content) ? "link" : "text"),
                metadata: pendingAttachment ? {
                    name: pendingAttachment.name,
                    dataUrl: pendingAttachment.dataUrl,
                    mimeType: pendingAttachment.mimeType,
                } : undefined,
                clientMessageId,
                replies: replyMessageId !== 0 ? replyMessageId : undefined,
            });
            await db.reconcileMessage(response.message);
            setInputValue("");
            setReplyMessageId(0);
            setPendingAttachment(null);
            setSending(false);
            setChatUpdate(Date.now());
        }
        catch (error) {
            await db.removeMessage(optimisticMessage.messageId);
            message.error("发送消息失败");
            setSending(false);
        }
    };

    const { data: messages } = useRequest(
        async () => {
            if (!conversation) return [];
            const curMessages = cachedMessagesRef.current;
            const newMessages = await db.getMessages(conversation.conversationId);
            cachedMessagesRef.current = newMessages;
            messageRefs.current = [];
            setTimeout(() => {
                messageEndRef.current?.scrollIntoView({
                    behavior: curMessages.length > 0 ? "smooth" : "instant",
                });
            }, 10);
            return cachedMessagesRef.current;
        },
        { refreshDeps: [conversation, lastUpdateTime] }
    );

    const setReplyMessage = (messageId: number) => {
        setReplyMessageId(messageId);
    };

    const getMessageById = useCallback((messageId?: number) => {
        if (messageId) {
            return messages?.find((message) => message.messageId === messageId);
        }
    }, [messages]);

    const getTextFromId = useCallback((messageId?: number) => getMessageById(messageId)?.messageBody, [getMessageById]);

    const getUsenameFromMessageId = useCallback((messageId?: number) => {
        const matched = getMessageById(messageId);
        return conversation?.members.find((one) => one.userId === matched?.senderId)?.username;
    }, [conversation, getMessageById]);

    const countReplied = useCallback((messageId: number) => {
        let count = 0;
        messages?.forEach((item) => {
            if (item.replies === messageId) {
                count++;
            }
        });
        return count;
    }, [messages]);

    const scrollToMessage = useCallback((messageId?: number) => {
        const messageRef = messageRefs.current.find((ref) => ref?.dataset.id === messageId?.toString());
        messageRef?.scrollIntoView({ behavior: "smooth" });
    }, []);

    const getSenderFromId = useCallback((senderId: number) => {
        const sender = conversation?.members.find((one) => one.userId === senderId);
        return sender ? sender : blankUser;
    }, [conversation]);

    const mentionMenu = conversation?.conversationType === "group" ? (
        <Space direction="vertical">
            {conversation.members.filter((member) => member.userId !== userId).map((member) => (
                <Button key={member.userId} size="small" onClick={() => setInputValue((prev) => `${prev}@${member.username} `)}>
                    @{member.username}
                </Button>
            ))}
        </Space>
    ) : null;

    return (
        <Layout style={{ display: isMobile && !conversation ? "none" : "flex" }}>
            <Header className={styles.header}>
                <div style={{ display: "flex", flexDirection: "row", justifyContent: "space-between" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: "20px", fontWeight: "bold" }}>
                        {isMobile && onBack && conversation && (
                            <ArrowLeftOutlined onClick={onBack} style={{ cursor: "pointer" }} />
                        )}
                        {conversationName(conversation, userId) || "请选择会话"}
                    </div>
                    <div style={{ display: "flex", alignItems: "center" }}>
                        {conversation && <EllipsisOutlined style={{ fontSize: "30px", fontWeight: "bold" }} onClick={() => setShowDrawer(true)} />}
                    </div>
                </div>
            </Header>
            <Content className={styles.content}>
                {conversation ? messages?.map((item, index) => (
                    <div
                        ref={(el) => {
                            messageRefs.current[index] = el;
                        }}
                        key={item.messageId}
                        data-id={item.messageId}
                        data-index={index}
                    >
                        <MessageBubble
                            sender={getSenderFromId(item.senderId)}
                            content={item.messageBody}
                            timestamp={item.createTime}
                            isMe={item.senderId === userId}
                            messageId={item.messageId}
                            messageType={item.messageType}
                            metadata={item.metadata}
                            setReplyMessage={setReplyMessage}
                            replyText={getTextFromId(item.replies)}
                            replyUserName={getUsenameFromMessageId(item.replies)}
                            replyCount={countReplied(item.messageId)}
                            jumpToReply={() => { scrollToMessage(item.replies); }}
                            conversation={conversation}
                            deleteMessage={deleteMessage}
                        />
                    </div>
                )) : (
                    <div style={{ color: "#6b7280", textAlign: "center", paddingTop: "15vh" }}>请选择一个会话开始聊天</div>
                )}
                <div ref={messageEndRef} />
            </Content>
            <Footer className={styles.footer}>
                {conversation && (
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: "100%" }}>
                        {pendingAttachment && (
                            <div style={{ alignSelf: "flex-start", marginBottom: 8 }}>
                                <Tag closable onClose={() => setPendingAttachment(null)}>
                                    {pendingAttachment.messageType === "image" ? "待发送图片" : "待发送文件"}：{pendingAttachment.name}
                                </Tag>
                            </div>
                        )}
                        {getTextFromId(replyMessageId) && (
                            <div style={{ alignSelf: "flex-start" }}>
                                <RepliedTextDisplay repliedText={getTextFromId(replyMessageId)!} repliedUsername={getUsenameFromMessageId(replyMessageId)!} clearRepliedText={() => { setReplyMessageId(0); }} />
                            </div>
                        )}
                        <div style={{ width: "100%", display: "flex", flexDirection: "row", justifyContent: "space-between" }}>
                            <Input.TextArea
                                style={{ flex: 1, marginRight: "10px", marginBottom: "15px" }}
                                value={inputValue}
                                onChange={(e) => setInputValue(e.target.value)}
                                onPressEnter={(e) => {
                                    if (!e.shiftKey && !e.ctrlKey) {
                                        e.preventDefault();
                                        e.stopPropagation();
                                        send();
                                    }
                                }}
                                rows={2}
                                autoSize={false}
                                readOnly={sending}
                                placeholder="输入消息，Shift+Enter 换行"
                            />
                            <Space direction="vertical">
                                <Space>
                                    <Popover content={mentionMenu} trigger="click">
                                        <Button disabled={conversation.conversationType !== "group"}>@</Button>
                                    </Popover>
                                    <Button icon={<PictureOutlined />} onClick={() => imageInputRef.current?.click()} />
                                    <Button icon={<PaperClipOutlined />} onClick={() => fileInputRef.current?.click()} />
                                </Space>
                                <Button
                                    style={{ marginBottom: "15px", height: "80%" }}
                                    type="primary"
                                    disabled={sending}
                                    loading={sending}
                                    onClick={send}
                                >
                                    发送(Enter)
                                </Button>
                            </Space>
                        </div>
                        <input ref={imageInputRef} type="file" accept="image/*" hidden onChange={(event) => {
                            const file = event.target.files?.[0];
                            if (file) {
                                readAttachment(file, "image");
                            }
                            event.target.value = "";
                        }} />
                        <input ref={fileInputRef} type="file" hidden onChange={(event) => {
                            const file = event.target.files?.[0];
                            if (file) {
                                readAttachment(file, "file");
                            }
                            event.target.value = "";
                        }} />
                    </div>
                )}
            </Footer>
            <ChatInfo setChatUpdate={setChatUpdate} token={token} messages={messages} deleteMessage={deleteMessage} showDrawer={showDrawer} setShowDrawer={setShowDrawer} conversation={conversation} userId={userId} />
        </Layout>
    );
};

export default Chatbox;
