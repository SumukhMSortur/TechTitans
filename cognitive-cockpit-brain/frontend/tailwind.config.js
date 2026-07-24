/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cockpitBg: "#0B0E14",
        cockpitPanel: "#131826",
        cockpitBorder: "#1F2937",
        accentCyan: "#00D9FF",
        accentAmber: "#FFB020",
        accentRed: "#FF3B4E",
        accentGreen: "#2ED47A",
        textPrimary: "#F5F7FA",
        textSecondary: "#8A94A6",
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      }
    },
  },
  plugins: [],
}
