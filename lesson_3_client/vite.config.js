import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // כל קריאה ל-/api מועברת לשרת ה-FastAPI (פורט 8000), בלי הקידומת /api.
    // כך אין צורך בהגדרות CORS בשרת.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
