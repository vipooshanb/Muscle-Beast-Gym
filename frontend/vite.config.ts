import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// changeOrigin stays off: the backend compares the address with where the request comes from.
const proxy = { '/api': { target: process.env.API_URL ?? 'http://127.0.0.1:8000', changeOrigin: false } }

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: { proxy },
  preview: { proxy }, // the end-to-end tests use the built site
  test: { include: ['src/**/*.test.ts'] },
})
