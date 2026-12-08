import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
// Dev only: when VITE_API_BASE_URL is empty, /api is proxied to the local FastAPI. Production builds must set VITE_API_BASE_URL.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return { plugins: [react()], server: { port: 5173, proxy: env.VITE_API_BASE_URL ? undefined : { "/api": "http://127.0.0.1:8000" } } };
});
