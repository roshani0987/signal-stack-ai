/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#07070B",
        charcoal: "#0D0E14",
        panel: "#13151F",
        panelHover: "#191C2A",
        borderDark: "#232638",
        accentPurple: "#8B5CF6",
        accentBlue: "#3B82F6",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
