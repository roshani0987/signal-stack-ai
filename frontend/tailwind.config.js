/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#FFFFFF",
        charcoal: "#F8FAFC",
        panel: "#FFFFFF",
        panelHover: "#F1F5F9",
        borderDark: "#E2E8F0",
        accentPurple: "#7C3AED",
        accentBlue: "#2563EB",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
