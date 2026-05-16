import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#f7f8fb",
        ink: "#172033",
        muted: "#667085",
        line: "#dde3ee",
        accent: "#2563eb",
        success: "#15803d",
        warning: "#b45309",
        danger: "#b42318"
      },
      boxShadow: {
        soft: "0 12px 36px rgba(15, 23, 42, 0.08)"
      }
    }
  },
  plugins: []
};

export default config;

