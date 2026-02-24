/** @type {import('next').NextConfig} */
const nextConfig = {
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreDuringBuilds: true,
  },
//   output: 'export',
//   trailingSlash: true,
//   images: {
//     unoptimized: true
//   },
//   distDir: 'out'
}
 
module.exports = nextConfig