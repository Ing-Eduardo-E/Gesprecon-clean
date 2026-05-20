/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx,js,jsx}"],
  theme: {
    extend: {
      colors: {
        // Colores del sistema GESPRECON
        'gesprecon': {
          'primary': {
            50: '#eff6ff',
            100: '#dbeafe',
            200: '#bfdbfe',
            300: '#93c5fd',
            400: '#60a5fa', // Usado en branding
            500: '#3b82f6',
            600: '#2563eb', // Usado en botones principales
            700: '#1d4ed8', // Usado en hover states
            800: '#1e40af',
            900: '#1e3a8a',
            950: '#172554'
          },
          'neutral': {
            50: '#f8fafc',   // Fondos suaves
            100: '#f1f5f9',
            200: '#e2e8f0',  // Bordes principales
            300: '#cbd5e1',  // Texto del branding
            400: '#94a3b8',  // Iconos y texto secundario
            500: '#64748b',  // Texto terciario
            600: '#475569',  // Texto secundario
            700: '#334155',  // Etiquetas y labels
            800: '#1e293b',  // Panel branding y títulos
            900: '#0f172a',
            950: '#020617'
          },
          'success': {
            50: '#f0fdf4',
            100: '#dcfce7',
            400: '#4ade80',
            500: '#22c55e',
            600: '#16a34a',
            700: '#15803d'
          },
          'error': {
            50: '#fef2f2',
            200: '#fecaca',
            600: '#dc2626',
            700: '#b91c1c'
          },
          'brand': {
            'dark': '#1e293b',     // bg-slate-800
            'accent': '#60a5fa',   // text-blue-400
            'text': '#cbd5e1',     // text-slate-300
            'muted': '#94a3b8'     // text-slate-400
          }
        },
        // Mantener compatibilidad con shadcn/ui
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))"
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))"
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))"
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))"
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))"
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))"
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))"
        }
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)"
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'gesprecon': '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
        'gesprecon-lg': '0 25px 50px -12px rgba(0, 0, 0, 0.25)'
      },
      animation: {
        'fade-in': 'fadeIn 0.2s ease-in-out',
        'slide-in': 'slideIn 0.3s ease-out'
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' }
        },
        slideIn: {
          '0%': { transform: 'translateY(-10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' }
        }
      }
    }
  },
  // Tailwind v4 + CSS-first: usamos `tw-animate-css` vía `@import "tw-animate-css";` en `src/index.css`.
  // No usamos `tailwindcss-animate` (plugin JS) para evitar dependencias y problemas con ESM.
  plugins: []
}