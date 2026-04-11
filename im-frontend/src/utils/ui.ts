import { Modal, message } from "antd";


export const notifySuccess = (content: string) => {
    message.success(content);
};

export const notifyError = (content: string) => {
    message.error(content);
};

export const notifyInfo = (content: string) => {
    message.info(content);
};

export const confirmAction = (title: string, content: string) =>
    new Promise<boolean>((resolve) => {
        Modal.confirm({
            title,
            content,
            okText: "确认",
            cancelText: "取消",
            onOk: () => resolve(true),
            onCancel: () => resolve(false),
        });
    });
