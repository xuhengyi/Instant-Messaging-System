import { Input, Button, Layout, Flex, Divider, Tag, Space, List, Card, Avatar, Checkbox, Empty } from "antd";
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
import { useRequireAuth } from "../utils/useRequireAuth";
const { Header, Sider, Content } = Layout;
const { Search } = Input;

const Friends = () => {
    const router = useRouter();
    const searchParams = useSearchParams();
    const user_id = Number(searchParams.get("userId"));
    const token = useSelector((state: RootState) => getToken(state, user_id));
    useRequireAuth(user_id, token);
    const [currentFriendId, setCurrentFriendId] = useState<number | null>(null);
    const [friendList, setfriendList] = useState<{ id: number; convName: string; avatar: string; group: string; member: number[] }[]>([]);
    const [searchList, setsearchList] = useState<{ id: number; convName: string; avatar: string; }[]>([]);
    const [showSearchList, setshowSearchList] = useState(false);
    const [editGroup, seteditGroup] = useState(false);
    const [selectedFriendIds, setSelectedFriendIds] = useState<number[]>([]);
    const [groupFilter, setGroupFilter] = useState<string>("全部");
    const [batchGroup, setBatchGroup] = useState("");

    useEffect(() => {
        getFriendsList(token, user_id, setfriendList);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [token, user_id]);


    const updateFriendGroup = (friendId: number, newValue: string) => {
        setfriendList(prevList => prevList.map((friend) => friend.id === friendId ? { ...friend, group: newValue } : friend));
    };
    const onSearch: SearchProps["onSearch"] = (value) => {
        search(token, setsearchList, value);
        setshowSearchList(true);
    };

    const HandleInvisibleFunction = () => {};

    const uniqueGroups = ["全部", ...Array.from(new Set(friendList.map((friend) => friend.group))).filter(Boolean)];
    const visibleFriends = friendList.filter((friend) => groupFilter === "全部" || friend.group === groupFilter);
    const currentFriend = friendList.find((friend) => friend.id === currentFriendId);

    const toggleFriendSelection = (friendId: number) => {
        setSelectedFriendIds((prev) => prev.includes(friendId) ? prev.filter((item) => item !== friendId) : [...prev, friendId]);
    };

    const applyBatchGroup = async () => {
        if (!batchGroup.trim() || selectedFriendIds.length === 0) {
            return;
        }
        for (const friendId of selectedFriendIds) {
            await group(token, user_id, friendId, batchGroup.trim(), () => undefined);
        }
        setfriendList((prev) => prev.map((friend) => selectedFriendIds.includes(friend.id) ? { ...friend, group: batchGroup.trim() } : friend));
        setSelectedFriendIds([]);
        setBatchGroup("");
    };

    if (!token) {
        return null;
    }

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
                        <Space wrap style={{ padding: "0 16px 12px" }}>
                            {uniqueGroups.map((item) => (
                                <Tag
                                    key={item}
                                    color={groupFilter === item ? "blue" : "default"}
                                    style={{ cursor: "pointer" }}
                                    onClick={() => setGroupFilter(item)}
                                >
                                    {item}
                                </Tag>
                            ))}
                        </Space>
                        <Space style={{ padding: "0 16px 12px", width: "100%" }}>
                            <Input
                                placeholder="批量设置分组"
                                value={batchGroup}
                                onChange={(event) => setBatchGroup(event.target.value)}
                            />
                            <Button type="primary" disabled={selectedFriendIds.length === 0 || !batchGroup.trim()} onClick={applyBatchGroup}>
                                批量分组
                            </Button>
                        </Space>
                        <List
                            locale={{ emptyText: <Empty description="当前筛选下暂无好友" /> }}
                            itemLayout="horizontal"
                            dataSource={visibleFriends}
                            renderItem={(item, index) => (
                                <List.Item
                                    className={currentFriendId === item.id ? `${styles.listItem} ${styles.clicked}` : styles.listItem}
                                    onClick={() => setCurrentFriendId(item.id)} >
                                    <div style={{ width: "100%", marginLeft: "2vh" }}>
                                        <div className={styles.listItemContent}>
                                            <List.Item.Meta
                                                avatar={(
                                                    <Space>
                                                        <Checkbox checked={selectedFriendIds.includes(item.id)} onChange={(event) => {
                                                            event.stopPropagation();
                                                            toggleFriendSelection(item.id);
                                                        }} />
                                                        <Avatar src={item.avatar} />
                                                    </Space>
                                                )}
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
                            {currentFriend ? (
                                <Card style={{ width: "50%", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", padding: "0" }}>
                                    <div style={{ display: "flex", alignItems: "center" }}>
                                        <Avatar src={currentFriend.avatar} size={70} />
                                        <span style={{ fontSize: "30px", fontWeight: "bold", marginLeft: "5vh" }}>{currentFriend.convName}</span>
                                    </div>
                                    <Divider style={{ width: "100%", marginTop: "2vh", borderBottom: "1px solid #ccc" }} />
                                    <div style={{ display: "flex", alignItems: "center" }}>
                                        {editGroup ? (
                                            <>
                                                <div style={{ display: "flex", alignItems: "center" }}>
                                                    <Space>
                                                        <span style={{ fontSize: "20px" }}>分组</span>
                                                        <Input value={currentFriend.group} onChange={(e) => { updateFriendGroup(currentFriend.id, e.target.value); }} />
                                                        <Button icon={<CheckOutlined style={{ color: "#52c41a" }} />} onClick={() => group(token, user_id, currentFriend.id, currentFriend.group, seteditGroup)} >保存修改 </Button>
                                                    </Space>
                                                </div>
                                            </>
                                        ) : (
                                            <div style={{ display: "flex", justifyContent: "space-between" }}>
                                                <span style={{ fontSize: "20px" }}>{"分组"}</span>
                                                <span style={{ fontSize: "20px", fontWeight: "bold", marginLeft: "15vh" }}>{currentFriend.group}</span>
                                                <EditTwoTone onClick={() => seteditGroup(true)} />
                                            </div>
                                        )}
                                        <div />
                                    </div>
                                    <Button style={{ marginTop: "8%", marginBottom: "13%", marginLeft: "30%" }} type="primary" danger onClick={() => deleteFriend(token, user_id, currentFriend.id, setfriendList, friendList.findIndex((friend) => friend.id === currentFriend.id))} >删除好友</Button>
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
