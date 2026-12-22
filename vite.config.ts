import { readdirSync, statSync } from 'node:fs';
import { defineConfig } from 'vite';

/** how much a visitor downloads before the piano can be shown. The start page counts towards it */
const size = (dir: string): number => readdirSync(dir, { withFileTypes: true }).reduce((n, f) => n + (f.isDirectory() ? (/^(fonts|load)$/.test(f.name) ? 0 : size(`${dir}/${f.name}`)) : statSync(`${dir}/${f.name}`).size), 0);
export default defineConfig({ base: './', define: { __BYTES__: size(`${import.meta.dirname}/public/assets`) }, server: { port: 5656, strictPort: true }, preview: { port: 5657 }, build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 2000 } });
