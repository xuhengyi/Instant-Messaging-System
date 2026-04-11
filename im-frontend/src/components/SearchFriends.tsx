import { Button, Modal, List, Avatar } from "antd";
import styles from "../components/HomeLayout.module.css";
interface SearchFriendsModalProps {
    searchList: {
        id: number; convName: string; avatar: string;
    }[];
    addFriend: (token: string, userId: number, targetUserId: number) => Promise<void> | void;
    token: string;
    userId: number;
    showsearchList: boolean;
    setshowsearchList: (showsearchList: boolean) => void;
    type: "search" | "requests"
    handleInvisible: (id: number) => void;
    setChatUpdate: (value: number) => void;
}
const SearchFriendsModal: React.FC<SearchFriendsModalProps> = ({ setChatUpdate,searchList, addFriend, token, userId, showsearchList, setshowsearchList, type, handleInvisible }) => {
    return (
        <Modal title={<div style={{ textAlign: "center", marginTop: "20px", fontWeight: "bold", marginBottom: "20px" }}>{type === "search" ? "搜索结果" : "申请列表"}</div>} open={showsearchList} onOk={() => setshowsearchList(false)} onCancel={() => setshowsearchList(false)}>
            <div style={{maxHeight:"60vh",overflowY: "auto", marginBottom: "10%" }}>
                <List
                    itemLayout="horizontal"
                    dataSource={searchList}
                    renderItem={(item,) => (
                        <List.Item
                            className={styles.listItem}>
                            <div style={{ width: "100%", marginLeft: "2vh" }}>
                                <div className={styles.listItemContent}>
                                    <List.Item.Meta
                                        avatar={<Avatar src={item.avatar} />}
                                        title={
                                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                                                <span style={{ marginRight: 8 }}>{item.convName}</span>
                                                <Button style={{ color: "#fff" }} type="primary" onClick={() => {
                                                    addFriend(token, userId, item.id);
                                                    handleInvisible(item.id);
                                                    setChatUpdate(Date.now());
                                                }}>{type === "search" ? "添加好友" : "同意申请"}</Button>
                                            </div>
                                        }
                                    />
                                </div>
                            </div>
                        </List.Item>
                    )}
                />
            </div>
        </Modal>
    );
};
export default SearchFriendsModal;
