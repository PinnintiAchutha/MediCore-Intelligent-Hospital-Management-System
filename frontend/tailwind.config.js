/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        medicore: {
          50: "#eef6ff",
          100: "#d9ebff",
          500: "#1d6fe8",
          600: "#1557c0",
          700: "#12469c",
          900: "#0c2b63",
        },
        clinical: {
          teal: "#0d9488",
          emerald: "#059669",
          amber: "#d97706",
          rose: "#e11d48",
        },
      },
    },
  },
  plugins: [],
};
