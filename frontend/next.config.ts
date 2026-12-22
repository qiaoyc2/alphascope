import type { NextConfig } from "next";

const configured = new URL(process.env.NEXT_PUBLIC_ALPHASCOPE_API_ORIGIN || "http://127.0.0.1:8000");
if (configured.protocol !== "http:" || !["localhost", "127.0.0.1", "[::1]"].includes(configured.hostname) ||
    configured.username || configured.password || configured.pathname !== "/" || configured.search || configured.hash) {
  throw new Error("NEXT_PUBLIC_ALPHASCOPE_API_ORIGIN must be a loopback HTTP origin.");
}

const dev = process.env.NODE_ENV === "development";
const csp = [
  "default-src 'none'",
  "base-uri 'none'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  "script-src 'self' 'unsafe-inline'" + (dev ? " 'unsafe-eval'" : ""),
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self'",
  "img-src 'self' data: blob:",
  "connect-src 'self' " + configured.origin + (dev ? " ws://127.0.0.1:3000 ws://localhost:3000" : ""),
].join("; ");

const config: NextConfig = {
  poweredByHeader: false,
  devIndicators: false,
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "Content-Security-Policy", value: csp },
        { key: "Referrer-Policy", value: "no-referrer" },
        { key: "X-Content-Type-Options", value: "nosniff" },
      ],
    }];
  },
};

export default config;
