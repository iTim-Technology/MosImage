import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// MOSIMAGE_ENGINE_URL points the UI at an engine on another computer, such as
// https://studio.example.ts.net:8443; the Tauri shell then starts no engine of
// its own. MOSIMAGE_PORT moves the local engine off 8000, for example when
// Windows has reserved that port. The Tauri shell reads both at build time too.
const engineUrl = process.env.MOSIMAGE_ENGINE_URL?.trim().replace(/\/+$/, "");
const enginePort = process.env.MOSIMAGE_PORT;
const apiBase = engineUrl || (enginePort ? `http://127.0.0.1:${enginePort}` : undefined);

export default defineConfig({
  plugins: [react()],
  define: apiBase && !process.env.VITE_API_BASE_URL
    ? { "import.meta.env.VITE_API_BASE_URL": JSON.stringify(apiBase) }
    : {},
  server: {
    port: 5173,
    strictPort: true,
  },
});
