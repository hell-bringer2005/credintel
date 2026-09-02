/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        fintech: {
          dark: '#0B0F17',
          card: '#131A29',
          border: '#1E293B',
          accent: '#10B981',
          gold: '#F59E0B',
          cyan: '#06B6D4',
          danger: '#EF4444'
        }
      }
    },
  },
  plugins: [],
}
