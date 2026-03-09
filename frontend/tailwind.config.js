/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['DM Sans', 'sans-serif'],
        mono: ['DM Mono', 'monospace'],
      },
      colors: {
        // Chat sidebar — deep slate
        slate: {
          850: '#1a2234',
          900: '#111827',
          950: '#0a0f1a',
        },
        // Amber accent — price winners, CTAs
        amber: {
          400: '#fbbf24',
          500: '#f59e0b',
        },
        // Form panel
        canvas: '#f8f7f4',
        surface: '#ffffff',
      },
      animation: {
        'slide-up':    'slideUp 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'fade-in':     'fadeIn 0.25s ease forwards',
        'slide-right': 'slideRight 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'pop':         'pop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) forwards',
        'pulse-soft':  'pulseSoft 2s ease-in-out infinite',
        'row-in':      'rowIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards',
      },
      keyframes: {
        slideUp: {
          '0%':   { opacity: 0, transform: 'translateY(16px)' },
          '100%': { opacity: 1, transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%':   { opacity: 0 },
          '100%': { opacity: 1 },
        },
        slideRight: {
          '0%':   { opacity: 0, transform: 'translateX(-12px)' },
          '100%': { opacity: 1, transform: 'translateX(0)' },
        },
        pop: {
          '0%':   { opacity: 0, transform: 'scale(0.85)' },
          '100%': { opacity: 1, transform: 'scale(1)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: 1 },
          '50%':      { opacity: 0.5 },
        },
        rowIn: {
          '0%':   { opacity: 0, transform: 'translateX(-8px)' },
          '100%': { opacity: 1, transform: 'translateX(0)' },
        },
      },
      boxShadow: {
        'form-field': '0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)',
        'card':       '0 4px 24px rgba(0,0,0,0.08), 0 1px 4px rgba(0,0,0,0.04)',
        'winner':     '0 0 0 2px #f59e0b, 0 4px 16px rgba(245,158,11,0.2)',
      },
    },
  },
  plugins: [],
}
