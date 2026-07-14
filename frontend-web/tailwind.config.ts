import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./hooks/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "var(--color-canvas)",
        sidebar: "var(--color-sidebar)",
        panel: "var(--color-panel)",
        "panel-2": "var(--color-panel-2)",
        border: "var(--color-border-strong)",
        text: "var(--color-text)",
        muted: "var(--color-muted)",
        subtle: "var(--color-subtle)",
        accent: "rgb(var(--color-accent-rgb) / <alpha-value>)",
        cyan: "#30D5C8",
        success: "rgb(var(--color-success-rgb) / <alpha-value>)",
        warning: "rgb(var(--color-warning-rgb) / <alpha-value>)",
        danger: "rgb(var(--color-danger-rgb) / <alpha-value>)",
        review: "rgb(var(--color-review-rgb) / <alpha-value>)",
        orange: "rgb(var(--color-orange-rgb) / <alpha-value>)",
      },
      borderRadius: {
        card: "var(--radius-card)",
        control: "var(--radius-control)",
      },
      boxShadow: {
        soft: "var(--shadow-soft)",
        float: "var(--shadow-float)",
        control: "var(--shadow-control)",
      },
      fontFamily: {
        sans: ["SF Pro Display", "SF Pro Text", "Inter", "system-ui", "Segoe UI", "Arial", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
