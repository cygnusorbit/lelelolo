/** @type {import('next').NextConfig} */
const nextConfig = {
  // The shared packages are TypeScript source, so Next compiles them too.
  transpilePackages: ['@lelelolo/tokens', '@lelelolo/types'],
  reactStrictMode: true,
};
export default nextConfig;
