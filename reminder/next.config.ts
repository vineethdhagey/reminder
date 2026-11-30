import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,

  // This rewrites API calls to your Flask backend
  async rewrites() {
    return [
      {
        source: "/api/:path*", // Any call to /api/*
        destination: "http://127.0.0.1:5000/:path*", // Flask server in dev
      },
    ];
  },
};

export default nextConfig;