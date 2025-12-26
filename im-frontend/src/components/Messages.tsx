
import React from "react";

interface MessagesProps {
    msgs: string[];
}

const Messages: React.FC<MessagesProps> = ({msgs}) => {
    const msgList: any[]=[];
    for(let i=0; i<msgs.length;i++){
        msgList.push(
            <div key={i}>
                <p>{msgs[i]}</p>
            </div>
        );
    }
    return(
        <div style={{ display: "flex", flexDirection: "column" }}>
            {msgList}
        </div>
    );
};

export default Messages;