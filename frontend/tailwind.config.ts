import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        comic: ["'Bangers'", "'Comic Neue'", "Impact", "sans-serif"],
      },
      colors: {
        ink: "#0f172a",
        pop: {
          yellow: "#facc15",
          red: "#ef4444",
          blue: "#3b82f6",
          purple: "#8b5cf6",
          emerald: "#10b981",
        },
      },
      boxShadow: {
        comic: "4px 4px 0px #0f172a",
        "comic-lg": "6px 6px 0px #0f172a",
        "comic-sm": "2px 2px 0px #0f172a",
      },
    },
  },
  plugins: [],
};

export default config;
