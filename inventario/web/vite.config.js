import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // Compilado, Django sirve los archivos desde /static/. En desarrollo, Vite reenvía la API a Django.
  base: command === 'build' ? '/static/' : '/',
  build: { outDir: '../dist', emptyOutDir: true },
  server: { proxy: { '/inventario/api': 'http://127.0.0.1:8000', '/admin': 'http://127.0.0.1:8000' } },
}))
