/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        rail: {
          bg: "#090f1a",
          panel: "#111a2b",
          card: "#162238",
          border: "#253552",
          accent: "#38bdf8",
        },
      },
    },
  },
  plugins: [],
};
