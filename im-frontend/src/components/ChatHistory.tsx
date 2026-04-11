import React, { useCallback, useRef, useState } from "react";
import { Message, User, blankUser } from "../utils/types";
import { Avatar, Button, Calendar, Flex, Input, List, Modal, Popover, Select } from "antd";
import type { Dayjs } from "dayjs";
import dayjs from "dayjs";
import { CloseOutlined } from "@ant-design/icons";

export interface ChatHistoryProps{
    messages: Message[],
    users: User[],
    open: boolean,
    onCancel: () => void,
    deleteMessage: (messageId: number) => Promise<void>
}

const ChatHistory: React.FC<ChatHistoryProps> = ({
    open,
    messages,
    users,
    onCancel,
    deleteMessage
}) => {
    const [date, setDate] = useState(() => dayjs());
    const [selectedDate, setSelectedDate] = useState(() => dayjs());
    const [openDateFilter, setOpenDateFilter] = useState(false);
    const [dateFilter, setDateFilter] = useState(false);

    const [selectedMember, setSelectedMember] = useState(0);
    const [openMemberFilter, setOpenMemberFilter] = useState(false);
    const [keyword, setKeyword] = useState("");

    let shownMessages = messages;


    const onExit = () =>{
        setOpenDateFilter(false);
        setOpenMemberFilter(false);
        onCancel();
    };

    const handleOpenDateChange = (newOpenDate: boolean) => {
        setOpenDateFilter(newOpenDate);
    };

    const handleOpenMemberChange = (newOpenMember: boolean) => {
        setOpenMemberFilter(newOpenMember);
    };

    const onSelectMember = (memberId: number) => {
        setSelectedMember(memberId);
        setOpenMemberFilter(false);
    };

    const onSelectDate = (newValue: Dayjs) => {
        setDate(newValue);
        setSelectedDate(newValue);
        setDateFilter(true);
        setOpenDateFilter(false);
    };

    const onPanelChange = (newValue: Dayjs) => {
        setDate(newValue);
    };

    const getUserFromId = (userId: number) => {
        const user = users.find(user => user.userId === userId);
        return user ? user : blankUser;
    };


    const formatTime = (timestamp: number) => {
        return new Date(timestamp).toLocaleTimeString("zh-CN", {
            month: "2-digit",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
        });
    };




    if (dateFilter){
        shownMessages = messages.filter(message => selectedDate.isSame(dayjs(message.createTime), "day"));
    }
    if (selectedMember > 0){
        shownMessages= messages.filter(message => message.senderId === selectedMember);
    }
    if (keyword.trim()) {
        shownMessages = shownMessages.filter((message) => message.messageBody.toLowerCase().includes(keyword.trim().toLowerCase()));
    }

    const disabledDate = useCallback((currentDate: Dayjs) => {
        return shownMessages.filter(message => currentDate.isSame(dayjs(message.createTime), "day")).length === 0;
    }, [shownMessages]);

    return (
        <Modal open={open} footer={null} onCancel={onExit}title="聊天记录">
            <Flex style={{marginTop:"4%"}} gap="middle" dir="row" vertical={false}>
                <span style={{fontSize: "1.1em", color:"gray", padding:"3px"}}>筛选:</span>
                <Flex gap="small" dir="row">
                    <Popover trigger="click" open={openDateFilter} onOpenChange={handleOpenDateChange} content={
                        <div style={{width: 300}}>
                            <Calendar fullscreen={false} value={date} onSelect={onSelectDate} onPanelChange={onPanelChange} disabledDate={disabledDate}/>
                        </div>}
                    >
                        <Button onClick={() => {setOpenDateFilter(!(openDateFilter));}}>时间</Button>
                    </Popover>
                    {dateFilter && <CloseOutlined onClick={() => {setDateFilter(false);}} style={{ cursor: "pointer" }}/>}
                </Flex>
                <Flex gap="small" dir="row">
                    <Popover placement="bottom"trigger="click" open={openMemberFilter} onOpenChange={handleOpenMemberChange} content={
                        <Select placeholder="选择群成员" onSelect={onSelectMember} options={Array.from(users, (member) => ({value: member.userId, label: member.username}))}/>}
                    >
                        <Button onClick={() => {setOpenMemberFilter(!(openMemberFilter));}}>成员</Button>
                    </Popover>
                    {selectedMember > 0 && <CloseOutlined onClick={() => {setSelectedMember(0);}} style={{ cursor: "pointer" }}/>}
                </Flex>
                <Input.Search placeholder="搜索当前会话消息" allowClear value={keyword} onChange={(event) => setKeyword(event.target.value)} style={{ width: 220 }} />
            </Flex>
            <List
                style={{maxHeight: "65vh", overflowY: "auto",marginTop:"2%"}}
                dataSource={shownMessages}
                renderItem={(message) => {
                    const user = getUserFromId(message.senderId);
                    return (
                        <List.Item>
                            <List.Item.Meta
                                avatar={<Avatar src={user.avatar} />}
                                description={
                                    <div>
                                        {user.username}<br />
                                        <span style={{ color: "black",fontSize: "1.15em"}}>{message.messageBody}</span>
                                    </div>
                                }
                            />
                            <Flex vertical>
                                <div style={{alignSelf: "flex-end"}}>
                                    <CloseOutlined onClick={async () => {await deleteMessage(message.messageId);}} style={{ cursor: "pointer" }}/>
                                </div>
                                <div style={{color:"gray"}}>{formatTime(message.createTime)}</div>
                            </Flex>
                        </List.Item>
                    );
                }}
            ></List>
        </Modal>
    );
};

export default ChatHistory;
