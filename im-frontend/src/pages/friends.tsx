import { Input, Button, Layout, Flex, Divider, Tag, Space, List, Card, Popover, Avatar, Popconfirm } from "antd";
import { useState, useEffect } from "react";
import { useRouter } from "next/router";
import { EditTwoTone, CheckOutlined, ArrowLeftOutlined} from "@ant-design/icons";
import { RootState, getToken } from "../redux/store";
import { useSelector } from "react-redux";
import SearchFriendsModal from "../components/SearchFriends";
import styles from "../components/HomeLayout.module.css";
import type { SearchProps } from "antd/es/input/Search";
import { addFriend, search, deleteFriend, group, getFriendsList } from "../utils/api";
import { useSearchParams } from "next/navigation";
const { Header, Sider, Content } = Layout;
const { Search } = Input;

const Friends = () => {
    const router = useRouter();
    const searchParams = useSearchParams();
    const user_id = Number(searchParams.get("userId"));
    const token = useSelector((state: RootState) => getToken(state, user_id));
    const [currentFriend, setcurrentFriend] = useState(-1);
    const [friendList, setfriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);
    const [searchList, setsearchList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
    const [showSearchList, setshowSearchList] = useState(false);
    const [editGroup, seteditGroup] = useState(false);

    useEffect(() => {
        getFriendsList(token, user_id, setfriendList);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);


    const updateFriendGroup = (index: number, newValue: string) => {
        if (index !== -1) {
            setfriendList(prevList => {
                return prevList.map((friend, i) => {
                    if (i === index) {
                        return { ...friend, group: newValue };
                    }
                    return friend;
                });
            });
        }
    };
    const onSearch: SearchProps["onSearch"] = (value, _e, info) => {
        search(setsearchList, value);
        setshowSearchList(true);
    };

    const HandleInvisibleFunction = (id: number) => {};

    return (
        <Flex gap="middle" wrap="wrap">
            <Layout className={styles.layout}>
                <Sider width="35%" className={styles.sider} style={{ backgroundColor: "#ffffff" }}>
                    <div style={{ display: "flex", flexDirection: "column", paddingTop: "7%", height: "15%" }}>
                        <div style={{ display: "flex", flexDirection: "row", alignItems: "center", justifyContent: "center" }}>
                            <ArrowLeftOutlined style={{ marginLeft: "3%", fontSize: "24px", color: "#5e6984" }} onClick={() => router.push({pathname: "/home", query: {userId: user_id}})} />
                            <Search placeholder="Search..." allowClear style={{ width: "80%", margin: "0 auto", border: "1px solid #3455ca", borderRadius: "7px" }} onSearch={onSearch} />
                        </div>
                        <Divider style={{ marginTop: "5%", borderBottom: "1px solid #ccc" }} />
                    </div>
                    <div style={{ height: "82%", overflowY: "auto" }}>
                        <List
                            itemLayout="horizontal"
                            dataSource={friendList}
                            renderItem={(item, index) => (
                                <List.Item
                                    className={(currentFriend === -1) ? undefined : friendList[currentFriend].id === item.id ? `${styles.listItem} ${styles.clicked}` : styles.listItem}
                                    onClick={() => setcurrentFriend(index)} >
                                    <div style={{ width: "100%", marginLeft: "2vh" }}>
                                        <div className={styles.listItemContent}>
                                            <List.Item.Meta
                                                avatar={<Avatar src={item.avatar} />}
                                                title={
                                                    <div style={{ display: "flex", alignItems: "center" }}>
                                                        <span style={{ marginRight: 8 }}>{item.convName}</span>
                                                        <Tag style={{ color: "#8c8a8a" }}>{item.group}</Tag>
                                                    </div>
                                                }
                                            />
                                        </div>
                                    </div>
                                </List.Item>
                            )}
                        />
                    </div>
                </Sider>
                <Layout>
                    <Header className={styles.header}></Header>
                    <Content className={styles.content}>
                        <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100%" }}>
                            {((currentFriend !== -1 && friendList[currentFriend])) ? (
                                <Card style={{ width: "50%", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", padding: "0" }}>
                                    <div style={{ display: "flex", alignItems: "center" }}>
                                        <Avatar src={currentFriend === -1 ? undefined : friendList[currentFriend].avatar} size={70} />
                                        <span style={{ fontSize: "30px", fontWeight: "bold", marginLeft: "5vh" }}>{(currentFriend === -1) ? undefined : friendList[currentFriend].convName}</span>
                                    </div>
                                    <Divider style={{ width: "100%", marginTop: "2vh", borderBottom: "1px solid #ccc" }} />
                                    <div style={{ display: "flex", alignItems: "center" }}>
                                        {editGroup ? (
                                            <>
                                                <div style={{ display: "flex", alignItems: "center" }}>
                                                    <Space>
                                                        <span style={{ fontSize: "20px" }}>分组</span>
                                                        <Input value={(currentFriend === -1) ? undefined : friendList[currentFriend].group} onChange={(e) => { updateFriendGroup(currentFriend, e.target.value); }} />
                                                        <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={() => group(token, user_id, (currentFriend === -1) ? undefined : friendList[currentFriend].id, (currentFriend === -1) ? undefined : friendList[currentFriend].group, seteditGroup)} >保存修改 </Button>
                                                    </Space>
                                                </div>
                                            </>
                                        ) : (
                                            <div style={{ display: "flex", justifyContent: "space-between" }}>
                                                <span style={{ fontSize: "20px" }}>{"分组"}</span>
                                                <span style={{ fontSize: "20px", fontWeight: "bold", marginLeft: "15vh" }}>{(currentFriend === -1) ? undefined : friendList[currentFriend].group}</span>
                                                <EditTwoTone onClick={() => seteditGroup(true)} />
                                            </div>
                                        )}
                                        <div />
                                    </div>
                                    <Button style={{ marginTop: "8%", marginBottom: "13%", marginLeft: "30%" }} type="primary" danger onClick={() => deleteFriend(token, user_id, (currentFriend === -1) ? undefined : friendList[currentFriend].id, setfriendList, currentFriend)} >删除好友</Button>
                                </Card>) : <div></div>}
                        </div>
                    </Content>
                </Layout>
            </Layout>
            <SearchFriendsModal setChatUpdate={()=>{}} searchList={searchList} addFriend={addFriend} token={token} userId={user_id} showsearchList={showSearchList} setshowsearchList={setshowSearchList}type="search"handleInvisible={HandleInvisibleFunction}></SearchFriendsModal>
        </Flex>
    );
};
export default Friends;
