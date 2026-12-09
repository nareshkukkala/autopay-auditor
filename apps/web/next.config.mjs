/** @type {import('next').NextConfig} */
const nextConfig = {
  // qpdf-wasm references Node's fs/path behind runtime checks; the browser build stubs them
  turbopack: { root: import.meta.dirname, resolveAlias: { fs: { browser: "./lib/empty.ts" }, path: { browser: "./lib/empty.ts" } } },
};
export default nextConfig;
