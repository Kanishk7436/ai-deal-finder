/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060d14",
          900: "#0D1B2A",
          800: "#112236",
          700: "#162d47",
          600: "#1d3d61",
          500: "#245080",
        },
        gold: {
          500: "#C9A84C",
          400: "#d4b560",
          300: "#e0c87a",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
