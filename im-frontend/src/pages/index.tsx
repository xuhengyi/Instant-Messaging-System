import { useState } from "react";
import { useRouter } from "next/router";
import { useDispatch } from "react-redux";
import { Form, Input, Button, Tabs, Card } from "antd";
import { login, register } from "../utils/api";

const LoginScreen = () => {
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [confirmedPassword, setConfirmedPassword] = useState("");
    const router = useRouter();
    const dispatch = useDispatch();

    return (
        <div style={{ backgroundColor: "#2048b7", backgroundSize: "cover", textAlign: "center", height: "100vh", display: "flex", justifyContent: "center", alignItems: "center" }}>
            <Card title={<span style={{ fontSize: "44px" }}>IM</span>} bordered={true} style={{ width: "80%", maxWidth: 520, height: "60%", maxHeight: 450 }}>
                <Tabs type="card" defaultActiveKey="1" centered style={{ marginTop: "-20px" }}>
                    <Tabs.TabPane tab="登录" key="1">
                        <Form
                            name="normal_login"
                            className="login-form"
                        >
                            <Form.Item
                                label="用户名"
                                name="username"
                                rules={[{ required: true, message: "请输入用户名" }]}
                            >
                                <Input value={username} onChange={(e) => setUsername(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="密码"
                                name="password"
                                rules={[{ required: true, message: "请输入密码" }]}
                            >
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item wrapperCol={{ offset: 2, span: 20 }} style={{ marginTop: "40px" }}>
                                <Button type="primary" htmlType="submit" block style={{ height: "56PX", borderRadius: "12PX" }} onClick={() => login(username, password, dispatch, router)} disabled={username === "" || password === ""}>登录</Button>
                            </Form.Item>
                        </Form>
                    </Tabs.TabPane>
                    <Tabs.TabPane tab="注册" key="2">
                        <Form
                            name="register"
                            className="register-form"
                        >
                            <Form.Item
                                label="用户名"
                                name="username"
                                rules={[{ required: true, message: "请输入用户名" }]}
                            >
                                <Input value={username} onChange={(e) => setUsername(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="密码"
                                name="password"
                                rules={[{ required: true, message: "请输入密码" }]}
                            >
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="确认密码"
                                name="confirmed password"
                                dependencies={["password"]}
                                rules={[
                                    {
                                        required: true,
                                    },
                                    ({ getFieldValue }) => ({
                                        validator(_, value) {
                                            if (!value || getFieldValue("password") === value) {
                                                return Promise.resolve();
                                            }
                                            return Promise.reject(new Error("两次输入的密码不一致"));
                                        },
                                    }),
                                ]}
                            >
                                <Input.Password value={confirmedPassword} onChange={(e) => setConfirmedPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item wrapperCol={{ offset: 2, span: 20 }} style={{ marginTop: "40px" }}>
                                <Button type="primary" htmlType="submit" block style={{ height: "56PX", borderRadius: "12PX" }} onClick={() => register(username, password, dispatch, router)} disabled={username === "" || password === "" || password !== confirmedPassword}>注册</Button>
                            </Form.Item>
                        </Form>
                    </Tabs.TabPane>
                </Tabs>
            </Card>
        </div>
    );
};

export default LoginScreen;
