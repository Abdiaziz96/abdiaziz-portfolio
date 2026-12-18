import type { Config } from 'tailwindcss';

/**
 * Tokens lifted directly off the reference site's compiled stylesheet,
 * so the palette is matched rather than approximated:
 *
 *   #4682B4  accent (appears 15x in their CSS)   #fafafa  light surface
 *   #0B111E  dark surface                         #111A2E  dark card
 *   #93c5fd  ring stroke
 *
 * Motion tokens are lifted off the live computed styles:
 *   entrance   framer-motion, scale 0.5 -> 1, +/-50px, staggered, settles ~800ms
 *   hover      color/background/border 0.3s cubic-bezier(0.4, 0, 0.2, 1)
 *   buttons    0.15s cubic-bezier(0.4, 0, 0.2, 1)
 *   pulse ring 2s   cubic-bezier(0.4, 0, 0.6, 1) infinite
 *   ping ring  1s   cubic-bezier(0, 0, 0.2, 1)   infinite
 *   cursor     0.8s infinite
 */
const config: Config = {
  darkMode: 'class',
  content: [
    './app/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        steel: {
          DEFAULT: '#4682B4',
          deep: '#3a6e97',
          wash: '#eaf1f7',
        },
        surface: {
          light: '#fafafa',
          dark: '#0B111E',
          card: '#111A2E',
        },
        ringline: '#93c5fd',
      },
      fontFamily: {
        sans: ['Poppins', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      transitionTimingFunction: {
        // Tailwind's own default, which is what the reference inherits
        standard: 'cubic-bezier(0.4, 0, 0.2, 1)',
      },
      transitionDuration: {
        hover: '300ms',
        button: '150ms',
      },
      keyframes: {
        blink: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0' },
        },
        floaty: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-8px)' },
        },
      },
      animation: {
        // matches styles-module_blinking__ 0.8s infinite
        blink: 'blink 0.8s infinite',
        floaty: 'floaty 4s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
    },
  },
  plugins: [require('tailwind-scrollbar')],
};

export default config;
