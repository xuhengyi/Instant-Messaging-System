import React from "react";
import { Modal, Popconfirm, Button, Avatar, Space, Input, } from "antd";
import { EditTwoTone, CheckOutlined } from "@ant-design/icons";
interface UserInfoModalProps {
    isModalOpen: boolean;//modal显示状态
    deleteAccount: () => void;//注销账户回调函数
    setIsModalOpen: (value: boolean) => void;//设置modal显示状态
    handleChange: (e: React.ChangeEvent<HTMLInputElement>, field: string) => void;//修改Info回调函数
    reName: () => void;//重命名回调函数
    setPassword: (value: string) => void;//修改密码回调函数
    edit: (value: string) => void;
    editMode: {
        username: boolean;
        email: boolean;
        phone: boolean;
        password: boolean;
    };
    setEditMode: React.Dispatch<React.SetStateAction<{
        username: boolean;
        email: boolean;
        phone: boolean;
        password: boolean;
    }>>;
    avatar: string;
    username: string;
    password: string;
    upassword: string;
    email: string;
    phone: string;
    usernameExist: boolean;//用户名是否存在
    emailExist: boolean;//邮箱是否存在
    phoneExist: boolean;//手机号是否存在


}
const UserInfoModal: React.FC<UserInfoModalProps> = ({
    isModalOpen,
    deleteAccount,
    setIsModalOpen,
    handleChange,
    reName,
    setPassword,
    edit,
    editMode,
    setEditMode,
    avatar,
    username,
    password,
    upassword,
    email,
    phone,
    usernameExist,
    emailExist,
    phoneExist,
}) => {
    return (
        <Modal title={<div style={{ textAlign: "center", marginTop: "20px", fontWeight: "bold", marginBottom: "20px" }}>用户信息</div>} open={isModalOpen} footer={[
            <div key="footer" style={{ display: "flex", justifyContent: "space-between" }}>
                <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
                    <span key="text" style={{ margin: "0 8px", color: "#1890ff", cursor: "pointer" }} onClick={() => deleteAccount()}>
                        注销账号
                    </span>
                </div>
                <div style={{ flex: "1 0 33%", display: "flex", justifyContent: "flex-end" }}>
                    <Popconfirm
                        title="退出个人中心"
                        description="请确认所有修改已保存"
                        onConfirm={() => setIsModalOpen(false)}
                        okText="Yes"
                        cancelText="No"
                    >
                        <Button key="OK" type="primary" style={{ width: "20%" }} >
                            确定
                        </Button>
                    </Popconfirm>
                </div>
            </div>
        ]} onCancel={() => setIsModalOpen(false)}>
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 10 }}>
                <Avatar size={60} src={avatar} />
            </div>
            <div style={{ display: "flex", flexDirection: "column", marginBottom: "50px", marginLeft: "18px" }}>
                <div style={{ display: "flex", alignItems: "center", marginBottom: "10px" }}>
                    {usernameExist ? (
                        <div style={{ display: "flex", alignItems: "center" }}>
                            <Space>
                                <span style={{ flex: "20%" }}>请输入新的用户名：</span>
                                <Input style={{ flex: "70%" }} value={username} onChange={e => handleChange(e, "username")} />
                                <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={reName} >保存修改 </Button>
                            </Space>
                        </div>
                    ) : (
                        <Space>
                            <span>用户名：</span>
                            <span>{username}</span>
                            <EditTwoTone onClick={() => setEditMode({ ...editMode, username: true })} />
                        </Space>
                    )}
                </div>
                <div style={{ display: "flex", flexDirection: "column", marginBottom: "10px" }}>
                    {emailExist ? (
                        <>
                            <div style={{ display: "flex", alignItems: "center", marginBottom: 4 }}>
                                <span style={{ whiteSpace: "nowrap" }}>请输入您的密码：</span>
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </div>
                            <div style={{ display: "flex", alignItems: "center" }}>
                                <Space>
                                    <span >请输入新的邮箱：</span>
                                    <Input value={email} onChange={e => handleChange(e, "email")} />
                                    <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={() => edit("email")} >保存修改 </Button>
                                </Space>
                            </div>
                        </>
                    ) : (
                        <div style={{ display: "flex", alignItems: "center" }}>
                            <Space>
                                <span >邮箱：</span>
                                <span>{email}</span>
                                <EditTwoTone onClick={() => setEditMode({ ...editMode, email: true })} />
                            </Space>
                        </div>
                    )}
                </div>
                <div style={{ display: "flex", flexDirection: "column", marginBottom: "10px" }}>
                    {phoneExist ? (
                        <>
                            <div style={{ display: "flex", alignItems: "center", marginBottom: 4 }}>
                                <span style={{ whiteSpace: "nowrap" }}>请输入您的密码：</span>
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </div>
                            <div style={{ display: "flex", alignItems: "center" }}>
                                <Space>
                                    <span >请输入新的手机号：</span>
                                    <Input value={phone} onChange={e => handleChange(e, "phone")} />
                                    <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={() => edit("phone")} >保存修改 </Button>
                                </Space>
                            </div>
                        </>
                    ) : (
                        <div style={{ display: "flex", alignItems: "center" }}>
                            <Space>
                                <span >手机号：</span>
                                <span>{phone}</span>
                                <EditTwoTone onClick={() => setEditMode({ ...editMode, phone: true })} />
                            </Space>
                        </div>
                    )}
                </div>
                <div style={{ display: "flex", flexDirection: "column", marginBottom: "10px" }}>
                    {editMode.password ? (
                        <>
                            <div style={{ display: "flex", alignItems: "center", marginBottom: 4 }}>
                                <span style={{ whiteSpace: "nowrap" }}>请输入旧密码：</span>
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </div>
                            <div style={{ display: "flex", alignItems: "center" }}>
                                <Space>
                                    <span >请输入新密码：</span>
                                    <Input.Password value={upassword} onChange={e => handleChange(e, "password")} />
                                    <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={() => edit("password")} >保存修改 </Button>
                                </Space>
                            </div>
                        </>
                    ) : (
                        <div style={{ display: "flex", alignItems: "center" }}>
                            <Space>
                                <span >密码修改</span>
                                <EditTwoTone onClick={() => setEditMode({ ...editMode, password: true })} />
                            </Space>
                        </div>
                    )}
                </div>
            </div>
        </Modal>
    );
};
export default UserInfoModal;