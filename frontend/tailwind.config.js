/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        navy: {
          950: "#050A14",
          900: "#0A1222",
          800: "#101B31",
          700: "#1B2A47",
          600: "#273B61",
        },
        industrial: {
          blue: "#3B82F6",
          cyan: "#06B6D4",
          amber: "#F59E0B",
          emerald: "#10B981",
          rose: "#F43F5E",
        },
      },
    },
  },
  plugins: [],
};
