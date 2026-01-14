module.exports = {
  content: ["./pages/*.{html,js}", "./index.html", "./js/*.js"],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#4F46E5", // indigo-600
          50: "#EEF2FF", // indigo-50
          100: "#E0E7FF", // indigo-100
          500: "#6366F1", // indigo-500
          600: "#4F46E5", // indigo-600
          700: "#4338CA", // indigo-700
        },
        secondary: {
          DEFAULT: "#64748B", // slate-500
          100: "#F1F5F9", // slate-100
          200: "#E2E8F0", // slate-200
          400: "#94A3B8", // slate-400
          500: "#64748B", // slate-500
          600: "#475569", // slate-600
        },
        accent: {
          DEFAULT: "#8B5CF6", // violet-500 - Changing to Violet for a nice contrast with Indigo
          50: "#F5F3FF", // violet-50
          100: "#EDE9FE", // violet-100
          500: "#8B5CF6", // violet-500
          600: "#7C3AED", // violet-600
        },
        background: "#F8FAFC", // slate-50 - cleaner white
        surface: "#FFFFFF", // white
        text: {
          primary: "#0F172A", // slate-900 - darker for better contrast
          secondary: "#64748B", // slate-500
        },
        success: {
          DEFAULT: "#10B981", // emerald-500
          light: "#34D399", // emerald-400
        },
        warning: {
          DEFAULT: "#F59E0B", // amber-500
          light: "#FBBF24", // amber-400
        },
        error: {
          DEFAULT: "#EF4444", // red-500
          light: "#F87171", // red-400
        },
        border: {
          DEFAULT: "#E2E8F0", // slate-200
          light: "#F1F5F9", // slate-100
        },
      },
      fontFamily: {
        sans: ['"Inter"', 'sans-serif'], // Inter is better for UI than Source Sans
        heading: ['"Plus Jakarta Sans"', 'sans-serif'], // Modern geometric sans
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      fontSize: {
        'xs': ['0.75rem', { lineHeight: '1.5' }],
        'sm': ['0.875rem', { lineHeight: '1.5' }],
        'base': ['1rem', { lineHeight: '1.5' }],
        'lg': ['1.125rem', { lineHeight: '1.5' }],
        'xl': ['1.25rem', { lineHeight: '1.4', letterSpacing: '-0.01em' }],
        '2xl': ['1.5rem', { lineHeight: '1.3', letterSpacing: '-0.01em' }],
        '3xl': ['1.875rem', { lineHeight: '1.2', letterSpacing: '-0.02em' }],
        '4xl': ['2.25rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
        '5xl': ['3rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
      },
      boxShadow: {
        'soft': '0 2px 10px rgba(0, 0, 0, 0.03)',
        'card': '0 4px 20px rgba(0, 0, 0, 0.05)',
        'elevated': '0 10px 30px rgba(0, 0, 0, 0.08)',
        'glow': '0 0 20px rgba(79, 70, 229, 0.3)', // Indigo glow
      },
      borderRadius: {
        'DEFAULT': '12px',
        'lg': '16px',
        'xl': '24px',
        '2xl': '32px',
      },
      transitionDuration: {
        'smooth': '200ms',
        'content': '300ms',
      },
      transitionTimingFunction: {
        'smooth': 'ease-out',
        'content': 'ease-in-out',
      },
      spacing: {
        '18': '4.5rem',
        '88': '22rem',
      },
      maxWidth: {
        'reading': '75ch',
      },
      animation: {
        'fade-in': 'fadeIn 300ms ease-in-out',
        'slide-up': 'slideUp 200ms ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}