import { Input, Button, Layout, Flex, Divider, FloatButton, List, Alert, Popover, Avatar, Badge, Space, Tag, Empty, Modal } from "antd";
import { UserOutlined, PlusCircleOutlined, TeamOutlined, PushpinOutlined, BellOutlined, InboxOutlined } from "@ant-design/icons";
import { useState, useEffect, ChangeEvent, useCallback, useMemo } from "react";
import type { SearchProps } from "antd/es/input/Search";
import { useRouter } from "next/router";
import { useSearchParams } from "next/navigation";
import { useSelector, useDispatch } from "react-redux";
import { RootState, getName, getToken } from "../redux/store";
import UserInfoModal from "../components/UserInfo";
import Chatbox from "../components/ChatBox";
import styles from "../components/HomeLayout.module.css";
import SearchFriendsModal from "../components/SearchFriends";
import { Conversation, DiscoverableConversation, conversationName } from "../utils/types";
import { deleteServerMessage, useMessageListener, markRead } from "../utils/chat";
import { getConversationsList, addFriend, search, getUserInfo, logout, deleteAccount, edit, reName, getRequestsList, accept, getFriendsList } from "../utils/api";
import { db } from "../utils/db";
import { CreateGroupModal, ConfirmModal } from "../components/CreateGroup";
import { Create, CreateConversationJoinRequest, DiscoverConversations } from "../utils/group";
import { useRequireAuth } from "../utils/useRequireAuth";

const { Sider } = Layout;
const { Search } = Input;

const Home = () => {
  const router = useRouter();
  const dispatch = useDispatch();
  const searchParams = useSearchParams();
  const user_id = Number(searchParams.get("userId"));
  const token = useSelector((state: RootState) => getToken(state, user_id));
  const username = useSelector((state: RootState) => getName(state, user_id));
  useRequireAuth(user_id, token);

  const [password, setPassword] = useState("");
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [searchList, setsearchList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
  const [requestsList, setRequestsList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
  const [showSearchList, setshowSearchList] = useState(false);
  const [showRequestsList, setshowRequestsList] = useState(false);
  const [userData, setUserData] = useState({ username: "", avatar: "", email: "", phone: "", password: "" });
  const [editMode, setEditMode] = useState({ username: false, email: false, phone: false, password: false });
  const [activeChat, setActiveChat] = useState<number | null>(null);
  const [conversation, setConversation] = useState<Conversation[]>([]);
  const [lastUpdateTime, setLastUpdateTime] = useState<number>(0);
  const [chatUpdate, setChatUpdate] = useState<number>(0);
  const [showCreateList, setshowCreateList] = useState(false);
  const [selectedFriends, setSelectedFriends] = useState<number[]>([]);
  const [showConfirmModal, setshowConfirmModal] = useState(false);
  const [friendList, setfriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);
  const [conversationQuery, setConversationQuery] = useState("");
  const [conversationFilter, setConversationFilter] = useState<"all" | "pinned" | "muted" | "archived">("all");
  const [isMobile, setIsMobile] = useState(false);
  const [showDiscoverModal, setShowDiscoverModal] = useState(false);
  const [discoverQuery, setDiscoverQuery] = useState("");
  const [discoverableConversations, setDiscoverableConversations] = useState<DiscoverableConversation[]>([]);
  const [discoverLoading, setDiscoverLoading] = useState(false);

  useEffect(() => {
    const syncViewport = () => {
      setIsMobile(window.innerWidth <= 768);
    };
    syncViewport();
    window.addEventListener("resize", syncViewport);
    return () => window.removeEventListener("resize", syncViewport);
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "default") {
      Notification.requestPermission().catch(() => undefined);
    }
  }, []);

  const refreshSidebarState = useCallback(async () => {
    if (user_id > 0 && token) {
      await Promise.all([
        getConversationsList(token, user_id, setConversation),
        getRequestsList(token, user_id, setRequestsList),
      ]);
    }
  }, [token, user_id]);

  const refreshCachedMessages = useCallback(async () => {
    if (user_id > 0) {
      await db.pullMessages(user_id);
      setLastUpdateTime(Date.now());
    }
  }, [user_id]);

  const refreshDiscoverableConversations = useCallback(async (query = "") => {
    if (user_id <= 0 || !token) {
      return;
    }
    setDiscoverLoading(true);
    try {
      const conversations = await DiscoverConversations(user_id, query);
      setDiscoverableConversations(conversations);
    }
    finally {
      setDiscoverLoading(false);
    }
  }, [token, user_id]);

  useEffect(() => {
    if (user_id > 0 && token) {
      getUserInfo(token, user_id, setUserData);
      getFriendsList(token, user_id, setfriendList);
      refreshSidebarState();
    }
  }, [refreshSidebarState, token, user_id]);

  useEffect(() => {
    if (user_id > 0 && token) {
      refreshCachedMessages().then(() => setChatUpdate(Date.now()));
    }
  }, [refreshCachedMessages, token, user_id]);

  useEffect(() => {
    if (chatUpdate && user_id > 0 && token) {
      refreshSidebarState();
    }
  }, [chatUpdate, refreshSidebarState, token, user_id]);

  const deleteMessage = useCallback(async (messageId: number) => {
    if (user_id > 0) {
      await deleteServerMessage({ userId: user_id, messageId });
    }
    setLastUpdateTime(Date.now());
    setChatUpdate(Date.now());
  }, [user_id]);

  const updateReadIndex = useCallback((conversations: Conversation[], conversationId: number, targetUserId: number, timestamp: number) => {
    const currentChat = conversations.find((conv) => conv.conversationId === conversationId);
    if (currentChat) {
      currentChat.readIndex[targetUserId] = Math.max(currentChat.readIndex[targetUserId] ?? 0, timestamp);
    }
  }, []);

  const maybeNotify = useCallback((conversationId: number, senderId: number, body: string) => {
    if (senderId === user_id) {
      return;
    }
    if (typeof window === "undefined" || !("Notification" in window)) {
      return;
    }
    if (document.visibilityState === "visible" && activeChat === conversationId) {
      return;
    }
    if (Notification.permission === "granted") {
      const targetConversation = conversation.find((item) => item.conversationId === conversationId);
      new Notification(conversationName(targetConversation, user_id) || "新消息", {
        body,
      });
    }
  }, [activeChat, conversation, user_id]);

    const receiveWsMessage = useCallback((wsMessage: any, activeC: number, conversations: Conversation[]) => {
    if (wsMessage.type === "message") {
      db.reconcileMessage(wsMessage.message).then(() => {
        setLastUpdateTime(Date.now());
        setChatUpdate(Date.now());
      });
      maybeNotify(wsMessage.message.conversationId, wsMessage.message.senderId, wsMessage.message.messageBody);
      if (activeC && wsMessage.message.conversationId === activeC && user_id > 0) {
        const readIndex = wsMessage.message.createTime;
        markRead({ userId: user_id, conversationId: activeC, readIndex });
        updateReadIndex(conversations, activeC, user_id, readIndex);
        setConversation((prev) => prev.map((item) => item.conversationId === activeC ? { ...item, unRead: 0, readIndex: { ...item.readIndex, [user_id]: Math.max(item.readIndex[user_id] ?? 0, readIndex) } } : item));
        setChatUpdate(Date.now());
      }
    }
    else if (wsMessage.type === "read") {
      updateReadIndex(conversations, wsMessage.message.conversationId, wsMessage.message.userId, wsMessage.message.readIndex);
      if (wsMessage.message.userId === user_id) {
        setConversation((prev) => prev.map((item) => item.conversationId === wsMessage.message.conversationId ? { ...item, unRead: 0, readIndex: { ...item.readIndex, [user_id]: Math.max(item.readIndex[user_id] ?? 0, wsMessage.message.readIndex) } } : item));
      }
      setChatUpdate(Date.now());
    }
    else if (wsMessage.type?.startsWith("conversation.") || wsMessage.type?.startsWith("contact.")) {
      refreshSidebarState();
      refreshCachedMessages();
      setChatUpdate(Date.now());
    }
  }, [maybeNotify, refreshCachedMessages, refreshSidebarState, updateReadIndex, user_id]);

  useMessageListener(receiveWsMessage, token, activeChat ?? 0, conversation, () => {
    refreshSidebarState();
    refreshCachedMessages();
  });

  const changeActivataConversation = useCallback(async (item: Conversation) => {
    if (user_id > 0) {
      setActiveChat(item.conversationId);
      const messages = await db.messages
        .where("conversationId")
        .equals(item.conversationId)
        .sortBy("createTime");

      const latestCreateTime = messages[messages.length - 1]?.createTime ?? 0;
      setConversation((prev) => prev.map((conversationItem) => (
        conversationItem.conversationId === item.conversationId
          ? {
              ...conversationItem,
              unRead: 0,
              readIndex: { ...conversationItem.readIndex, [user_id]: latestCreateTime },
            }
          : conversationItem
      )));
      if (latestCreateTime > 0) {
        markRead({ userId: user_id, conversationId: item.conversationId, readIndex: latestCreateTime });
      }
      setChatUpdate(Date.now());
    }
  }, [user_id]);

  useEffect(() => {
    let cancelled = false;

    const syncConversationSummaries = async () => {
      if (user_id <= 0 || conversation.length === 0) {
        return;
      }

      const nextConversationState = await Promise.all(
        conversation.map(async (chat) => {
          const newMessages = await db.getMessages(chat.conversationId);
          const computedUnread = newMessages.filter(
            (item) => item.createTime > (chat.readIndex[user_id] ?? 0) && item.senderId !== user_id
          ).length;
          return {
            ...chat,
            unRead: activeChat === chat.conversationId ? 0 : computedUnread,
            lastMessage: newMessages[newMessages.length - 1] ?? chat.lastMessage,
          };
        })
      );

      if (cancelled) {
        return;
      }

      const changed = nextConversationState.some((item, index) => (
        item.unRead !== conversation[index]?.unRead ||
        item.lastMessage?.messageId !== conversation[index]?.lastMessage?.messageId
      ));

      if (changed) {
        setConversation(nextConversationState);
      }
    };

    syncConversationSummaries();

    return () => {
      cancelled = true;
    };
  }, [activeChat, conversation, lastUpdateTime, user_id]);

  const handleChange = (e: ChangeEvent<HTMLInputElement>, field: string) => {
    const { value } = e.target;
    setUserData((prevState) => ({
      ...prevState,
      [field]: value,
    }));
  };

  const onSearch: SearchProps["onSearch"] = (value) => {
    search(token, setsearchList, value);
    setshowSearchList(true);
  };

  const handleInvisible = (itemId: number) => {
    setRequestsList((prevVisibleItems) => prevVisibleItems.filter((item) => item.id !== itemId));
    setSelectedFriends([]);
  };

  const onChange = (selected: number) => {
    const index = selectedFriends.indexOf(selected);
    if (index === -1) {
      setSelectedFriends([...selectedFriends, selected]);
    }
    else {
      const updatedFriends = [...selectedFriends];
      updatedFriends.splice(index, 1);
      setSelectedFriends(updatedFriends);
    }
  };

  const handleOk = () => {
    setshowConfirmModal(true);
  };

  const visibleConversations = useMemo(() => {
    const keyword = conversationQuery.trim().toLowerCase();
    return conversation.filter((item) => {
      const matchesFilter =
        conversationFilter === "all" ||
        (conversationFilter === "pinned" && item.preferences?.isPinned) ||
        (conversationFilter === "muted" && item.preferences?.isMuted) ||
        (conversationFilter === "archived" && item.preferences?.isArchived);
      const matchesKeyword =
        !keyword ||
        conversationName(item, user_id)?.toLowerCase().includes(keyword) ||
        item.lastMessage?.messageBody?.toLowerCase().includes(keyword);
      return matchesFilter && matchesKeyword;
    });
  }, [conversation, conversationFilter, conversationQuery, user_id]);

  if (!token) {
    return null;
  }

  return (
    <Flex gap="middle" wrap="wrap">
      <Layout className={styles.layout}>
        {(!isMobile || activeChat === null) && (
          <Sider width={isMobile ? "100%" : "25%"} className={styles.sider} style={{ backgroundColor: "#ffffff" }}>
            <div style={{ display: "flex", flexDirection: "column", paddingTop: "8%", paddingBottom: 8, flexShrink: 0 }}>
              <div style={{ display: "flex", flexDirection: "row", alignItems: "center", justifyContent: "center" }}>
                <Search
                  placeholder="搜索会话，按回车搜索用户"
                  allowClear
                  value={conversationQuery}
                  onChange={(event) => setConversationQuery(event.target.value)}
                  style={{ width: "80%", margin: "0 auto", border: "1px solid #3455ca", borderRadius: "7px" }}
                  onSearch={onSearch}
                />
                <TeamOutlined style={{ marginRight: "3%", fontSize: "26px", color: "#5e6984" }} onClick={() => {
                  setShowDiscoverModal(true);
                  refreshDiscoverableConversations(discoverQuery);
                }} />
                <PlusCircleOutlined style={{ marginRight: "3%", fontSize: "28px", color: "#5e6984" }} onClick={() => setshowCreateList(true)} />
              </div>
              <Space style={{ margin: "8px auto 0" }}>
                <Button size="small" type={conversationFilter === "all" ? "primary" : "default"} onClick={() => setConversationFilter("all")}>全部</Button>
                <Button size="small" type={conversationFilter === "pinned" ? "primary" : "default"} icon={<PushpinOutlined />} onClick={() => setConversationFilter("pinned")}>置顶</Button>
                <Button size="small" type={conversationFilter === "muted" ? "primary" : "default"} icon={<BellOutlined />} onClick={() => setConversationFilter("muted")}>免打扰</Button>
                <Button size="small" type={conversationFilter === "archived" ? "primary" : "default"} icon={<InboxOutlined />} onClick={() => setConversationFilter("archived")}>归档</Button>
              </Space>
              <Divider style={{ marginTop: "5%", borderColor: "#ccc" }} />
            </div>
            <div style={{ flex: 1, minHeight: 0, overflowY: "auto", paddingTop: 8 }}>
              {requestsList.length > 0 && (
                <Alert
                  message={`您有新的好友申请待通过 (${requestsList.length} 个)`}
                  type="info"
                  closable
                  onClick={() => setshowRequestsList(true)}
                />
              )}
              <List
                locale={{ emptyText: <Empty description={conversationQuery ? "没有匹配的会话" : "暂无会话"} /> }}
                itemLayout="horizontal"
                dataSource={visibleConversations}
                renderItem={(item) => (
                  <List.Item
                    className={activeChat === item.conversationId ? `${styles.listItem} ${styles.clicked}` : styles.listItem}
                    onClick={() => changeActivataConversation(item)}>
                    <div style={{ width: "100%", marginLeft: "2vh" }}>
                      <div className={styles.listItemContent}>
                        <List.Item.Meta
                          avatar={
                            <Badge count={activeChat === item.conversationId ? 0 : (item.unRead || 0)}>
                              {item.conversationType === "private" ? (
                                <Avatar size={35} src={item.members.find((member) => member.userId !== user_id)?.avatar} />
                              ) : (
                                <div style={{ display: "flex", justifyContent: "center", alignItems: "center" }}>
                                  <TeamOutlined style={{ fontSize: "35px", color: "#173187" }} />
                                </div>
                              )}
                            </Badge>
                          }
                          title={(
                            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                              <span>{conversationName(item, user_id)}</span>
                              {item.preferences?.isPinned && <Tag color="blue">置顶</Tag>}
                              {item.preferences?.isMuted && <Tag>免打扰</Tag>}
                              {item.preferences?.isArchived && <Tag color="gold">归档</Tag>}
                            </div>
                          )}
                          description={item.lastMessage?.messageBody || "暂无消息"}
                        />
                      </div>
                    </div>
                  </List.Item>
                )}
              />
            </div>
            <Popover content={<div style={{ display: "flex", flexDirection: "column" }}>
              <Button onClick={() => router.push({ pathname: "/friends", query: { userId: user_id } })} style={{ marginBottom: "5px" }}>好友列表</Button>
              <Button onClick={() => setIsModalOpen(true)} style={{ marginBottom: "5px" }}>个人中心</Button>
              <Button danger onClick={() => logout(token, user_id, router, dispatch)}>退出登录</Button>
            </div>}>
              <FloatButton icon={<UserOutlined />} type="primary" style={{ left: 20, width: 50, height: 50, bottom: 30, marginBottom: "-2vh" }} />
            </Popover>
            <UserInfoModal
              isModalOpen={isModalOpen}
              deleteAccount={() => deleteAccount(token, user_id, username, password, router, dispatch)}
              setIsModalOpen={setIsModalOpen}
              handleChange={handleChange}
              reName={() => reName(token, user_id, dispatch, userData, setEditMode)}
              setPassword={setPassword}
              edit={(field) => edit(token, user_id, password, setPassword, userData, setEditMode, field)}
              editMode={editMode}
              setEditMode={setEditMode}
              avatar={userData.avatar}
              username={userData.username}
              password={password}
              upassword={userData.password}
              email={userData.email}
              phone={userData.phone}
              usernameExist={editMode.username}
              emailExist={editMode.email}
              phoneExist={editMode.phone}
            />
          </Sider>
        )}
        <Chatbox
          token={token}
          setChatUpdate={setChatUpdate}
          deleteMessage={deleteMessage}
          userId={user_id}
          conversation={activeChat ? conversation.find((item) => item.conversationId === activeChat) : undefined}
          lastUpdateTime={lastUpdateTime}
          isMobile={isMobile}
          onBack={() => setActiveChat(null)}
        />
      </Layout>
      <SearchFriendsModal setChatUpdate={setChatUpdate} searchList={searchList} addFriend={addFriend} token={token} userId={user_id} showsearchList={showSearchList} setshowsearchList={setshowSearchList} type="search" handleInvisible={handleInvisible}></SearchFriendsModal>
      <SearchFriendsModal setChatUpdate={setChatUpdate} searchList={requestsList} addFriend={accept} token={token} userId={user_id} showsearchList={showRequestsList} setshowsearchList={setshowRequestsList} type="requests" handleInvisible={handleInvisible}></SearchFriendsModal>
      <CreateGroupModal selectedFriends={selectedFriends} setSelectedFriends={setSelectedFriends} opType="create" friendList={friendList} onChange={onChange} showList={showCreateList} setShowList={setshowCreateList} handleOk={handleOk}></CreateGroupModal>
      <ConfirmModal showList={showConfirmModal} setShowList={setshowConfirmModal} setFatherShowList={setshowCreateList} selectedFriends={selectedFriends} userId={user_id} create={Create} setChatUpdate={setChatUpdate} />
      <Modal
        title="发现群聊"
        open={showDiscoverModal}
        onCancel={() => setShowDiscoverModal(false)}
        footer={null}
      >
        <Input.Search
          placeholder="搜索公开群聊"
          allowClear
          value={discoverQuery}
          onChange={(event) => setDiscoverQuery(event.target.value)}
          onSearch={(value) => refreshDiscoverableConversations(value)}
          style={{ marginBottom: 12 }}
        />
        <List
          loading={discoverLoading}
          locale={{ emptyText: "暂无可申请加入的群聊" }}
          dataSource={discoverableConversations}
          renderItem={(item) => (
            <List.Item
              actions={[
                <Button
                  key="apply"
                  type="primary"
                  disabled={item.hasPendingRequest}
                  onClick={async () => {
                    await CreateConversationJoinRequest(user_id, item.conversationId);
                    await refreshDiscoverableConversations(discoverQuery);
                    setChatUpdate(Date.now());
                  }}
                >
                  {item.hasPendingRequest ? "已申请" : "申请加入"}
                </Button>,
              ]}
            >
              <List.Item.Meta
                avatar={<Avatar icon={<TeamOutlined />} />}
                title={`${item.conversationName} · ${item.memberCount} 人`}
                description={item.description || "暂无群简介"}
              />
            </List.Item>
          )}
        />
      </Modal>
    </Flex>
  );
};

export default Home;
