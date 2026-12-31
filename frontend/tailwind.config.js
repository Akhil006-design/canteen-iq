/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: '#173C32',
        primary: '#247A59',
        mint: '#E8F3EC',
        ivory: '#FAF9F5',
        charcoal: '#252C29',
        muted: '#77817A',
        gold: '#D6A84B',
        border: '#E5E9E5',
      },
      fontFamily: {
        display: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
