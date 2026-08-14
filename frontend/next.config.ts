import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    // Caddy proxies eurekai.localhost → :3050; /api/* reaches FastAPI via this rewrite.
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8050/api/:path*",
      },
    ];
  },
};

export default nextConfig;
