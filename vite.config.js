import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  // Allow WASM from mediapipe
  optimizeDeps: {
    exclude: ['@mediapipe/tasks-vision'],
  },
})
