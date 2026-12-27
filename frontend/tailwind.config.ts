import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#17110C",
        parchment: "#FAF8F5",
        tealguard: "#0F5C6E",
        champagne: "#A67132",
      },
    },
  },
  plugins: [],
};

export default config;
