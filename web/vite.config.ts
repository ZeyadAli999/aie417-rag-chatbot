import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwind()],
  server: { proxy: { '/api': 'http://127.0.0.1:8502' } },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/highlight.js/')) return 'syntax'
          if (id.includes('/node_modules/motion-') || id.includes('/node_modules/framer-motion/')) return 'motion'
        },
      },
    },
  },
})
