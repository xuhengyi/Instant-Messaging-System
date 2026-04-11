import React, { useEffect, useState } from "react";
import { Drawer, Avatar, Divider, Modal, List, Button, message, Input, Popover, Space, Switch, Tag } from "antd";
import { RightOutlined } from "@ant-design/icons";
import { Conversation, User, Message } from "../utils/types";
import ChatHistory from "./ChatHistory";
import { Invite, Notice, Accept, Quit, Owner, Admin, Remove, Requests, UpdateConversationPreferences, UpdateConversationVisibility } from "../utils/group";
import { getFriendsList,addFriend } from "../utils/api";
import { CreateGroupModal } from "./CreateGroup";

interface ChatInfoArgs {
    showDrawer: boolean;
    setShowDrawer: (value: boolean) => void;
    conversation?: Conversation;
    userId: number;
    deleteMessage: (messageId: number) => Promise<void>
    messages?: Message[];
    setChatUpdate: (value: number) => void;
    token: string;
}

export const ChatInfo: React.FC<ChatInfoArgs> = ({
    showDrawer,
    setShowDrawer,
    conversation,
    userId,
    deleteMessage,
    messages,
    setChatUpdate,
    token,
}) => {
    const [expanded, setExpanded] = useState(false);
    const [showNotices, setShowNotices] = useState(false);
    const [showList, setShowList] = useState(false);
    const [notice, setNotice] = useState<string>("");
    const [selectedInvite, setselectedInvite] = useState<number[]>([]);
    const [showInviteList, setShowInviteList] = useState(false);
    const [selectedOwner, setselectedOwner] = useState<number[]>([]);
    const [showOwner, setShowOwner] = useState(false);
    const [friendList, setfriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);
    const [updatedFriendList, setUpdatedFriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);
    const sortedNotices = conversation?.notices?.sort((a, b) => b.createdTime - a.createdTime);
    const membersToShow = expanded ? conversation?.members : conversation?.members.slice(0, 20);
    const [hoveredItem, setHoveredItem] = useState(-1);
    const [showManage, setShowManage] = useState(false);
    const [requests, setrequests] = useState<{
        requestId: number;
        requestTime: number;
        summary: string;
        requester: { userId: number; username: string; avatar: string };
        targetUser?: { userId: number; username: string; avatar: string } | null;
    }[]>([]);
    const [showRequest, setShowRequest] = useState(false);

    const isOwner = conversation?.owner === userId;
    const isAdmin = (conversation?.members.find((member) => member.userId === userId)?.isAdmin)&&(!isOwner);
    const canDirectInvite = Boolean(isOwner || isAdmin);

    // test
    const [history, setHistory] = useState(false); // chat history
    const openHistory = () => {
        setHistory(true);
    };
    const closeHistory = () => {
        setHistory(false);
    };

    useEffect(() => {
        if (userId > 0) {
            getFriendsList(token, userId, setfriendList);
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [userId]);
    /*// 不在群聊中的好友
    const updatedFriendList = friendList.filter(friend => conversation?.members.every(member => member.userId !== friend.id));*/

    const handleShowInvite = async () => {
        if (userId > 0) {
            setUpdatedFriendList(friendList.filter(friend => conversation?.members.every(member => member.userId !== friend.id)));
            setShowInviteList(true);
        }
    };

    // 可选择的下一任群主
    const ownerList = conversation?.members.filter(member => {
        return member.userId !== conversation.owner;
    }).map(member => ({
        id: member.userId,
        convName: member.username,
        avatar: member.avatar,
        group: "",
        member: []
    }));

    const onChangeInvite = (selected: number) => {
        const index = selectedInvite.indexOf(selected);
        if (index === -1) {
            // 选中的朋友不在 selectedInvite 中，添加到数组中
            setselectedInvite([...selectedInvite, selected]);
        }
        else {
            // 选中的朋友已经在 selectedInvite 中，移除它
            const updatedFriends = [...selectedInvite];
            updatedFriends.splice(index, 1);
            setselectedInvite(updatedFriends);
        }
    };
    const onChangeOwner = (selected: number) => {
        const index = selectedOwner.indexOf(selected);
        if (index === -1) {
            // 选中的朋友不在 selectedInvite 中，添加到数组中
            setselectedOwner([...selectedOwner, selected]);
        }
        else {
            // 选中的朋友已经在 selectedInvite 中，移除它
            const updatedFriends = [...selectedOwner];
            updatedFriends.splice(index, 1);
            setselectedOwner(updatedFriends);
        }
    };
    const handleNotice = async (text: string, conversationId: number) => {
        const code = await Notice({
            userId,
            conversationId,
            text,
        });
        if (code === "Succeed") {
            message.success("群公告设置成功");
        }
        setShowList(false);
        setChatUpdate(Date.now());
    };
    const handleInvite = async (conversationId: number, inviteUserIdList: number[]) => {
        if (inviteUserIdList) {
            const invitePromises = inviteUserIdList.map(async (inviteUserId) => {
                return Invite({
                    userId,
                    inviteUserId,
                    conversationId,
                });
            });
            const results = await Promise.all(invitePromises);
            if (results.every((result) => result.mode === "invite")) {
                message.success("邀请成功");
                setChatUpdate(Date.now());
            }
            else if (results.every((result) => result.mode === "request")) {
                message.success("申请已发送，等待管理员审批");
                setChatUpdate(Date.now());
            }
        }
        setShowInviteList(false);
        setselectedInvite([]);
    };
    const handleRemove = async (conversationId: number, removeUserId: number) => {
        const code = await Remove({
            userId,
            removeUserId,
            conversationId,
        });
        if (code==="Succeed") {
            message.success("移除成功");
            setChatUpdate(Date.now());
        }
    };
    const handleAdmin = async (opType: string, conversationId: number, operateUserId: number) => {
        const code = await Admin({
            opType,
            userId,
            operateUserId,
            conversationId,
        });
        if (code==="Succeed") {
            opType === "set" ? message.success("设置成功") : message.success("撤销成功");
            setChatUpdate(Date.now());
        }
    };

    const handleOwner = async (conversationId: number, newOwnerId: number) => {
        if (newOwnerId) {
            const code = await Owner({
            userId,
            newOwnerId,
            conversationId,
        });
        if (code==="Succeed") {
            message.success("群主转让成功");
            setChatUpdate(Date.now());
        }
        }
        setShowOwner(false);
        setselectedOwner([]);
    };
    const handleQuit = async (conversationId: number) => {
        const code = await Quit({
            userId,
            conversationId,
        });
        if (code==="Succeed") {
            message.success("退出成功");
            setChatUpdate(Date.now());
            setShowDrawer(false);
        }
    };
    const handleAccept = async (requestId: number, conversationId: number, action: "accept" | "decline") => {
        await Accept({
            userId,
            requestId,
            conversationId,
            action,
        });
        message.success(action === "accept" ? "已批准入群申请" : "已拒绝入群申请");
        setChatUpdate(Date.now());
        setrequests(requests.filter((request) => request.requestId !== requestId));
        if (requests.length <= 1) {
            setShowRequest(false);
        }
    };
    const handleRequests = async () => {
        Requests({ userId, conversationId: conversation?.conversationId! }).then(res => {
            setrequests(res);
        });
        setShowRequest(true);
    };

    const handlePreferenceChange = async (field: "isPinned" | "isMuted" | "isArchived", value: boolean) => {
        if (!conversation) {
            return;
        }
        await UpdateConversationPreferences({
            userId,
            conversationId: conversation.conversationId,
            [field]: value,
        });
        message.success("会话偏好已更新");
        setChatUpdate(Date.now());
    };

    const handleDiscoverableChange = async (value: boolean) => {
        if (!conversation) {
            return;
        }
        await UpdateConversationVisibility(userId, conversation.conversationId, value);
        message.success("群聊公开发现设置已更新");
        setChatUpdate(Date.now());
    };


    return (
        <Drawer title="聊天信息" width={300} open={showDrawer} onClose={() => setShowDrawer(false)} closeIcon={false}>
            <div>
                {conversation?.conversationType === "group" ? (
                    <div style={{ display: "flex", flexDirection: "column", width: "100%" }}>
                        <Space direction="vertical" style={{ marginBottom: 12 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                <span>置顶会话</span>
                                <Switch checked={conversation?.preferences?.isPinned} onChange={(value) => handlePreferenceChange("isPinned", value)} />
                            </div>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                <span>免打扰</span>
                                <Switch checked={conversation?.preferences?.isMuted} onChange={(value) => handlePreferenceChange("isMuted", value)} />
                            </div>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                <span>归档</span>
                                <Switch checked={conversation?.preferences?.isArchived} onChange={(value) => handlePreferenceChange("isArchived", value)} />
                            </div>
                            {(isOwner || isAdmin) && (
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <span>允许公开发现</span>
                                    <Switch checked={conversation?.isDiscoverable} onChange={handleDiscoverableChange} />
                                </div>
                            )}
                        </Space>
                        <Divider />
                        <div style={{ display: "flex", flexWrap: "wrap" }}>
                            {membersToShow?.map((member: User, index: number) => (
                                // 如果 member 在 friendList 中，则渲染 Avatar 和其他内容
                                (friendList.some(friend => friend.id === member.userId)||member.userId===userId) ? (
                                    <div key={index} style={{ width: "20%", padding: "5px", boxSizing: "border-box" }}>
                                        <div style={{ textAlign: "center" }}><Avatar src={member.avatar} /></div>
                                        <div style={{ textAlign: "center", color: member.userId === conversation?.owner ? "red" : member.isAdmin ? "blue" : "black" }}>{member.username}</div>
                                    </div>
                                ) : (
                                    // 如果 member 不在 friendList 中，则渲染 Popover
                                    <Popover
                                        key={index}
                                        content={
                                            <Button onClick={() => {
                                                addFriend(token, userId, member.userId);
                                                setChatUpdate(Date.now());
                                            }}>添加好友</Button>
                                        }
                                    >
                                        <div key={index} style={{ width: "20%", padding: "5px", boxSizing: "border-box" }}>
                                            <div style={{ textAlign: "center" }}><Avatar src={member.avatar} /></div>
                                            <div style={{ textAlign: "center", color: member.userId === conversation?.owner ? "red" : member.isAdmin ? "blue" : "black" }}>{member.username}</div>
                                        </div>
                                    </Popover>
                                )
                            ))}
                        </div>
                        {conversation?.members.length > 20 && (
                            <div style={{ textAlign: "center", marginTop: "16px" }}>
                                {expanded ? (
                                    <a onClick={() => setExpanded(false)}>收起</a>
                                ) : (
                                    <a onClick={() => setExpanded(true)}>查看更多</a>
                                )}
                            </div>
                        )}
                        <Divider />
                        <span>群聊名称</span>
                        <span style={{ color: "gray" }}>{conversation?.conversationName}</span>
                        <Divider />
                        <div style={{ display: "flex", justifyContent: "space-between" }} onClick={() => setShowNotices(true)}>
                            <a >历史群公告</a>
                            <RightOutlined />
                        </div>
                        <Divider />
                        {(isOwner || isAdmin) && <div>
                            <div style={{ display: "flex", justifyContent: "space-between" }} onClick={() => setShowList(true)}>
                                <a >设置群公告</a>
                                <RightOutlined />
                            </div>
                            <Divider />
                        </div>}
                        <div style={{ display: "flex", justifyContent: "space-between" }} onClick={openHistory}>
                            <a >聊天记录</a>
                            <RightOutlined />
                        </div>
                        <Divider />
                        <div style={{ display: "flex", justifyContent: "space-between" }} onClick={() => handleShowInvite()}>
                            <a >{canDirectInvite ? "邀请入群" : "提交入群申请"}</a>
                            <RightOutlined />
                        </div>
                        <Divider />
                        {(isOwner || isAdmin) && <div>
                            <div style={{ display: "flex", justifyContent: "space-between" }} onClick={()=>handleRequests()}>
                                <a >入群申请</a>
                                <RightOutlined />
                            </div>
                            <Divider />
                        </div>}
                        {(isOwner || isAdmin) && <div>
                            <div style={{ display: "flex", justifyContent: "space-between" }} onClick={() => setShowManage(true)}>
                                <a >管理群成员</a>
                                <RightOutlined />
                            </div>
                            <Divider />
                        </div>}
                        {(isOwner) && <div>
                            <div style={{ display: "flex", justifyContent: "space-between" }} onClick={() => setShowOwner(true)}>
                                <a >群主转让</a>
                                <RightOutlined />
                            </div>
                            <Divider />
                        </div>}
                        <Button key="quit" danger onClick={() => handleQuit(conversation?.conversationId)}>
                            退出群聊
                        </Button>
                    </div>
                )
                    : (
                        <div style={{ display: "flex", flexDirection: "column", width: "100%" }}>
                            <Space direction="vertical" style={{ marginBottom: 12 }}>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <span>置顶会话</span>
                                    <Switch checked={conversation?.preferences?.isPinned} onChange={(value) => handlePreferenceChange("isPinned", value)} />
                                </div>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <span>免打扰</span>
                                    <Switch checked={conversation?.preferences?.isMuted} onChange={(value) => handlePreferenceChange("isMuted", value)} />
                                </div>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <span>归档</span>
                                    <Switch checked={conversation?.preferences?.isArchived} onChange={(value) => handlePreferenceChange("isArchived", value)} />
                                </div>
                            </Space>
                            <Divider />
                            <div style={{ display: "flex", flexWrap: "wrap" }}>
                                {conversation?.members?.map((member: User, index: number) => (
                                    <div key={index} style={{ width: "20%", padding: "5px", boxSizing: "border-box" }}>
                                        <div style={{ textAlign: "center" }}><Avatar src={member.avatar} /></div>
                                        <div style={{ textAlign: "center" }}>{member.username}</div>
                                    </div>
                                ))}
                            </div>
                            <Divider />
                            <div style={{ display: "flex", justifyContent: "space-between" }} onClick={openHistory}>
                                <a >聊天记录</a>
                                <RightOutlined />
                            </div>
                        </div>
                    )}
            </div>
            <Modal open={showNotices} onCancel={() => setShowNotices(false)} footer={null} title={"群公告"}>
                <List
                    style={{ maxHeight: "65vh", overflowY: "auto" }}
                    dataSource={sortedNotices}
                    renderItem={item => (
                        <List.Item>
                            <div style={{ display: "flex", flexDirection: "column", marginBottom: "8px" }}>
                                <span style={{ color: "gray" }}>{new Date(item.createdTime).toLocaleTimeString("zh-CN", {
                                    month: "2-digit",
                                    day: "2-digit",
                                    hour: "2-digit",
                                    minute: "2-digit",
                                    second: "2-digit",
                                })}</span>
                            </div>
                            <span >{item.text}</span>
                        </List.Item>
                    )}
                />
            </Modal>
            {messages && conversation &&
                <ChatHistory open={history} messages={messages} onCancel={closeHistory} users={conversation.members} deleteMessage={deleteMessage}></ChatHistory>
            }
            <Modal title={<div style={{ textAlign: "center", marginTop: "20px", fontWeight: "bold", marginBottom: "20px" }}>请输入</div>} open={showList} onOk={() => handleNotice(notice, conversation?.conversationId!)} onCancel={() => setShowList(false)}>
                <Input value={notice} onChange={(e) => setNotice(e.target.value)} />
            </Modal>
            <CreateGroupModal selectedFriends={selectedInvite} setSelectedFriends={setselectedInvite} opType="invite" friendList={updatedFriendList} onChange={onChangeInvite} showList={showInviteList} setShowList={setShowInviteList} handleOk={() => handleInvite(conversation?.conversationId!, selectedInvite)}></CreateGroupModal>
            <CreateGroupModal selectedFriends={selectedOwner} setSelectedFriends={setselectedOwner} opType="owner" friendList={ownerList!} onChange={onChangeOwner} showList={showOwner} setShowList={setShowOwner} handleOk={() => handleOwner(conversation?.conversationId!, selectedOwner[0])}></CreateGroupModal>
            <Modal open={showManage} onCancel={() => setShowManage(false)} footer={null} title={"群成员"}>
                <div style={{ overflowY: "auto", marginBottom: "20%", display: "flex", flexDirection: "column" }}>
                    <List
                        itemLayout="horizontal"
                        dataSource={conversation?.members}
                        renderItem={(friend) => (
                            <List.Item
                                key={friend.userId}
                                onMouseEnter={() => setHoveredItem(friend.userId)}
                                onMouseLeave={() => setHoveredItem(-1)}
                            >
                                <div style={{  display: "flex", alignItems: "center" }}>
                                    <Avatar size={28} src={friend.avatar} style={{ margin: "6px" }} />
                                    <span style={{ padding: "7px", fontSize:"1.1em" }}>{friend.username}</span>
                                    <span style={{ padding: "8px",fontSize:"0.8em", color: "gray" }}>{friend.userId===conversation?.owner ? "(群主)" : friend.isAdmin ? "(管理员)" : ""}</span>
                                    {friend.userId === userId && <Tag color="blue">你</Tag>}
                                </div>
                                <div style={{ display: "flex", alignItems: "flex-end" }}>

                                    {(hoveredItem === friend.userId) && (friend.userId !== userId)
                                        && (friend.userId !== conversation?.owner) && (isOwner ? friend.isAdmin===false : false)
                                        && (
                                            <Button style={{ margin: "2px" }} onClick={() => handleAdmin("set", conversation?.conversationId!, friend.userId)}>设置为管理员</Button>
                                        )}
                                    {(hoveredItem === friend.userId) && (friend.userId !== userId)
                                        && (friend.userId !== conversation?.owner) && (isOwner ? friend.isAdmin : false)
                                        && (
                                            <Button style={{ margin: "2px" }} onClick={() => handleAdmin("remove", conversation?.conversationId!, friend.userId)}>撤销管理员</Button>
                                        )}
                                    {(hoveredItem === friend.userId) && (friend.userId !== userId)
                                        && (friend.userId !== conversation?.owner) && (isAdmin ? (friend.isAdmin === false) : (isOwner ? true : false))
                                    && (
                                        <Button style={{ margin: "2px" }} danger onClick={() => handleRemove(conversation?.conversationId!, friend.userId)}>移除成员</Button>
                                    )}
                                </div>
                            </List.Item>
                        )}
                    />
                </div>
            </Modal>
            <Modal open={showRequest} onCancel={() => setShowRequest(false)} footer={null} title={"申请信息"}>
                <div style={{ overflowY: "auto", marginBottom: "20%", display: "flex", flexDirection: "column" }}>
                    <List
                        itemLayout="horizontal"
                        dataSource={requests}
                        renderItem={(friend) => (
                            <List.Item
                                key={friend.requestId}
                            >
                                <div style={{ display: "flex", alignItems: "flex-start" }}>
                                    <Avatar size={28} src={friend.targetUser?.avatar || friend.requester.avatar} style={{ margin: "6px" }} />
                                    <div style={{ padding: "7px" }}>
                                        <div>{friend.summary}</div>
                                        <div style={{ color: "gray", fontSize: "12px" }}>申请人：{friend.requester.username}</div>
                                        {friend.targetUser && <div style={{ color: "gray", fontSize: "12px" }}>目标成员：{friend.targetUser.username}</div>}
                                    </div>
                                    <span style={{ color: "gray", marginLeft: "5px", padding: "7px" }}>{new Date(friend.requestTime).toLocaleTimeString("zh-CN", {
                                        month: "2-digit",
                                        day: "2-digit",
                                        hour: "2-digit",
                                        minute: "2-digit",
                                        second: "2-digit",
                                    })}</span>
                                </div>
                                <div style={{ display: "flex", alignItems: "flex-end" }}>
                                    <Button style={{ margin: "2px" }} onClick={() => handleAccept(friend.requestId, conversation?.conversationId!, "accept")}>同意</Button>
                                    <Button style={{ margin: "2px" }} danger onClick={() => handleAccept(friend.requestId, conversation?.conversationId!, "decline")}>拒绝</Button>
                                </div>
                            </List.Item>
                        )}
                    />
                </div>
            </Modal>
        </Drawer>
    );
};
