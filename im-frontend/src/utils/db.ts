import Dexie, { UpdateSpec } from "dexie";
import { Message } from "./types";
import { pullMessages } from "./chat";

// 定义一个继承自Dexie的类，用于管理本地缓存在IndexedDB的数据
export class CachedData extends Dexie {
  messages!: Dexie.Table<Message, number>; // 定义一个Dexie表用于存储消息，以数字类型的ID作为主键
  // conversations: Dexie.Table<Conversation, number>; // 定义一个Dexie表用于存储消息，以数字类型的ID作为主键
  // activeConversationId: number | null;

  constructor() {
    super("CachedData"); // 指定数据库名称
    this.version(1).stores({
      messages: "&messageId,senderId,conversationId,createTime", // 定义消息表的结构，'&messageId' 表示messageId是主键，senderId, conversationId, createTime是索引
      // conversations: "&conversationId, conversationType", // 定义会话表的结构，'&conversationId' 表示conversationId是主键，conversationType是索引
    });
    // this.messages = this.table("messages"); // 获取到Dexie表实例
    // this.conversations = this.table("conversations"); // 获取到Dexie表实例
    // this.activeConversationId = null;
  }

  // 清空缓存中的所有数据
  async clearCachedData() {
    await this.messages.clear();
    // await this.conversations.clear();
  }

  // 从服务器拉取新消息 (用户消息链) 并更新本地缓存
  async pullMessages(userId: number) {
    const cachedMessages = await this.messages.toArray();
    const after = cachedMessages.reduce((max, message) => Math.max(max, message.updatedTime || message.createTime || 0), 0);
    const newMessages = await pullMessages({ userId, after}); // 从服务器获取更新的消息列表
    await this.messages.bulkPut(newMessages); // 使用bulkPut方法批量更新本地缓存
  }

  // 查询指定会话的所有消息
  async getMessages(conversationId: number) {
    return this.messages
      .where("conversationId")
      .equals(conversationId)
      .toArray();
  }

  // 添加一条消息（用于 ws ）
  async addMessage(message: Message){
    await this.messages.put(message);
  }

  async reconcileMessage(message: Message){
    if (message.clientMessageId) {
      const optimistic = (await this.messages.toArray()).find((item) => item.clientMessageId === message.clientMessageId && item.messageId < 0);
      if (optimistic) {
        await this.messages.delete(optimistic.messageId);
      }
    }
    await this.messages.put(message);
  }

  async removeMessage(messageId: number){
    await this.messages.delete(messageId);
  }

  /* // 回复数加一
  async addReplyCount(messageId: number){
    const repliedMessage = await this.messages.get(messageId);
    if(repliedMessage){
      if(repliedMessage.repliedCount){
        await this.messages.update(messageId, { repliedCount: repliedMessage.repliedCount+1 });
      }
      else{
        await this.messages.update(messageId, { repliedCount: 1 });
      }
    }
  } */

  // 从服务器拉取指定会话信息并更新本地缓存
  /* async pullConversations(userId: number) {
    const Conversations = await getConversations({ userId }); // 从服务器批量获取会话信息
    await this.conversations.bulkPut(Conversations); // 使用bulkPut方法批量更新本地缓存
  } */

  // 从服务器拉取新消息 (会话消息链) 并更新本地缓存
  /* async historyMessages(userId:number, conversationId: number) {
    const messages = await this.messages
      .where("conversation")
      .equals(conversationId)
      .sortBy("createTime"); // 获取本地缓存中最新的一条消息
    const latestMessage = messages[messages.length - 1];
    const after = latestMessage?.createTime; // 以最新消息的时间戳作为游标
    const newMessages = await historyMessages({ userId, conversationId, after: after }); // 从服务器获取更新的消息列表
    await this.messages.bulkPut(newMessages); // 使用bulkPut方法批量更新本地缓存
  } */

  // 批量删除本地会话
  /* async removeConversations(convIds: number[]) {
    await this.conversations.bulkDelete(convIds);
  } */

  // 根据新消息批量更新会话的未读计数
  /* async updateUnreadCounts(messages: Message[]) {
    const conversationIds = messages.map((message) => message.conversation);
    const uniqueConvIds = Array.from(new Set(conversationIds));

    // 批量获取会话
    const conversations = await this.conversations.bulkGet(uniqueConvIds);
    const updates: { key: number; changes: UpdateSpec<Conversation> }[] = [];

    // 准备批量更新操作
    conversations.forEach((conversation) => {
      if (conversation) {
        const unreadCount = conversation.unreadCount || 0;
        const newUnreadCount =
          unreadCount +
          messages.filter((message) => message.conversation === conversation.id)
            .length;
        if (conversation.id !== this.activeConversationId) {
          updates.push({
            key: conversation.id,
            changes: { unreadCount: newUnreadCount },
          });
        }
      }
    });

    // 执行批量更新
    await this.conversations.bulkUpdate(updates);
  } */

  // 清除会话的未读计数
  /* async clearUnreadCount(convId: number) {
    await this.conversations.update(convId, { unreadCount: 0 });
  } */

}

export const db = new CachedData(); // 创建CachedData实例
