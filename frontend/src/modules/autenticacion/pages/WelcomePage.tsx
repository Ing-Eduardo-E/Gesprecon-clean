import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Calculator,
  Wallet,
  BookOpen,
  FileText,
  ShoppingCart,
  BarChart3,
  Users,
  Settings,
  ChevronRight,
  Contact2,
  Percent,
  Shield,
  Building2,
  CheckCircle2,
  Layers,
  LogIn,
  Sun,
  Moon,
} from 'lucide-react'
import logotipo from '@/img/logotipo.png'
import { cn } from '@/lib/theme'
import { useTheme } from '@/contexts/ThemeContext'

// ── Definición de módulos del sistema ─────────────────────────
interface ModuleCard {
  id: string
  name: string
  description: string
  icon: React.ComponentType<{ className?: string }>
  colorClass: string
  tag: string
}

const systemModules: ModuleCard[] = [
  {
    id: 'presupuesto',
    name: 'Presupuesto',
    description: 'CDP, RP, OP y PP. Gestión completa de gastos y apropiaciones presupuestales con trazabilidad total.',
    icon: Calculator,
    colorClass: 'wmc-presupuesto',
    tag: 'Core',
  },
  {
    id: 'nomina',
    name: 'Nómina',
    description: 'Liquidación de nómina, parafiscales, seguridad social y novedades de personal.',
    icon: Wallet,
    colorClass: 'wmc-nomina',
    tag: 'RRHH',
  },
  {
    id: 'contabilidad',
    name: 'Contabilidad',
    description: 'Libros oficiales, plan de cuentas PGCP, balances, estados financieros y cierre de vigencia.',
    icon: BookOpen,
    colorClass: 'wmc-contabilidad',
    tag: 'Financiero',
  },
  {
    id: 'contratacion',
    name: 'Contratación',
    description: 'Supervisión contractual, SECOP II, interventoría, archivo digital y generación de documentos.',
    icon: FileText,
    colorClass: 'wmc-contratacion',
    tag: 'Jurídico',
  },
  {
    id: 'comercial',
    name: 'Comercial',
    description: 'Facturación electrónica, cartera, recaudos y servicios para empresas industriales del estado.',
    icon: ShoppingCart,
    colorClass: 'wmc-comercial',
    tag: 'Ingresos',
  },
  {
    id: 'beneficiarios',
    name: 'Beneficiarios',
    description: 'Empleados, contratistas, proveedores y terceros. Gestión centralizada de terceros de la entidad.',
    icon: Contact2,
    colorClass: 'wmc-beneficiarios',
    tag: 'Maestro',
  },
  {
    id: 'centros-costos',
    name: 'Centros de Costos',
    description: 'Distribución presupuestal por centros de servicio. Soporte EICE: ACU, ALC y ASE.',
    icon: Percent,
    colorClass: 'wmc-centros-costos',
    tag: 'EICE',
  },
  {
    id: 'reportes',
    name: 'Reportes',
    description: "Informes de gestión, KPI's, análisis de ejecución y exportación en múltiples formatos.",
    icon: BarChart3,
    colorClass: 'wmc-reportes',
    tag: 'Analítica',
  },
  {
    id: 'usuarios',
    name: 'Usuarios y Roles',
    description: 'Administración de cuentas, roles granulares, auditoría de accesos y permisos por módulo.',
    icon: Users,
    colorClass: 'wmc-usuarios',
    tag: 'Admin',
  },
  {
    id: 'configuracion',
    name: 'Configuración',
    description: 'Parámetros generales del sistema, vigencias fiscales, empresas y mantenimiento centralizado.',
    icon: Settings,
    colorClass: 'wmc-configuracion',
    tag: 'Sistema',
  },
]

// ── Pilares del sistema ────────────────────────────────────────
const pillars = [
  {
    icon: Shield,
    title: 'Seguridad Avanzada',
    desc: 'JWT, cifrado de extremo a extremo, auditoría de accesos y autenticación robusta.',
    color: 'text-blue-400',
    bg: 'bg-blue-500/15 dark:bg-blue-400/10',
  },
  {
    icon: Building2,
    title: 'Multi-Empresa',
    desc: 'Aislamiento total de datos por entidad. Compatible con entidades públicas e EICE del estado.',
    color: 'text-purple-400',
    bg: 'bg-purple-500/15 dark:bg-purple-400/10',
  },
  {
    icon: CheckCircle2,
    title: 'Cumplimiento Normativo',
    desc: 'Conforme al Estatuto Orgánico del Presupuesto, PGCP y regulación del sector público colombiano.',
    color: 'text-green-400',
    bg: 'bg-green-500/15 dark:bg-green-400/10',
  },
  {
    icon: Layers,
    title: 'Arquitectura Modular',
    desc: '10 módulos integrados bajo una sola plataforma con selector centralizado y navegación fluida.',
    color: 'text-amber-400',
    bg: 'bg-amber-500/15 dark:bg-amber-400/10',
  },
]

// ── Componente principal ───────────────────────────────────────
export const WelcomePage: React.FC = () => {
  const navigate = useNavigate()
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'

  const handleLoginClick = () => navigate('/auth/login')

  return (
    <div className="min-h-screen w-full relative overflow-hidden flex flex-col welcome-page-bg transition-colors">

      {/* ── Orbs decorativos de fondo ────────────────────── */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
        <div className={cn('absolute -top-24 -left-24 w-96 h-96 rounded-full blur-3xl', isDark ? 'bg-indigo-600/8' : 'bg-indigo-400/12')} />
        <div className={cn('absolute top-1/3 -right-32 w-80 h-80 rounded-full blur-3xl', isDark ? 'bg-violet-500/8' : 'bg-violet-300/10')} />
        <div className={cn('absolute bottom-0 left-1/4 w-72 h-72 rounded-full blur-3xl', isDark ? 'bg-purple-500/6' : 'bg-purple-300/8')} />
      </div>

      {/* ── Header ───────────────────────────────────────── */}
      <header className="welcome-header relative z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo + marca */}
            <div className="flex items-center gap-3">
              <div className={cn(
                'w-9 h-9 rounded-xl flex items-center justify-center backdrop-blur-sm ring-1',
                isDark ? 'bg-white/10 ring-white/20' : 'bg-white/90 ring-auth-border shadow-sm'
              )}>
                <img src={logotipo} alt="GESPRECON" className="w-7 h-7 object-contain" />
              </div>
              <div>
                <span className="font-bold text-lg tracking-tight leading-none block text-[var(--auth-brand-text)]">
                  GESPRECON
                </span>
                <span className="text-[10px] tracking-widest uppercase leading-none text-[var(--auth-brand-muted)]">
                  v&nbsp;2.0
                </span>
              </div>
            </div>

            {/* Theme toggle + CTA */}
            <div className="flex items-center gap-3">
              <span className={cn(
                'hidden sm:inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs backdrop-blur-sm',
                isDark
                  ? 'bg-white/10 border border-white/20 text-white/70'
                  : 'bg-auth-accent-soft border border-auth-border text-auth-text-secondary'
              )}>
                <span className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
                Sector Público Colombiano
              </span>
              {/* Toggle de tema */}
              <Button
                variant="ghost"
                size="sm"
                onClick={toggleTheme}
                className={cn(
                  'h-9 w-9 p-0 rounded-lg transition-colors',
                  isDark
                    ? 'text-yellow-400 hover:bg-white/10'
                    : 'text-auth-text-secondary hover:bg-auth-bg-inset'
                )}
                aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
              >
                {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              </Button>
              <Button
                onClick={handleLoginClick}
                size="sm"
                className="h-9 px-4 text-sm font-semibold shadow-md border-0 gap-1.5 transition-all text-white bg-[var(--auth-accent)]"
              >
                <LogIn className="w-3.5 h-3.5" />
                Iniciar sesión
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* ── Contenido principal ───────────────────────────── */}
      <main className="flex-1 flex flex-col relative z-10">

        {/* ── Hero ─────────────────────────────────────── */}
        <section className="flex items-center justify-center px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
          <div className="w-full max-w-6xl grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-16 items-center">

            {/* Texto hero */}
            <div className="space-y-7">
              <div className={cn(
                'inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium backdrop-blur-sm',
                isDark
                  ? 'bg-indigo-500/15 border border-indigo-400/30 text-indigo-300'
                  : 'bg-auth-accent-soft border border-indigo-200 text-indigo-600'
              )}>
                <span className={cn('w-1.5 h-1.5 rounded-full animate-pulse', isDark ? 'bg-indigo-400' : 'bg-indigo-500')} />
                Sistema Integral — 10 módulos activos
              </div>

              <h1 className="text-4xl lg:text-5xl font-extrabold leading-tight tracking-tight text-[var(--auth-welcome-text)]">
                Bienvenido a{' '}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-500 to-violet-500">
                  GESPRECON
                </span>
              </h1>

              <p className="text-lg leading-relaxed max-w-xl text-[var(--auth-welcome-muted)]">
                Plataforma integral de gestión presupuestal, contable y comercial
                diseñada para entidades públicas e industriales y comerciales del estado colombiano.
              </p>

              {/* Stats inline */}
              <div className="flex flex-wrap gap-4">
                {[
                  { label: 'Módulos', value: '10' },
                  { label: 'Multi-empresa', value: '∞' },
                  { label: 'Normativa', value: 'MGCP' },
                ].map((stat) => (
                  <div
                    key={stat.label}
                    className={cn(
                      'flex flex-col items-center px-5 py-3 rounded-xl backdrop-blur-sm min-w-[80px] transition-colors',
                      isDark
                        ? 'bg-white/8 border border-white/15'
                        : 'bg-auth-bg-card border border-auth-border shadow-sm'
                    )}
                  >
                    <span className="text-2xl font-bold leading-none text-[var(--auth-welcome-text)]">{stat.value}</span>
                    <span className="text-[11px] mt-0.5 uppercase tracking-wide text-[var(--auth-welcome-muted)]">{stat.label}</span>
                  </div>
                ))}
              </div>

              <div className="flex flex-col sm:flex-row gap-3">
                <Button
                  onClick={handleLoginClick}
                  size="lg"
                  className="font-semibold shadow-lg border-0 gap-2 transition-all text-white bg-[var(--auth-accent)]"
                >
                  Acceder al sistema
                  <ChevronRight className="w-4 h-4" />
                </Button>
              </div>
            </div>

            {/* Logo / visual */}
            <div className="flex items-center justify-center">
              <div className="relative w-72 h-72 lg:w-96 lg:h-96">
                {/* Anillo exterior */}
                <div className={cn(
                  'absolute inset-0 rounded-3xl border backdrop-blur-sm shadow-2xl',
                  isDark
                    ? 'bg-gradient-to-br from-indigo-500/20 via-violet-500/15 to-purple-500/20 border-white/20'
                    : 'bg-gradient-to-br from-indigo-100/80 via-violet-100/60 to-purple-100/80 border-auth-border'
                )} />
                {/* Anillo medio */}
                <div className={cn(
                  'absolute inset-6 rounded-2xl border',
                  isDark ? 'bg-white/5 border-white/10' : 'bg-white/60 border-auth-border-subtle'
                )} />
                {/* Logo */}
                <div className="absolute inset-0 flex items-center justify-center">
                  <img
                    src={logotipo}
                    alt="GESPRECON Logo"
                    className="w-48 h-48 lg:w-64 lg:h-64 object-contain drop-shadow-2xl"
                  />
                </div>
                {/* Badge flotante */}
                <div className="absolute -top-3 -right-3 px-3 py-1.5 rounded-full text-white text-xs font-bold shadow-lg border border-indigo-400/50 bg-[var(--auth-accent)]">
                  v2.0
                </div>
                <div className="absolute -bottom-3 -left-3 px-3 py-1.5 rounded-full bg-green-600/90 text-white text-xs font-semibold shadow-lg border border-green-400/50">
                  ✓ Activo
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── Pilares ──────────────────────────────────── */}
        <section className="px-4 sm:px-6 lg:px-8 py-10 welcome-section-divider">
          <div className="max-w-6xl mx-auto">
            <p className="text-center text-xs uppercase tracking-widest mb-8 font-medium text-[var(--auth-welcome-muted)]">
              Fundamentos del sistema
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {pillars.map((p) => (
                <div
                  key={p.title}
                  className="group flex items-start gap-4 p-5 rounded-2xl welcome-pillar-card cursor-default transition-all duration-200"
                >
                  <div className={cn('w-10 h-10 rounded-xl flex-shrink-0 flex items-center justify-center', p.bg)}>
                    <p.icon className={cn('w-5 h-5', p.color)} />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-semibold text-sm leading-snug mb-1 text-[var(--auth-welcome-text)]">{p.title}</h3>
                    <p className="text-xs leading-relaxed text-[var(--auth-welcome-muted)]">{p.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Grid de módulos ───────────────────────────── */}
        <section className="px-4 sm:px-6 lg:px-8 py-12 welcome-section-divider">
          <div className="max-w-6xl mx-auto">
            <div className="text-center mb-10 space-y-2">
              <h2 className="text-2xl lg:text-3xl font-bold text-[var(--auth-welcome-text)]">
                Módulos del Sistema
              </h2>
              <p className="text-sm max-w-xl mx-auto text-[var(--auth-welcome-muted)]">
                Diez módulos integrados, cada uno especializado en un área de gestión pública, accesibles desde un único punto de entrada.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-3 lg:gap-4">
              {systemModules.map((mod) => {
                const IconComponent = mod.icon
                return (
                  <div
                    key={mod.id}
                    className={cn(
                      'welcome-module-card welcome-card group relative flex flex-col gap-3 p-4 rounded-2xl',
                      'hover:-translate-y-0.5 transition-all duration-200 cursor-default overflow-hidden',
                      mod.colorClass,
                    )}
                  >
                    {/* Borde de color superior */}
                    <div className="welcome-module-bar" />

                    {/* Icono */}
                    <div className="welcome-module-icon w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0">
                      <IconComponent className="welcome-module-icon-svg w-5 h-5" />
                    </div>

                    {/* Nombre + tag */}
                    <div className="flex items-start justify-between gap-1">
                      <h3 className="font-semibold text-sm leading-snug text-[var(--auth-welcome-text)]">{mod.name}</h3>
                      <Badge
                        variant="outline"
                        className={cn(
                          'text-[9px] px-1.5 py-0 h-4 flex-shrink-0 font-normal',
                          isDark ? 'border-white/20 text-white/50' : 'border-auth-border text-auth-text-muted'
                        )}
                      >
                        {mod.tag}
                      </Badge>
                    </div>

                    {/* Descripción */}
                    <p className="text-xs leading-relaxed flex-1 text-[var(--auth-welcome-muted)]">
                      {mod.description}
                    </p>
                  </div>
                )
              })}
            </div>
          </div>
        </section>

        {/* ── CTA final ─────────────────────────────────── */}
        <section className="px-4 sm:px-6 lg:px-8 py-12 welcome-section-divider">
          <div className="max-w-3xl mx-auto text-center space-y-6">
            <div className={cn(
              'w-16 h-16 mx-auto rounded-2xl border flex items-center justify-center',
              isDark ? 'bg-indigo-600/20 border-indigo-500/30' : 'bg-indigo-50 border-indigo-200'
            )}>
              <img src={logotipo} alt="GESPRECON" className="w-10 h-10 object-contain" />
            </div>
            <h2 className="text-2xl font-bold text-[var(--auth-welcome-text)]">
              ¿Listo para gestionar su entidad?
            </h2>
            <p className="text-sm max-w-md mx-auto leading-relaxed text-[var(--auth-welcome-muted)]">
              Ingrese con sus credenciales para acceder a todos los módulos disponibles según su rol y empresa asignada.
            </p>
            <Button
              onClick={handleLoginClick}
              size="lg"
              className="font-semibold shadow-xl border-0 gap-2 px-8 transition-all text-white bg-[var(--auth-accent)]"
            >
              <LogIn className="w-4 h-4" />
              Iniciar sesión ahora
            </Button>
          </div>
        </section>

      </main>

      {/* ── Footer ───────────────────────────────────────── */}
      <footer className="welcome-footer relative z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5 items-center">
            <div>
              <p className="text-xs text-[var(--auth-brand-muted)]">
                © 2025 GESPRECON. Todos los derechos reservados.
              </p>
              <p className="text-[11px] mt-1 text-[var(--auth-brand-muted)] opacity-60">
                Sistema integral para gestión pública colombiana
              </p>
            </div>
            <div className="text-center">
              <p className="text-[11px] text-[var(--auth-brand-muted)] opacity-70">
                Desarrollado por{' '}
                <span className="font-medium text-[var(--auth-brand-text)] opacity-90">Ing. Eduardo E. Enríquez R.</span>
              </p>
              <p className="text-[11px] mt-0.5 text-[var(--auth-brand-muted)] opacity-50">
                e3.asesorias.consultorias@gmail.com
              </p>
            </div>
            <div className="text-right">
              <p className="text-[11px] text-[var(--auth-brand-muted)] opacity-70">
                React 19 · TypeScript · Tailwind CSS · shadcn/ui
              </p>
              <p className="text-[11px] mt-0.5 text-[var(--auth-brand-muted)] opacity-50">
                Django 5 · DRF · PostgreSQL
              </p>
            </div>
          </div>
        </div>
      </footer>

    </div>
  )
}
