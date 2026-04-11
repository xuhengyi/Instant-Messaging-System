export interface User {
    userId: number;             // user id
    username: string;           // username
    avatar: string;             // avatar url
    displayName?: string;
    role?: string;
    readIndex?: number;
    isAdmin?: boolean;
}

export const blankUser = {userId: 0, username: "blank", avatar: ""} as User;

export interface Message {
    messageId: number;         // 消息ID
    conversationId: number;    // 会话ID
    senderId: number;          // 发送者ID
    messageType?: "text" | "image" | "file" | "link" | "system";
    clientMessageId?: string;
    messageBody: string;       // 消息内容
    metadata?: Record<string, any>;
    createTime: number;        // 时间戳
    updatedTime?: number;
    replies?: number;          // 回复的消息的 ID
    repliedCount?: number;     // 被回复的数量
    isDeleted?: boolean;       // 用于删除聊天记录
    isEdited?: boolean;
}

export interface Conversation {
    conversationId: number;                     // 会话ID
    conversationName: string;                   // 会话名称
    conversationType: "group" | "private";      // 会话类型：群聊或私聊
    readIndex: { [userId: number]: number };    // 已读时间戳
    members: User[];                            // 会话成员列表
    unRead?: number;                            // 未读计数
    lastMessage?: Message;                      // 最后一条消息
    notices?: Notice[];                         // 历史群公告
    owner?: number;                             // 群主ID
    description?: string;
    isDiscoverable?: boolean;
    memberCount?: number;
    preferences?: {
        isPinned?: boolean;
        isMuted?: boolean;
        isArchived?: boolean;
    };
}

export interface DiscoverableConversation {
    conversationId: number;
    conversationName: string;
    description?: string;
    memberCount: number;
    ownerId?: number;
    hasPendingRequest?: boolean;
}

export const conversationName = (conversation: Conversation | undefined, userId: number) => {
    if (conversation) {
        return conversation.conversationType === "group" ?
            conversation.conversationName :  // group chat
            conversation.members.filter(    // private chat: show friend's username
                (user: User) => {
                    return userId !== user.userId; // the other user
                }
            )[0].username;
    }
};

export interface Notice {
    text: string;
    createdTime: number;
}
