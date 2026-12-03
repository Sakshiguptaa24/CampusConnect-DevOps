/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          bg: '#070B14',
          bgSecondary: '#0B1220',
          card: '#101A2C',
          surface: '#152238',
          hover: '#1A2942',
          border: 'rgba(148, 163, 184, 0.12)',
          borderHover: 'rgba(139, 92, 246, 0.35)',
          borderCyan: 'rgba(34, 211, 238, 0.35)',
          text: '#F8FAFC',
          muted: '#94A3B8',
          subtle: '#64748B',
          glass: 'rgba(255, 255, 255, 0.035)',
        },
        futuristic: {
          violet: '#8B5CF6',
          blue: '#3B82F6',
          cyan: '#22D3EE',
          pink: '#D946EF',
          indigo: '#6366F1',
        },
        primary: {
          DEFAULT: '#8B5CF6',
          50: '#F5F3FF',
          100: '#EDE9FE',
          200: '#DDD6FE',
          300: '#C4B5FD',
          400: '#A78BFA',
          500: '#8B5CF6',
          600: '#7C3AED',
          700: '#6D28D9',
          800: '#5B21B6',
          900: '#4C1D95',
        },
        accent: {
          DEFAULT: '#22D3EE',
          cyan: '#22D3EE',
          blue: '#3B82F6',
          violet: '#8B5CF6',
          pink: '#D946EF',
        },
        status: {
          success: '#22C55E',
          warning: '#F59E0B',
          danger: '#EF4444',
          info: '#22D3EE',
        },
      },
      boxShadow: {
        'glow-violet': '0 0 30px -5px rgba(139, 92, 246, 0.4)',
        'glow-cyan': '0 0 30px -5px rgba(34, 211, 238, 0.4)',
        'glow-blue': '0 0 30px -5px rgba(59, 130, 246, 0.4)',
        'glow-pink': '0 0 30px -5px rgba(217, 70, 239, 0.4)',
        'card': '0 8px 32px 0 rgba(0, 0, 0, 0.45)',
        'glass': '0 8px 32px 0 rgba(31, 38, 135, 0.25)',
      },
      backgroundImage: {
        'tech-grid': 'radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1px)',
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'neural-mesh': 'linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(34, 211, 238, 0.15) 50%, rgba(217, 70, 239, 0.15) 100%)',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(12px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        pulseGlow: {
          '0%, 100%': { opacity: '0.4', transform: 'scale(1)' },
          '50%': { opacity: '0.8', transform: 'scale(1.05)' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-8px)' },
        },
      },
      animation: {
        fadeIn: 'fadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        slideUp: 'slideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        pulseGlow: 'pulseGlow 4s ease-in-out infinite',
        float: 'float 6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
