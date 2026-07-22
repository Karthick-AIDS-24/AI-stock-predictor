/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        bg: "var(--color-bg)",
        panel: "var(--color-panel)",
        panel2: "var(--color-panel2)",
        border: "var(--color-border)",
        up: "var(--color-up)",
        down: "var(--color-down)",
        caution: "var(--color-caution)",
        info: "var(--color-info)",
        muted: "var(--color-muted)",
        text: "var(--color-text)",
      },
    },
  },
  plugins: [],
};
