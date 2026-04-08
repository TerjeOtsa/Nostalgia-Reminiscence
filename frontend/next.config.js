/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    remotePatterns: [
      {
        protocol: "http",
        hostname: "localhost",
        port: "8000",
      },
    ],
  },
  async rewrites() {
    return [
      {
        source: "/files/:path*",
        destination: "http://localhost:8000/files/:path*",
      },
    ];
  },
};

module.exports = nextConfig;
