import { request, wrapQueryString } from "./network";


export interface CreateArgs {
    userId: number;
    conversationName: string;
    members: number[];
}

export async function Create({
    userId,
    conversationName,
    members,
}: CreateArgs) {
    const data = await request(
        "/api/conversation/create",
        "POST",
        true,
        userId,
        {
            userId,
            conversationName,
            members
        }
    );
    return data.info as string;
}

export interface InviteArgs {
    userId: number;
    inviteUserId: number;
    conversationId: number;
}
export async function Invite({
    userId,
    inviteUserId,
    conversationId,
}: InviteArgs) {
    const data = await request(
        "/api/conversation/invite",
        "POST",
        true,
        userId,
        {
            userId,
            inviteUserId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface QuitArgs {
    userId: number;
    conversationId: number;
}
export async function Quit({
    userId,
    conversationId,
}: QuitArgs) {
    const data = await request(
        "/api/conversation/quit",
        "POST",
        true,
        userId,
        {
            userId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface OwnerArgs {
    userId: number;
    newOwnerId: number;
    conversationId: number;
}
export async function Owner({
    userId,
    newOwnerId,
    conversationId,
}: OwnerArgs) {
    const data = await request(
        "/api/conversation/owner",
        "POST",
        true,
        userId,
        {
            userId,
            newOwnerId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface AdminArgs {
    opType: string;
    userId: number;
    operateUserId: number;
    conversationId: number;
}
export async function Admin({
    opType,
    userId,
    operateUserId,
    conversationId,
}: AdminArgs) {
    const data = await request(
        "/api/conversation/admin",
        "POST",
        true,
        userId,
        {
            opType,
            userId,
            operateUserId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface RemoveArgs {
    userId: number;
    removeUserId: number;
    conversationId: number;
}
export async function Remove({
    userId,
    removeUserId,
    conversationId,
}: RemoveArgs) {
    const data = await request(
        "/api/conversation/remove",
        "POST",
        true,
        userId,
        {
            userId,
            removeUserId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface NoticeArgs {
    userId: number;
    conversationId: number;
    text: string;
}
export async function Notice({
    userId,
    conversationId,
    text,
}: NoticeArgs) {
    const data = await request(
        "/api/conversation/notice",
        "POST",
        true,
        userId,
        {
            userId,
            conversationId,
            text,
        }
    );
    return data.info as string;
}

export interface AcceptArgs {
    userId: number;
    requestId: number;
    conversationId: number;
}
export async function Accept({
    userId,
    requestId,
    conversationId,
}: AcceptArgs) {
    const data = await request(
        "/api/conversation/accept",
        "POST",
        true,
        userId,
        {
            userId,
            requestId,
            conversationId,
        }
    );
    return data.info as string;
}

export interface RequestsArgs {
    userId: number;
    conversationId: number;
}
export async function Requests({
    userId,
    conversationId,
}: RequestsArgs) {
    const data = await request(
        wrapQueryString(
            "/api/conversation/requests",
            { userId,conversationId }
        ),
        "GET",
        true,
        userId
    );
    return data.requests;
}