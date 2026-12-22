import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// En desarrollo, /api va a Django (runserver en el puerto 8000). En producción se usa VITE_API_URL.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
