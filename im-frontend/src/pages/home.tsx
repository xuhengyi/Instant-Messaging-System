import { Input, Button, Layout, Flex, Divider, FloatButton, List, Alert, Popover, Avatar,Badge } from "antd";
import { UserOutlined,PlusCircleOutlined,TeamOutlined} from "@ant-design/icons";
import { useState, useEffect, ChangeEvent, useCallback} from "react";
import type { SearchProps } from "antd/es/input/Search";
import { useRouter } from "next/router";
import { useSearchParams } from "next/navigation";
import { useSelector, useDispatch } from "react-redux";
import useRequest from "ahooks/lib/useRequest";
import { RootState, getName, getToken } from "../redux/store";
import UserInfoModal from "../components/UserInfo";
import Chatbox from "../components/ChatBox";
import styles from "../components/HomeLayout.module.css";
import SearchFriendsModal from "../components/SearchFriends";
import { Conversation, Message, conversationName } from "../utils/types";
import { pullMessages, useMessageListener,markRead} from "../utils/chat";
import { getConversationsList,addFriend, search, getUserInfo,  logout, deleteAccount, edit, reName,getRequestsList, accept , getFriendsList} from "../utils/api";
import { db } from "../utils/db";
import { CreateGroupModal, ConfirmModal} from "../components/CreateGroup";
import {Create} from "../utils/group";

const { Sider} = Layout;
const { Search } = Input;
const Home = () => {
  const router = useRouter();
  const dispatch = useDispatch();
  const searchParams = useSearchParams();
  const user_id = Number(searchParams.get("userId"));
  const token = useSelector((state: RootState) => getToken(state, user_id));
  const username = useSelector((state: RootState) => getName(state, user_id));
  const [password, setPassword] = useState("");
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [searchList, setsearchList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
  const [requestsList, setRequestsList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
  const [showSearchList, setshowSearchList] = useState(false);
  const [showRequestsList, setshowRequestsList] = useState(false);
  const [userData, setUserData] = useState({ username: "", avatar: "", email: "", phone: "", password: "" });
  const [editMode, setEditMode] = useState({ username: false, email: false, phone: false, password: false });
  const [activeChat, setActiveChat] = useState<number | null>();
  const [conversation, setConversation] = useState<Conversation[]>([]);
  const [lastUpdateTime, setLastUpdateTime] = useState<number>(0);
  const [chatUpdate, setChatUpdate] = useState<number>(0);
  const [showCreateList, setshowCreateList] = useState(false);
  const [selectedFriends, setSelectedFriends] = useState<number[]>([]);
  const [showConfirmModal, setshowConfirmModal] = useState(false);
  const [friendList, setfriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);

  useEffect(() => {
    if(user_id > 0){
      getUserInfo(token, user_id, setUserData);
      getRequestsList(token, user_id, setRequestsList);
      getFriendsList(token, user_id, setfriendList);
    }
    /* Promise.all(conversation.map(async (item) => {
      const messages = await pullMessages({ userId: user_id, conversationId: item.conversationId });
      console.log(messages);//?????
      return { ...item, messages };
    })).then(updatedConversations => {
      setConversation(updatedConversations);
    }); */
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user_id]);

  useEffect(() => {
    if(user_id > 0){
      getConversationsList(token, user_id, setConversation);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user_id, chatUpdate]);

  const updateMessage = useCallback(() => {
    if(user_id>0){
      db.pullMessages(user_id).then(() =>{
        setLastUpdateTime(Date.now());
        setChatUpdate(Date.now());
      });
    }
  }, [user_id]);

  useEffect(() => {
    updateMessage();
  }, [updateMessage]);

  const deleteMessage = useCallback(async (messageId: number) =>{
    await db.deleteMessage(messageId);
    setLastUpdateTime(Date.now());
    setChatUpdate(Date.now());
  }, []);

  const receiveWsMessage = useCallback((wsMessage: any,activeC: number,conversations:Conversation[]) => {
    if (wsMessage.type === "message") {
      db.addMessage(wsMessage.message).then(() =>{
        setLastUpdateTime(Date.now());
        setChatUpdate(Date.now());
      });
      // 如果消息所属的对话是当前活动对话，则更新当前对话的 readIndex
      if (activeC && wsMessage.message.conversationId === activeC && user_id>0) {
        markRead({ userId: user_id, conversationId: activeC, readIndex: wsMessage.message.createTime });
        updateReadIndex(conversations,activeC, user_id, wsMessage.message.createTime);
        setChatUpdate(Date.now());
      }
    }
    else if (wsMessage.type === "read") {
      updateReadIndex(conversations,wsMessage.message.conversationId, wsMessage.message.userId, wsMessage.message.readIndex);
      setChatUpdate(Date.now());
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  },[user_id]);

  useMessageListener(receiveWsMessage, token,activeChat!,conversation);


  const updateReadIndex = (conversations:Conversation[],conversationId: number, userId: number, timestamp: number) => {
    const currentChat = conversations.find(conv => conv.conversationId === conversationId);
    if (currentChat) {
      currentChat.readIndex[userId] = timestamp;
    }
  };

  const changeActivataConversation = useCallback(async (item: Conversation) => {
    if(user_id>0){
      setActiveChat(item.conversationId);
      const messages = await db.messages
        .where("conversationId")
        .equals(item.conversationId)
        .sortBy("createTime"); // 按 createTime 排序

      if (messages.length > 0) {
        item.readIndex[user_id] = messages[messages.length - 1].createTime;
      }
      else {
        item.readIndex[user_id] = 0;
        item.unRead = 0;
      }
      if (item.unRead && item.unRead > 0) {
        markRead({ userId: user_id, conversationId:item.conversationId, readIndex:item.readIndex[user_id] });
        setChatUpdate(Date.now());
      }
    }
  }, [user_id]);

  const { data: conversations } = useRequest(
    async () => {
      if (user_id>0){
        for (const chat of conversation) {
          if (!chat) return [];
          const newMessages = await db.getMessages(chat.conversationId); // 从本地数据库获取当前会话的所有消息
          chat.unRead = newMessages.filter(message => message.createTime > chat.readIndex[user_id] && message.senderId !== user_id).length;
          chat.lastMessage=newMessages[newMessages.length-1];
        }
      }
      return conversation;
    },
    { refreshDeps: [conversation, chatUpdate, user_id]}
  );


  const handleChange = (e: ChangeEvent<HTMLInputElement>, field: string) => {
    const { value } = e.target;
    setUserData(prevState => ({
      ...prevState,
      [field]: value
    }));
  };
  const onSearch: SearchProps["onSearch"] = (value, _e, info) => {
    search(setsearchList, value);
    setshowSearchList(true);
  };
  const handleInvisible = (itemId: number) => {
    setRequestsList(prevVisibleItems => prevVisibleItems.filter(id => id.id !== itemId));
    setSelectedFriends([]);
};

const onChange = (selected:number) => {
  const index = selectedFriends.indexOf(selected);
  if (index === -1) {
    // 选中的朋友不在 selectedFriends 中，添加到数组中
    setSelectedFriends([...selectedFriends, selected]);
  }
  else {
    // 选中的朋友已经在 selectedFriends 中，移除它
    const updatedFriends = [...selectedFriends];
    updatedFriends.splice(index, 1);
    setSelectedFriends(updatedFriends);
  }
};

const handleOk = () => {
  setshowConfirmModal(true);
};

  return (
    <Flex gap="middle" wrap="wrap">
      <Layout className={styles.layout}>
        <Sider width="25%" className={styles.sider} style={{ backgroundColor: "#ffffff" }}>
          <div style={{ display: "flex", flexDirection: "column", paddingTop: "8%", height: "12%" }}>
            <div style={{ display: "flex", flexDirection: "row", alignItems: "center", justifyContent: "center" }}>
              <Search placeholder="Search..." allowClear style={{ width: "80%", margin: "0 auto", border: "1px solid #3455ca", borderRadius: "7px" }} onSearch={onSearch} />
              <PlusCircleOutlined style={{ marginRight: "3%", fontSize: "28px", color: "#5e6984" }} onClick={() => setshowCreateList(true)} />
            </div>
            <Divider style={{ marginTop: "5%", borderColor: "#ccc" }} />
          </div>
          <div style={{ height: "80vh", overflowY: "auto" }}>
            <>
              {requestsList.length > 0 && (
                <Alert
                  message={`您有新的好友申请待通过 (${requestsList.length} 个)`}
                  type="error"
                  closable
                  onClick={() => setshowRequestsList(true)}
                />
              )}
            </>
            <List
              itemLayout="horizontal"
              dataSource={conversation}
              renderItem={(item) => (
                <List.Item
                  className={activeChat === item.conversationId ? `${styles.listItem} ${styles.clicked}` : styles.listItem}
                  onClick={() =>changeActivataConversation(item)} >
                  <div style={{ width: "100%", marginLeft: "2vh" }}>
                    <div className={styles.listItemContent}>
                      <List.Item.Meta
                        avatar={
                          <div >
                            <Badge count={item.unRead} >{item.conversationType === "private" ?
                              (<Avatar size={35} src={item.members.find(member => member.userId !== user_id)?.avatar} />) : (<div style={{ display: "flex", justifyContent: "center", alignItems: "center" }}><TeamOutlined style={{ fontSize: "35px", color: "#173187" }} /></div>)}
                            </Badge>
                          </div>
                        }
                        title={
                          <div style={{ display: "flex", alignItems: "center" }}>
                            <span style={{ marginRight: 8 }}>{conversationName(item, user_id)}</span>
                          </div>
                        }
                        description={item.lastMessage?.messageBody}
                      />
                    </div>
                  </div>
                </List.Item>
              )}
            />
          </div>
          <Popover content={<div style={{ display: "flex", flexDirection: "column" }}>
            <Button onClick={() => router.push({pathname: "/friends", query: {userId: user_id}})} style={{ marginBottom: "5px" }}>好友列表</Button>
            <Button onClick={() => setIsModalOpen(true)} style={{ marginBottom: "5px" }}>个人中心</Button>
            <Button danger onClick={() => logout(token, user_id, router, dispatch)}>退出登录</Button>
          </div>}>
            <FloatButton icon={<UserOutlined />} type="primary" style={{ left: 20, width: 50, height: 50, bottom: 30, marginBottom: "-2vh" }} />
          </Popover>
          <UserInfoModal
            isModalOpen={isModalOpen} deleteAccount={() => deleteAccount(token, user_id, username, router, dispatch)} setIsModalOpen={setIsModalOpen} handleChange={handleChange}
            reName={() => reName(token, user_id, dispatch, userData, setEditMode)} setPassword={setPassword} edit={(field) => edit(token, user_id, password, setPassword, userData, setEditMode, field)} editMode={editMode} setEditMode={setEditMode}
            avatar={userData.avatar} username={userData.username} password={password} upassword={userData.password} email={userData.email} phone={userData.phone}
            usernameExist={editMode.username} emailExist={editMode.email} phoneExist={editMode.phone}
          />
        </Sider>
        <Chatbox token={token} setChatUpdate={setChatUpdate} deleteMessage={deleteMessage} userId={user_id} conversation={activeChat? conversation?.find((item) => item.conversationId === activeChat): undefined} lastUpdateTime={lastUpdateTime}/>
      </Layout>
      <SearchFriendsModal setChatUpdate={setChatUpdate} searchList={searchList} addFriend={addFriend} token={token} userId={user_id} showsearchList={showSearchList} setshowsearchList={setshowSearchList}type="search"handleInvisible={handleInvisible}></SearchFriendsModal>
      <SearchFriendsModal setChatUpdate={setChatUpdate} searchList={requestsList} addFriend={accept} token={token} userId={user_id} showsearchList={showRequestsList} setshowsearchList={setshowRequestsList} type="requests" handleInvisible={handleInvisible}></SearchFriendsModal>
      <CreateGroupModal selectedFriends={selectedFriends} setSelectedFriends={setSelectedFriends} opType="create" friendList={friendList} onChange={onChange} showList={showCreateList} setShowList={setshowCreateList} handleOk={handleOk}></CreateGroupModal>
      <ConfirmModal showList={showConfirmModal} setShowList={setshowConfirmModal} setFatherShowList={ setshowCreateList} selectedFriends={selectedFriends}userId={user_id}create={Create}setChatUpdate={setChatUpdate}/>
    </Flex>
  );
};
export default Home;
