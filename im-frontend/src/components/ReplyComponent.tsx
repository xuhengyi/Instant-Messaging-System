import { Button } from "antd";
import React,{useState} from "react";
import { CloseOutlined } from "@ant-design/icons";


export interface ReplyButtonProps {
    setReplyMessage: (messageId: number) => void;
    closePopOver: () => void;
  messageId: number;
  replyCount?: number;
  deleteMessage: (messageId: number) => Promise<void>;
  canDelete: boolean;
}

export const replyButton: React.FC<ReplyButtonProps> = ({
  setReplyMessage,
  closePopOver,
  messageId,
  replyCount,
  deleteMessage,
  canDelete,
}) => {
  const onClick = () => {
        setReplyMessage(messageId);
        closePopOver();
    };

    return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between"}}>
        <a type="primary" onClick={onClick}>
          回复
        </a>
        {canDelete ? (
          <>
            <span style={{marginInline:"4px"}}>|</span>
            <a onClick={async () => {await deleteMessage(messageId);}}>删除</a>
          </>
        ) : null}
        {(replyCount && replyCount > 0)?(<span>{" | 回复数: " + replyCount}</span>):<></>}
        </div>
    );
};

// 输入框的提示正在回复消息的组件
export interface RepliedTextDisplayProps{
    repliedUsername: string;
    repliedText: string;
    clearRepliedText: () => void; // 关闭
}

export const RepliedTextDisplay: React.FC<RepliedTextDisplayProps> = ({
    repliedUsername,
    repliedText,
    clearRepliedText
}) => {
  const [showBox, setShowBox] = useState(true);

  const handleClose = () => {
    setShowBox(false);
    clearRepliedText();
  };

  return (
    <>
      {showBox && (
        <div
          style={{
            backgroundColor: "lightgray",
            padding: "10px",
            display: "flex",
            alignItems: "center",
            width:"100%",
            justifyContent: "space-between",
            borderRadius: "10px",
            marginBottom: "4px",
          }}
        >
          <span>{repliedUsername} : {repliedText}</span>
          <CloseOutlined onClick={handleClose} style={{ cursor: "pointer" }} />
        </div>
      )}
    </>
  );
};

// 聊天气泡中的显示回复文本
export interface RepliedTextDisplayBubbleProps{
    repliedUsername: string;
    repliedText: string;
    jumpToReply: () => void;
}

export const RepliedTextDisplayBubble: React.FC<RepliedTextDisplayBubbleProps> = ({
    repliedUsername,
    repliedText,
    jumpToReply
}) => {
  return (
    <>
      <div
    style={{
      backgroundColor: "#e8e8e8",
      color: "797979",
      padding: "3px",
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      borderRadius: "2px",
      marginTop: "2px",
        }}
        onClick={()=>jumpToReply()}
  >
    <span >{repliedUsername} : {repliedText}</span>
  </div>
    </>
    );
};


