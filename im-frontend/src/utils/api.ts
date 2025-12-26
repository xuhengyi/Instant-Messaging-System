import { FAILURE_PREFIX, LOGIN_FAILED, LOGIN_SUCCESS_PREFIX, REGISTER_FAILED, REGISTER_SUCCESS, CANCELLATION_FAILED, CANCELLATION_SUCCESS, LOGOUT_FAILED, LOGOUT_SUCCESS } from "../constants/string";
import { message } from "antd";
import { resetAuth, setName, deleteUser, putUser } from "../redux/auth";
import {User,Message,Conversation } from "./types";
import { NextRouter } from "next/router";

//获取会话列表
export const getConversationsList = (token: string, userId: number, setConversation: React.Dispatch<React.SetStateAction<Conversation[]>>) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/conversation/list`, {
    fetch(`api/conversation/list?userId=${userId}`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                const conversations = res.conversations;
                setConversation([]);
                conversations.forEach((conversation: Conversation) => {
                    const newConversation = {
                        conversationId: conversation.conversationId,
                        conversationName: conversation.conversationName,
                        conversationType: conversation.conversationType,
                        readIndex: {}as Record<number, number>,  // 创建一个空对象来存储每个成员的已读时间戳
                        members: conversation.members,
                        notices: conversation.notices,
                        owner: conversation.owner,
                    };
                    // 遍历成员列表，将每个成员的已读时间戳添加到新会话对象的 readIndex 中
                    for (const member of conversation.members) {
                        newConversation.readIndex[member.userId] = member.readIndex !== undefined ? member.readIndex : 0;
                    }
                    setConversation(prevConversation => [...prevConversation, { ...newConversation }]);
                });
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err));
};

//同意好友申请
export const accept = (token: string, userId: number, targetUserId: number) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/operate`, {
        fetch(`api/friend/operate?op_type=accept`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
        body: JSON.stringify({
            request_user_id: userId,
            target_user_id: targetUserId,
        }),
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                alert("成功添加好友");
            }
            else {
                alert("添加好友失败" + res.code);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
};

//获取好友申请列表
export const getRequestsList = (token: string,userId:number,setrequestsList: React.Dispatch<React.SetStateAction<{ id: number; convName: string; avatar: string; }[]>>) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/requests`, {
        fetch(`api/friend/requests?user_id=${userId}`, {
            method: "GET",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    const users = res.requests;
                    users.forEach((user: { user_id: number; username: string; avatar: string}) => {
                    const newrequestsList = {
                        id: user.user_id,
                        convName: user.username,
                        avatar: user.avatar,
                    };
                    setrequestsList(prevrequestsList => [...prevrequestsList, { ...newrequestsList }]);
                });
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
};

//添加好友
export const addFriend = (token: string, userId: number, targetUserId: number) => {
    const confirmDelete = window.confirm("是否确认发送好友申请?");
    if (confirmDelete) {
        //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/operate`, {
        fetch(`api/friend/operate?op_type=add`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
            body: JSON.stringify({
                request_user_id: userId,
                target_user_id: targetUserId,
            }),
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    alert("成功发送好友申请，等待对方确认");
                }
                else {
                    alert("发送好友申请失败" + res.code);
                }
            })
            .catch((err) => alert(FAILURE_PREFIX + err.message));
    }
};

//搜索用户
export const search = (setsearchList: React.Dispatch<React.SetStateAction<{ id: number; convName: string; avatar: string; }[]>>, searchUser: string) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/search`, {
    fetch(`api/friend/search?username=${searchUser}`, {
        method: "GET",
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                const users = res.users;
                setsearchList([]);
                users.forEach((user: { user_id: number; username: string; avatar: string }) => {
                    const newsearchList = {
                        id: user.user_id,
                        convName: user.username,
                        avatar: user.avatar,
                    };
                    setsearchList(prevsearchList => [...prevsearchList, { ...newsearchList }]);
                });
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
};

//删除好友
export const deleteFriend = (token: string, userId: number, targetUserId: number | undefined, setfriendList: React.Dispatch<React.SetStateAction<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>>, currentFriend: number) => {
    const confirmDelete = window.confirm("是否确认删除好友?");
    if (confirmDelete) {
        //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/operate`, {
        fetch(`api/friend/operate?op_type=delete`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
            body: JSON.stringify({
                request_user_id: userId,
                target_user_id: targetUserId,
            }),
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    alert("删除好友成功");
                    setfriendList(prevList => {
                        return prevList.filter((friend, index) => index !== currentFriend);
                    });
                }
                else {
                    alert("好友删除失败" + res.code);
                }
            })
            .catch((err) => alert(FAILURE_PREFIX + err.message));
    }
};

//修改分组
export const group = (token: string, userId: number, targetUserId: number | undefined, group: string | undefined, seteditGroup: React.Dispatch<React.SetStateAction<boolean>>) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/friend/group`, {
    fetch(`api/friend/group`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
        body: JSON.stringify({
            request_user_id: userId,
            target_user_id: targetUserId,
            group
        }),
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                alert("分组成功");
                seteditGroup(false);
            }
            else {
                alert("分组修改失败" + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
};

//获取好友列表
export const getFriendsList = (token: string, userId: number, setfriendList: React.Dispatch<React.SetStateAction<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>>) => {
    //fetch(`http://127.0.0.1:4523/m2/4182071-0-default/161249762`, {
    fetch(`api/friend/list?user_id=${userId}`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                const friends = res.friends;
                setfriendList([]);
                friends.forEach((friend: { user_id: number; username: string; avatar: string; group: string }) => {
                    const newfriendList = {
                        id: friend.user_id,
                        convName: friend.username,
                        avatar: friend.avatar,
                        group: friend.group,
                        member: [friend.user_id]
                    };
                    setfriendList(prevfriendList => [...prevfriendList, { ...newfriendList }]);
                });
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err));
};



//获取当前用户信息
export const getUserInfo = (token: string, userId: number, setUserData: React.Dispatch<React.SetStateAction<{ username: string, avatar: string, email: string, phone: string, password: string }>>) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/info`, {
    fetch(`api/user/info?user_id=${userId}`, {
        method: "GET",
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                setUserData(prevState => ({
                    ...prevState,
                    username: res.username,
                    avatar: res.avatar
                }));
            }
            else {
                alert("获取信息失败" + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/private`, {
    fetch(`api/user/private?user_id=${userId}`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                setUserData(prevState => ({
                    ...prevState,
                    email: res.email,
                    phone: res.phone
                }));
            }
            else {
                alert("获取信息失败" + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err.message));
};

//账户注销
export const deleteAccount = (token: string, userId: number, username: string, router: any, dispatch: any) => {
    const confirmLogout = window.confirm("是否确认注销？");
    if (confirmLogout) {
        //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/user_delete`, {
        fetch(`api/user/user_delete`, {
            method: "DELETE",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
            body: JSON.stringify({
                user_id: userId,
            }),
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    alert(CANCELLATION_SUCCESS + username);
                    dispatch(deleteUser(userId));
                    router.push("/");
                }
                else {
                    alert(CANCELLATION_FAILED + res.info);
                }
            })
            .catch((err) => alert(FAILURE_PREFIX + err));
    }
};

//账户登出
export const logout = (token: string, userId: number, router: any, dispatch: any) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/logout`, {
    fetch(`api/user/logout`, {
        method: "DELETE",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `${token}`
        },
        body: JSON.stringify({
            user_id: userId,
        }),
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                alert(LOGOUT_SUCCESS);
                dispatch(deleteUser(userId));
                router.push("/");
            }
            else {
                alert(LOGOUT_FAILED + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err));
};

//修改用户名
export const reName = (token: string, userId: number, dispatch: any, userData: { username: string; avatar: string; email: string; phone: string; password: string }, setEditMode: React.Dispatch<React.SetStateAction<{ username: boolean, email: boolean, phone: boolean, password: boolean }>>) => {
    if (userData.username === "") {
        message.info("用户名不能为空！");
    }
    else {
        //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/rename`, {
        fetch(`api/user/rename`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
            body: JSON.stringify({
                user_id: userId,
                newname: userData.username
            }),
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    alert("用户名修改成功");
                    dispatch(setName({name: userData.username, userId}));
                    setEditMode(prevState => ({
                        ...prevState,
                        username: false
                    }));
                }
                else {
                    alert("用户名修改失败" + res.info);
                }
            })
            .catch((err) => alert(FAILURE_PREFIX + err.message));
    }
};

//编辑敏感信息
export const edit = (token: string, userId: number, password: string, setPassword: React.Dispatch<React.SetStateAction<string>>, userData: { username: string; avatar: string; email: string; phone: string; password: string }, setEditMode: React.Dispatch<React.SetStateAction<{ username: boolean, email: boolean, phone: boolean, password: boolean }>>, field: string) => {
    if (userData[field as keyof typeof userData] === "" || password === "") {
        if (userData[field as keyof typeof userData] === "") {
            message.info("请正确输入修改内容！");
        }
        if (password === "") {
            message.info("请输入密码进行身份验证！");
        }
    }
    else {
        //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/edit`, {
        fetch(`api/user/edit`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `${token}`
            },
            body: JSON.stringify({
                user_id: userId,
                password,
                modified: {
                    [field as keyof typeof userData]: userData[field as keyof typeof userData]
                }
            }),
        })
            .then((res) => res.json())
            .then((res) => {
                if (Number(res.code) === 0) {
                    alert("修改成功");
                    setPassword("");
                    setEditMode(prevState => ({
                        ...prevState,
                        [field]: false
                    }));
                }
                else {
                    alert("修改失败" + res.info);
                }
            })
            .catch((err) => alert(FAILURE_PREFIX + err.message));
    }
};

//登录
export const login = (username: string, password: string, dispatch: any, router: NextRouter) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/login`, {
    fetch(`api/user/login`, {
        method: "POST",
        body: JSON.stringify({
            username,
            password,
        }),
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                dispatch(putUser({name: username, token: res.token, id: res.user_id}));
                alert(LOGIN_SUCCESS_PREFIX + username);
                router.push({pathname: "/home", query: {userId: res.user_id}});
            }
            else {
                alert(LOGIN_FAILED + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err));
};

//注册
export const register = (username: string, password: string, dispatch: any, router: any) => {
    //fetch(`http://127.0.0.1:4523/m1/4182071-0-default/user/register`, {
    fetch(`/api/user/register`, {
        method: "POST",
        body: JSON.stringify({
            username,
            password,
        }),
    })
        .then((res) => res.json())
        .then((res) => {
            if (Number(res.code) === 0) {
                alert(REGISTER_SUCCESS);
                login(username, password, dispatch, router);
            }
            else {
                alert(REGISTER_FAILED + res.info);
            }
        })
        .catch((err) => alert(FAILURE_PREFIX + err));
};