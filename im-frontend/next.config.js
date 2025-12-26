/** @type {import('next').NextConfig} */

// Change to your backend URL in production
const BACKEND_URL = process.env.NEXT_PUBLIC_PRODUCT ? "https://im-backend-10kgFishToday.app.secoder.net/" : "http://127.0.0.1:8000/";

const nextConfig = {
    output: "standalone",
    reactStrictMode: false, /* @note: To prevent duplicated call of useEffect */
    swcMinify: true,

    async rewrites() {
        return [{
            source: "/api/:path*",
            destination:  BACKEND_URL+":path*",
        }];
    }
};

// eslint-disable-next-line no-undef
module.exports = nextConfig;
