/**
 * @note 本文件是一个网络请求 wrapper 示例，其作用是将所有网络请求汇总到一个函数内处理
 *       我们推荐你在大作业中也尝试写一个网络请求 wrapper，本文件可以用作参考
 */

import store, { getToken } from "../redux/store";
import { resetAuth } from "../redux/auth";

export enum NetworkErrorType {
    UNAUTHORIZED,
    REJECTED,
    CORRUPTED_RESPONSE,
    UNKNOWN_ERROR,
}

export class NetworkError extends Error {
    type: NetworkErrorType;
    message: string;

    constructor(
        _type: NetworkErrorType,
        _message: string,
    ) {
        super(_message);

        this.type = _type;
        this.message = _message;
    }

    toString(): string { return this.message; }
    valueOf(): string { return this.message; }
}

const getBrowserBackendOrigin = () => {
    const explicitOrigin = process.env.NEXT_PUBLIC_BROWSER_BACKEND_URL;
    if (typeof window !== "undefined") {
        const { protocol, hostname, port } = window.location;
        if (explicitOrigin) {
            try {
                const explicitUrl = new URL(explicitOrigin);
                return `${explicitUrl.protocol}//${hostname}${explicitUrl.port ? `:${explicitUrl.port}` : ""}`;
            }
            catch {
                return explicitOrigin.replace(/\/$/, "");
            }
        }
        if (port === "13000") {
            return `${protocol}//${hostname}:18000`;
        }
        if (port === "3000") {
            return `${protocol}//${hostname}:8000`;
        }
    }
    if (explicitOrigin) {
        return explicitOrigin.replace(/\/$/, "");
    }
    return "";
};

const normalizeRequestUrl = (url: string) => {
    if (!url.startsWith("/api/")) {
        return url;
    }
    const backendOrigin = getBrowserBackendOrigin();
    if (!backendOrigin) {
        return url;
    }
    return `${backendOrigin}${url.slice(4)}`;
};

export const request = async (
    url: string,
    method: "GET" | "POST" | "PUT" | "DELETE",
    needAuth: boolean,
    userId?: number,
    body?: object,
) => {
    const headers = new Headers();
    headers.append("Content-Type", "application/json");
    if (needAuth) {
        const token = getToken(store.getState(), userId);
        headers.append("Authorization", token);
    }

    const response = await fetch(normalizeRequestUrl(url), {
        method,
        body: body && JSON.stringify(body),
        headers,
    });

    const data = await response.json();
    const code = Number(data.code);

    // HTTP status 401
    if (response.status === 401 && code === 2) {
        store.dispatch(resetAuth());
        if (typeof window !== "undefined") {
            localStorage.removeItem("reduxState");
            if (window.location.pathname !== "/") {
                window.location.assign("/");
            }
        }
        throw new NetworkError(
            NetworkErrorType.UNAUTHORIZED,
            "[401] " + data.info,
        );
    }
    else if (response.status === 401) {
        throw new NetworkError(
            NetworkErrorType.CORRUPTED_RESPONSE,
            "[401] " + data.info,
        );
    }

    // HTTP status 403
    if (response.status === 403 && code === 3) {
        throw new NetworkError(
            NetworkErrorType.REJECTED,
            "[403] " + data.info,
        );
    }
    else if (response.status === 403) {
        throw new NetworkError(
            NetworkErrorType.CORRUPTED_RESPONSE,
            "[403] " + data.info,
        );
    }

    // HTTP status 200
    if (response.status === 200 && code === 0) {
        return { ...data, code: undefined };
    }
    else if (response.status === 200) {
        throw new NetworkError(
            NetworkErrorType.CORRUPTED_RESPONSE,
            "[200] " + data.info,
        );
    }

    /**
     * @note 这里的错误处理显然是粗糙的，根据 HTTP status 和 code 的不同应该有更精细的处理
     *       在大作业中，可以尝试编写更为精细的错误处理代码以理清网络请求逻辑
     */
    throw new NetworkError(
        NetworkErrorType.UNKNOWN_ERROR,
        `[${response.status}] ` + data.info,
    );
};

export const wrapQueryString = (
    url: string,
    queryParam: object
) => {
    const entries = Object.entries(queryParam);
    url += "?";
    for (const [key, value] of entries){
        url += `${encodeURIComponent(key)}=${encodeURIComponent(value ? String(value) : "")}&`;
    }
    return url;
};
