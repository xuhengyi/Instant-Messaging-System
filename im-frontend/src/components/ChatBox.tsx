import React, { useCallback, useEffect, useRef, useState } from "react";
import { Input, Button, Layout, message, Row, Col } from "antd";
import { EllipsisOutlined} from "@ant-design/icons";
import { Message, Conversation, conversationName, blankUser } from "../utils/types";
import styles from "./HomeLayout.module.css";
import MessageBubble from "./MessageBubble";
const { Header, Footer, Content } = Layout;
import { sendMessage } from "../utils/chat";
import { db } from "../utils/db";
import useRequest from "ahooks/lib/useRequest";
import { RepliedTextDisplay } from "./ReplyComponent";
import ChatHistory from "./ChatHistory";
import { ChatInfo } from "./ChatInfo";

export interface ChatboxProps {
    userId: number;
    conversation?: Conversation; // 当前选中的会话 (可能为空)
    lastUpdateTime?: number; // 本地消息数据最后更新时间，用于触发该组件数据更新
    deleteMessage: (messageId: number) => Promise<void>
    setChatUpdate: (value: number) => void;
    token: string;
}

const Chatbox: React.FC<ChatboxProps> = ({
    userId,
    conversation,
    lastUpdateTime,
    deleteMessage,
    setChatUpdate,
    token
}) => {
    const [sending, setSending] = useState(false); // 控制发送按钮的状态
    const [inputValue, setInputValue] = useState(""); // 控制输入框的值
    const [replyMessageId, setReplyMessageId] = useState(0); // 回复消息
    const messageEndRef = useRef<HTMLDivElement>(null); // 指向消息列表末尾的引用，用于自动滚动
    const cachedMessagesRef = useRef<Message[]>([]); // 使用ref存储组件内缓存的消息列表
    const messageRefs = useRef<(HTMLDivElement | null)[]>([]);//用于滚动
    const [showDrawer, setShowDrawer] = useState(false);

    /*// test
    const [history, setHistory] = useState(false); // chat history
    const openHistory = () => {
        setHistory(true);
    };
    const closeHistory = () => {
        setHistory(false);
    };*/

    const send = async () => {
        if (!conversation) return;
        if (!inputValue) {
            message.error("消息内容不能为空");
            return;
        }
        const content = inputValue.trim();
        const request = {
            userId,
            conversationId: conversation.conversationId,
            messageBody: content
        };
        setSending(true);
        try {
            await sendMessage(
                (replyMessageId !== 0) ? { ...request, replies: replyMessageId } : request
            );
            setInputValue(""); // 清空输入框
            setSending(false); // 发送完成后恢复发送按钮状态
            setReplyMessageId(0); // 取消回复状态
        }
        catch (error) {
            message.error("发送消息失败");
            setSending(false); // 发送失败后恢复发送按钮状态
        }
    };

    // 使用ahooks的useRequest钩子从IndexedDB异步获取消息数据，依赖项为lastUpdateTime
    const { data: messages } = useRequest(
        async () => {
            if (!conversation) return [];
            const curMessages = cachedMessagesRef.current;
            const newMessages = await db.getMessages(conversation.conversationId); // 从本地数据库获取当前会话的所有消息
            cachedMessagesRef.current = newMessages.filter(message => !message.isDeleted);
            messageRefs.current = [];
            // 设置定时器以确保滚动操作在数据更新后执行
            setTimeout(() => {
                messageEndRef.current?.scrollIntoView({
                    behavior: curMessages.length > 0 ? "smooth" : "instant", // 根据消息数量选择滚动方式 (平滑滚动 / 瞬间跳转)
                });
            }, 10);
            return cachedMessagesRef.current; // 返回更新后的消息列表
        },
        { refreshDeps: [conversation, lastUpdateTime] }
    );

    const setReplyMessage = (messageId: number) => {
        setReplyMessageId(messageId);
    };

    const getTextFromId = useCallback(
        (messageId?: number) => {
            if (messageId) {
                return messages?.find(message => message.messageId === messageId)?.messageBody;
            }
        }, [messages]);

    const getUsenameFromMessageId = useCallback(
        (messageId?: number) => {
            if (messageId) {
                const message = messages?.find(message => message.messageId === messageId);
                return conversation?.members.find((one) => one.userId === message?.senderId)?.username;
            }
        }, [messages, conversation]);

    const countReplied = useCallback(
        (messageId: number) => {
            let count = 0;
            messages?.forEach(message => {
                if (message.replies === messageId) {
                    count++;
                }
            });
            return count;
        }, [messages]);

    const scrollToMessage = useCallback(
        (messageId?: number) => {
            const messageRef = messageRefs.current.find(ref => ref?.dataset.id === messageId?.toString());
            // 如果找到了，滚动到该消息
            messageRef?.scrollIntoView({ behavior: "smooth" });
        }, [messageRefs]
    );

    const getSenderFromId = useCallback((userId: number) =>{
        const sender = conversation?.members.find((one) => one.userId === userId);
        return sender ? sender : blankUser;
    }, [conversation]);

    return (
        <Layout>
            <Header className={styles.header}>
                <div style={{ display: "flex", flexDirection: "row", justifyContent: "space-between" }}>
                    <div style={{ fontSize: "20px", fontWeight: "bold" }}>
                        {conversationName(conversation, userId)}
                    </div>
                    <div style={{display: "flex", alignItems: "center"}}>
                        {conversation && <EllipsisOutlined style={{fontSize: "30px", fontWeight: "bold"}} onClick={()=>setShowDrawer(true)}/>}
                    </div>
                </div>
            </Header>
            <Content className={styles.content}>
                {messages?.map((item, index) => (
                    <div ref={(el) => (messageRefs.current.push(el))} key={item.messageId} data-id={item.messageId} data-index={index}>
                        <MessageBubble
                            sender={getSenderFromId(item.senderId)}
                            content={item.messageBody}
                            timestamp={item.createTime}
                            isMe={item.senderId === userId}
                            messageId={item.messageId}
                            setReplyMessage={setReplyMessage}
                            replyText={getTextFromId(item.replies)}
                            replyUserName={getUsenameFromMessageId(item.replies)}
                            replyCount={countReplied(item.messageId)}
                            jumpToReply={() => { scrollToMessage(item.replies); }}
                            conversation={conversation}
                            deleteMessage={deleteMessage}
                        />
                    </div> // 渲染每条消息为MessageBubble组件
                ))}
                <div ref={messageEndRef} /> {/* 用于自动滚动到消息列表底部的空div */}
            </Content>
            <Footer className={styles.footer}>
                {conversation && (
                    <>
                        <div style={{ display: "flex", flexDirection: "column", alignItems: "center",width:"100%"}}>
                            {getTextFromId(replyMessageId) && <div style={{alignSelf: "flex-start"}}><RepliedTextDisplay repliedText={getTextFromId(replyMessageId)!} repliedUsername={getUsenameFromMessageId(replyMessageId)!} clearRepliedText={() => { setReplyMessageId(0); }}/></div>}
                            <div style={{width:"100%", display: "flex", flexDirection: "row", justifyContent: "space-between" }}>
                                <Input.TextArea
                                    style={{ flex: 1, marginRight: "10px", marginBottom: "15px" }}
                                    value={inputValue}
                                    onChange={(e) => setInputValue(e.target.value)}
                                    onPressEnter={(e) => {
                                        // 按下Enter键时发送消息，除非同时按下了Shift或Ctrl
                                        if (!e.shiftKey && !e.ctrlKey) {
                                            e.preventDefault(); // 阻止默认事件
                                            e.stopPropagation(); // 阻止事件冒泡
                                            send();
                                        }
                                    }}
                                    rows={2}
                                    autoSize={false} // 关闭自动调整大小
                                    readOnly={sending} // 当正在发送消息时，设置输入框为只读
                                />
                                <Button
                                    style={{ marginBottom: "15px",height: "80%", }}
                                    type="primary"
                                    disabled={sending} // 当正在发送消息时，禁用按钮
                                    loading={sending} // 显示加载中状态
                                    onClick={send} // 点击时调用发送消息函数
                                >
                                    发送(Enter)
                                </Button>
                            </div>
                        </div>


                    </>)}
            </Footer>
            <ChatInfo setChatUpdate={setChatUpdate} token={token} messages={messages} deleteMessage={deleteMessage} showDrawer={showDrawer} setShowDrawer={setShowDrawer}conversation={conversation}userId={userId}/>
        </Layout>
    );
};

export default Chatbox;