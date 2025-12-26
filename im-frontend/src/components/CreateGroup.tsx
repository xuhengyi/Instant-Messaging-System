import { Button, Modal, List, Avatar, Checkbox, Input,message } from "antd";
import React, { useState } from "react";
import { CreateArgs } from "../utils/group";

interface CreateGroupModalProps {
    opType: string;
    friendList: { id: number; convName: string; avatar: string; group: string; member: number[] }[];
    setSelectedFriends: (friend: number[]) => void;
    selectedFriends: number[];
    onChange: (e: any) => void;
    showList: boolean;
    setShowList: (value: boolean) => void;
    handleOk: () => void;
}
export const CreateGroupModal: React.FC<CreateGroupModalProps> = ({ opType, friendList, onChange, showList, setShowList, handleOk,setSelectedFriends,selectedFriends }) => {
    const handleCloseModal = () => {
        setSelectedFriends([]);
        setShowList(false);
    };
    return (
        <Modal title={<div style={{ textAlign: "center", marginTop: "20px", fontWeight: "bold", marginBottom: "20px" }}>{opType==="create"?"创建群聊":(opType==="invite"?"邀请入群":"指定新群主")}</div>} open={showList} onOk={handleOk} onCancel={handleCloseModal}>
            {friendList&&<div style={{ overflowY: "auto", marginBottom: "20%", display: "flex", flexDirection: "column" }}>
                {friendList.map((friend) => (
                    <Checkbox key={friend.id} onChange={() => onChange(friend.id)} indeterminate={false} checked={selectedFriends.includes(friend.id)}>
                        <div>
                            <Avatar size={28} src={friend.avatar} style={{ margin: "6px" }} />
                            <span>{friend.convName}</span>
                        </div>
                    </Checkbox>
                ))}
            </div>}
        </Modal>
    );
};

interface ConfirmProps {
    showList: boolean;
    setShowList: (value: boolean) => void;
    setFatherShowList: (value: boolean) => void;
    selectedFriends: number[];
    create: (arg: CreateArgs)=> Promise<string>;
    userId: number;
    setChatUpdate: (value: number) => void;
}
export const ConfirmModal: React.FC<ConfirmProps> = ({ showList, setShowList,setFatherShowList,selectedFriends,create,userId,setChatUpdate}) => {
    const [conversationName, setConversationName] = useState<string>("");
    const handleOk = async () => {
        const code= await create({
            userId,
            conversationName,
            members: selectedFriends,
        });
        if (code === "Succeed") {
            message.success("创建群聊成功");
            setChatUpdate(Date.now());
        }
        setShowList(false);
        setFatherShowList(false);
      };
    return (
        <Modal title={<div style={{ textAlign: "center", marginTop: "20px", fontWeight: "bold", marginBottom: "20px" }}>请输入群聊名称</div>} open={showList} onOk={handleOk} onCancel={() => setShowList(false)}>
            <Input value={conversationName} onChange={(e)=>setConversationName(e.target.value)}/>
        </Modal>
    );
};
