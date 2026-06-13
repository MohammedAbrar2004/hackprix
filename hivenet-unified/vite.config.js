import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import path from 'path';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    proxy: {
      '/finbot': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/finbot/, ''),
      },
      '/logbot': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/logbot/, ''),
      },
      '/hrbot': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/hrbot/, ''),
        configure: (proxy) => {
          proxy.on('error', (err, _req, res) => {
            console.error('[hrbot proxy] backend unreachable:', err.message);
            res.writeHead(503, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({
              error: 'HRBot backend is not running. Start it with: cd hrbot && npm run dev',
            }));
          });
          proxy.on('proxyReq', (proxyReq, req) => {
            console.log(`[hrbot proxy] ${req.method} ${req.url}`);
          });
        },
      },
    },
  },
});
