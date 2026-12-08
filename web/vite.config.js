import { defineConfig } from 'vite'
const origin = process.env.RESEARCHDOCK_API_ORIGIN || 'http://127.0.0.1:8000'
const parsed = new URL(origin)
if (parsed.protocol !== 'http:' || parsed.hostname !== '127.0.0.1' || parsed.username || parsed.password || parsed.search || parsed.hash || parsed.pathname !== '/') {
  throw new Error('Only a loopback HTTP API origin without credentials/path is supported')
}
const proxy = { '/api': { target: origin, rewrite: path => path.replace(/^\/api/, '') } }
export default defineConfig({ define: { __VUE_OPTIONS_API__: true, __VUE_PROD_DEVTOOLS__: false, __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false },
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy },
  preview: { host: '127.0.0.1', port: 5173, strictPort: true, proxy } })
