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
                    <Tabs.TabPane tab="LOGIN" key="1">
                        <Form
                            name="normal_login"
                            className="login-form"
                        >
                            <Form.Item
                                label="Username"
                                name="username"
                                rules={[{ required: true, message: "Please input your username!" }]}
                            >
                                <Input value={username} onChange={(e) => setUsername(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="Password"
                                name="password"
                                rules={[{ required: true, message: "Please input your password!" }]}
                            >
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item wrapperCol={{ offset: 2, span: 20 }} style={{ marginTop: "40px" }}>
                                <Button type="primary" htmlType="submit" block style={{ height: "56PX", borderRadius: "12PX" }} onClick={() => login(username, password, dispatch, router)} disabled={username === "" || password === ""}>Login</Button>
                            </Form.Item>
                        </Form>
                    </Tabs.TabPane>
                    <Tabs.TabPane tab="REGISTER" key="2">
                        <Form
                            name="register"
                            className="register-form"
                        >
                            <Form.Item
                                label="Username"
                                name="username"
                                rules={[{ required: true, message: "Please input your username!" }]}
                            >
                                <Input value={username} onChange={(e) => setUsername(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="Password"
                                name="password"
                                rules={[{ required: true, message: "Please input your password!" }]}
                            >
                                <Input.Password value={password} onChange={(e) => setPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item
                                label="Confirm Password"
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
                                            return Promise.reject(new Error("The new password that you entered do not match!"));
                                        },
                                    }),
                                ]}
                            >
                                <Input.Password value={confirmedPassword} onChange={(e) => setConfirmedPassword(e.target.value)} />
                            </Form.Item>
                            <Form.Item wrapperCol={{ offset: 2, span: 20 }} style={{ marginTop: "40px" }}>
                                <Button type="primary" htmlType="submit" block style={{ height: "56PX", borderRadius: "12PX" }} onClick={() => register(username, password, dispatch, router)} disabled={username === "" || password === "" || password !== confirmedPassword}>Register</Button>
                            </Form.Item>
                        </Form>
                    </Tabs.TabPane>
                </Tabs>
            </Card>
        </div>
    );
};

export default LoginScreen;