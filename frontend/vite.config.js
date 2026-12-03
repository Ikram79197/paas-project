import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En dev, /api/* est redirige vers l'API FastAPI (pas de probleme de CORS).
// En production, Nginx fera la meme redirection.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5180,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
