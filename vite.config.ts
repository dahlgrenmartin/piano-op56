import { defineConfig } from 'vite';
export default defineConfig({ base: './', server: { port: 5656, strictPort: true }, preview: { port: 5657 }, build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 2000 } });
