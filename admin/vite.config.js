import { defineConfig } from 'vite';

export default defineConfig(({ mode }) => ({
  base: mode === 'production' ? '/proana/admin/' : '/',
  build: {
    outDir: '../backend/app/static/admin',
    emptyOutDir: true,
  },
}));
