import { message } from "antd";
import { FAILURE_PREFIX, LOGIN_FAILED, LOGIN_SUCCESS_PREFIX, REGISTER_FAILED, REGISTER_SUCCESS, CANCELLATION_FAILED, CANCELLATION_SUCCESS, LOGOUT_FAILED, LOGOUT_SUCCESS } from "../constants/string";
import { deleteUser, putUser, setName } from "../redux/auth";
import { Conversation } from "./types";
import { request, wrapQueryString } from "./network";
import { confirmAction, notifyError, notifyInfo, notifySuccess } from "./ui";
import { NextRouter } from "next/router";


interface ListItem {
    id: number;
    convName: string;
    avatar: string;
}

interface FriendListItem extends ListItem {
    group: string;
    member: number[];
}


const toConversation = (conversation: any): Conversation => {
    const readIndex: Record<number, number> = {};
    (conversation.members || []).forEach((member: any) => {
        readIndex[member.userId] = member.readIndex ?? 0;
    });

    return {
        conversationId: conversation.conversationId,
        conversationName: conversation.conversationName,
        conversationType: conversation.conversationType,
        readIndex,
        members: conversation.members,
        notices: conversation.notices,
        owner: conversation.owner,
        lastMessage: conversation.lastMessage,
        unRead: conversation.unRead ?? conversation.unreadCount ?? 0,
        preferences: conversation.preferences,
        description: conversation.description,
        isDiscoverable: conversation.isDiscoverable,
        memberCount: conversation.memberCount,
    };
};


export const getConversationsList = async (
    token: string,
    userId: number,
    setConversation: React.Dispatch<React.SetStateAction<Conversation[]>>,
    query = "",
) => {
    try {
        const data = await request(
            wrapQueryString("/api/conversation/list", { userId, q: query }),
            "GET",
            true,
            userId
        );
        setConversation((data.conversations || []).map(toConversation));
    }
    catch (error) {
        notifyError(FAILURE_PREFIX + String(error));
    }
};


export const accept = async (token: string, userId: number, targetUserId: number) => {
    try {
        await request(
            "/api/friend/operate?op_type=accept",
            "POST",
            true,
            userId,
            {
                request_user_id: userId,
                target_user_id: targetUserId,
            },
        );
        notifySuccess("已通过好友申请");
    }
    catch (error) {
        notifyError("通过好友申请失败：" + String(error));
    }
};


export const getRequestsList = async (
    token: string,
    userId: number,
    setrequestsList: React.Dispatch<React.SetStateAction<ListItem[]>>
) => {
    try {
        const data = await request(
            wrapQueryString("/api/friend/requests", { user_id: userId }),
            "GET",
            true,
            userId
        );
        setrequestsList(
            (data.requests || []).map((user: { user_id: number; username: string; avatar: string }) => ({
                id: user.user_id,
                convName: user.username,
                avatar: user.avatar,
            }))
        );
    }
    catch (error) {
        notifyError(FAILURE_PREFIX + String(error));
    }
};


export const addFriend = async (token: string, userId: number, targetUserId: number) => {
    const confirmed = await confirmAction("发送好友申请", "确认向该用户发送好友申请吗？");
    if (!confirmed) {
        return;
    }
    try {
        await request(
            "/api/friend/operate?op_type=add",
            "POST",
            true,
            userId,
            {
                request_user_id: userId,
                target_user_id: targetUserId,
            },
        );
        notifySuccess("好友申请已发送，等待对方处理");
    }
    catch (error) {
        notifyError("发送好友申请失败：" + String(error));
    }
};


export const search = async (
    token: string,
    setsearchList: React.Dispatch<React.SetStateAction<ListItem[]>>,
    searchUser: string
) => {
    try {
        const data = await request(
            wrapQueryString("/api/friend/search", { username: searchUser }),
            "GET",
            true
        );
        setsearchList(
            (data.users || []).map((user: { user_id: number; username: string; avatar: string }) => ({
                id: user.user_id,
                convName: user.username,
                avatar: user.avatar,
            }))
        );
    }
    catch (error) {
        notifyError(FAILURE_PREFIX + String(error));
    }
};


export const deleteFriend = async (
    token: string,
    userId: number,
    targetUserId: number | undefined,
    setfriendList: React.Dispatch<React.SetStateAction<FriendListItem[]>>,
    currentFriend: number
) => {
    const confirmed = await confirmAction("删除好友", "确认删除该好友吗？");
    if (!confirmed || !targetUserId) {
        return;
    }
    try {
        await request(
            "/api/friend/operate?op_type=delete",
            "POST",
            true,
            userId,
            {
                request_user_id: userId,
                target_user_id: targetUserId,
            },
        );
        notifySuccess("好友已删除");
        setfriendList((prevList) => prevList.filter((_, index) => index !== currentFriend));
    }
    catch (error) {
        notifyError("删除好友失败：" + String(error));
    }
};


export const group = async (
    token: string,
    userId: number,
    targetUserId: number | undefined,
    groupName: string | undefined,
    seteditGroup: React.Dispatch<React.SetStateAction<boolean>>
) => {
    try {
        await request(
            "/api/friend/group",
            "POST",
            true,
            userId,
            {
                request_user_id: userId,
                target_user_id: targetUserId,
                group: groupName,
            },
        );
        notifySuccess("好友分组已更新");
        seteditGroup(false);
    }
    catch (error) {
        notifyError("好友分组更新失败：" + String(error));
    }
};


export const getFriendsList = async (
    token: string,
    userId: number,
    setfriendList: React.Dispatch<React.SetStateAction<FriendListItem[]>>
) => {
    try {
        const data = await request(
            wrapQueryString("/api/friend/list", { user_id: userId }),
            "GET",
            true,
            userId
        );
        const friends = data.friends || data.contacts || [];
        setfriendList(
            friends.map((friend: any) => ({
                id: friend.user_id ?? friend.userId,
                convName: friend.username ?? friend.displayName,
                avatar: friend.avatar ?? friend.avatarUrl ?? "",
                group: friend.group ?? friend.category ?? "默认分组",
                member: [friend.user_id ?? friend.userId],
            }))
        );
    }
    catch (error) {
        notifyError(FAILURE_PREFIX + String(error));
    }
};


export const getUserInfo = async (
    token: string,
    userId: number,
    setUserData: React.Dispatch<React.SetStateAction<{ username: string, avatar: string, email: string, phone: string, password: string }>>
) => {
    try {
        const basic = await request(
            wrapQueryString("/api/user/info", { user_id: userId }),
            "GET",
            false
        );
        setUserData((prevState) => ({
            ...prevState,
            username: basic.username,
            avatar: basic.avatar,
        }));

        const privateInfo = await request(
            wrapQueryString("/api/user/private", { user_id: userId }),
            "GET",
            true,
            userId
        );
        setUserData((prevState) => ({
            ...prevState,
            email: privateInfo.email,
            phone: privateInfo.phone,
        }));
    }
    catch (error) {
        notifyError("获取用户信息失败：" + String(error));
    }
};


export const deleteAccount = async (
    token: string,
    userId: number,
    username: string,
    currentPassword: string,
    router: any,
    dispatch: any
) => {
    const confirmed = await confirmAction("注销账号", "注销后当前账号将被停用，确认继续吗？");
    if (!confirmed) {
        return;
    }
    if (!currentPassword) {
        notifyInfo("请输入当前密码后再执行注销");
        return;
    }
    try {
        await request(
            "/api/user/user_delete",
            "DELETE",
            true,
            userId,
            {
                user_id: userId,
                currentPassword,
            },
        );
        notifySuccess(CANCELLATION_SUCCESS + username);
        dispatch(deleteUser(userId));
        router.push("/");
    }
    catch (error) {
        notifyError(CANCELLATION_FAILED + String(error));
    }
};


export const logout = async (token: string, userId: number, router: any, dispatch: any) => {
    try {
        await request(
            "/api/user/logout",
            "DELETE",
            true,
            userId,
            {
                user_id: userId,
            },
        );
        notifySuccess(LOGOUT_SUCCESS);
        dispatch(deleteUser(userId));
        router.push("/");
    }
    catch (error) {
        notifyError(LOGOUT_FAILED + String(error));
    }
};


export const reName = async (
    token: string,
    userId: number,
    dispatch: any,
    userData: { username: string; avatar: string; email: string; phone: string; password: string },
    setEditMode: React.Dispatch<React.SetStateAction<{ username: boolean, email: boolean, phone: boolean, password: boolean }>>
) => {
    if (userData.username === "") {
        notifyInfo("用户名不能为空");
        return;
    }
    try {
        await request(
            "/api/user/rename",
            "POST",
            true,
            userId,
            {
                user_id: userId,
                newname: userData.username,
            },
        );
        notifySuccess("用户名已更新");
        dispatch(setName({ name: userData.username, userId }));
        setEditMode((prevState) => ({
            ...prevState,
            username: false,
        }));
    }
    catch (error) {
        notifyError("用户名修改失败：" + String(error));
    }
};


export const edit = async (
    token: string,
    userId: number,
    password: string,
    setPassword: React.Dispatch<React.SetStateAction<string>>,
    userData: { username: string; avatar: string; email: string; phone: string; password: string },
    setEditMode: React.Dispatch<React.SetStateAction<{ username: boolean, email: boolean, phone: boolean, password: boolean }>>,
    field: string
) => {
    if (userData[field as keyof typeof userData] === "" || password === "") {
        notifyInfo("请输入修改内容，并使用当前密码确认身份");
        return;
    }
    try {
        await request(
            "/api/user/edit",
            "POST",
            true,
            userId,
            {
                user_id: userId,
                password,
                modified: {
                    [field as keyof typeof userData]: userData[field as keyof typeof userData],
                },
            },
        );
        notifySuccess("资料已更新");
        setPassword("");
        setEditMode((prevState) => ({
            ...prevState,
            [field]: false,
        }));
    }
    catch (error) {
        notifyError("资料更新失败：" + String(error));
    }
};


export const login = async (username: string, password: string, dispatch: any, router: NextRouter) => {
    try {
        const data = await request(
            "/api/user/login",
            "POST",
            false,
            undefined,
            {
                username,
                password,
            },
        );
        dispatch(putUser({ name: data.user?.displayName ?? username, token: data.token, id: data.user_id }));
        notifySuccess(LOGIN_SUCCESS_PREFIX + username);
        router.push({ pathname: "/home", query: { userId: data.user_id } });
    }
    catch (error) {
        notifyError(LOGIN_FAILED + String(error));
    }
};


export const register = async (username: string, password: string, dispatch: any, router: any) => {
    try {
        await request(
            "/api/user/register",
            "POST",
            false,
            undefined,
            {
                username,
                password,
            },
        );
        notifySuccess(REGISTER_SUCCESS);
        await login(username, password, dispatch, router);
    }
    catch (error) {
        notifyError(REGISTER_FAILED + String(error));
    }
};
