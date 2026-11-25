import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The UI calls /chat on its own origin; Vite forwards it to the Flask API.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/chat": "http://localhost:5001" } },
});
