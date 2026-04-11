import { useEffect } from "react";
import { useRouter } from "next/router";


export const useRequireAuth = (userId: number, token: string) => {
    const router = useRouter();

    useEffect(() => {
        if (!router.isReady) {
            return;
        }
        if (!userId || !token) {
            router.replace("/");
        }
    }, [router, token, userId]);
};
