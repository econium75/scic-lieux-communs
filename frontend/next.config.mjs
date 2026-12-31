/** @type {import('next').NextConfig} */
const nextConfig = {
  // Téo n'utilise pas next/image : on désactive l'optimiseur d'images (/_next/image), visé par plusieurs avis de sécurité.
  images: { unoptimized: true },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
