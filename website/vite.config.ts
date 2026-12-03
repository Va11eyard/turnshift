import path from "path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// VITE_BASENAME is the subfolder the site is served from, without a trailing
// slash: "/turnshift" on GitHub Pages, empty when served from the domain root.
const basename = (process.env.VITE_BASENAME || "").replace(/\/+$/, "")

// https://vite.dev/config/
export default defineConfig({
  base: `${basename}/`,
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  define: {
    "import.meta.env.VITE_BASENAME": JSON.stringify(basename),
  },
})
