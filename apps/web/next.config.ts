import type { NextConfig } from "next";

const protectedRoutePrefixes = [
  "/admin",
  "/creels",
  "/feed",
  "/map",
  "/moderation",
  "/moderator-invite",
  "/news",
  "/onboarding",
  "/profile",
  "/profiles",
  "/request-issue",
  "/requests",
  "/rooms",
  "/settings",
  "/video-updates",
];

const noStoreHeaders = [
  {
    key: "Cache-Control",
    value: "private, no-cache, no-store, max-age=0, must-revalidate",
  },
  {
    key: "CDN-Cache-Control",
    value: "no-store",
  },
  {
    key: "Netlify-CDN-Cache-Control",
    value: "no-store",
  },
];

const nextConfig: NextConfig = {
  async headers() {
    return protectedRoutePrefixes.flatMap((route) => [
      {
        source: route,
        headers: noStoreHeaders,
      },
      {
        source: `${route}/:path*`,
        headers: noStoreHeaders,
      },
    ]);
  },
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "img.clerk.com",
      },
      {
        protocol: "https",
        hostname: "images.clerk.dev",
      },
    ],
  },
};

export default nextConfig;
