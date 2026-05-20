/**
 * Sidebar del Módulo de Contabilidad Pública RCP-CGN
 * Tema: Púrpura #A78BFA
 * Patrón: igual que PresupuestalSidebar
 */

import React, { useEffect, useRef } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import './ContabilidadSidebar.css'

interface ContabilidadSidebarProps {
  isOpen: boolean
  onClose: () => void
}

interface NavItem {
  label: string
  path: string
}

const BASE = '/dashboard/contabilidad'

const DASHBOARD_ITEM: NavItem = {
  label: 'RESUMEN GENERAL',
  path: BASE,
}

const APERTURA_ITEMS: NavItem[] = [
  { label: 'Contabilidad Inicial', path: `${BASE}/contabilidad-inicial` },
  { label: 'Períodos Contables', path: `${BASE}/periodos` },
]

const MOVIMIENTOS_ITEMS: NavItem[] = [
  { label: 'Asientos Contables', path: `${BASE}/asientos` },
  { label: 'Libro Diario', path: `${BASE}/libro-diario` },
  { label: 'Libro Mayor', path: `${BASE}/libro-mayor` },
  { label: 'Balance de Comprobación', path: `${BASE}/balance-comprobacion` },
]

const ESTADOS_ITEMS: NavItem[] = [
  { label: 'Estados Financieros', path: `${BASE}/estados-financieros` },
  { label: 'Notas a los EF', path: `${BASE}/notas` },
]

const CATALOGO_ITEMS: NavItem[] = [
  { label: 'Plan de Cuentas', path: `${BASE}/plan-cuentas` },
  { label: 'Soportes Contables', path: `${BASE}/soportes` },
]

const NOMINA_ITEMS: NavItem[] = [
  { label: 'Comprobantes Nómina', path: `${BASE}/comprobantes-nomina` },
]

const EXPORTACION_ITEMS: NavItem[] = [
  { label: 'Mapeo SUI (XBRL)', path: `${BASE}/mapeo-sui` },
  { label: 'CGN2025_005 Cambios', path: `${BASE}/chip-cambios-relevantes` },
]

const CONFIG_ITEMS: NavItem[] = [
  { label: 'Políticas Contables', path: `${BASE}/politicas` },
  { label: 'Información RCP', path: `${BASE}/informacion-rcp` },
  { label: 'Homologación SUI', path: `${BASE}/homologacion` },
]

export const ContabilidadSidebar: React.FC<ContabilidadSidebarProps> = ({ isOpen, onClose }) => {
  const navigate = useNavigate()
  const location = useLocation()
  const { user } = useAuth()

  const handleNavigate = (path: string) => {
    navigate(path)
    onClose()
  }

  const isActive = (path: string) => {
    if (path === BASE) return location.pathname === BASE
    return location.pathname.startsWith(path)
  }

  const userName = user
    ? `${user.first_name || ''} ${user.last_name || ''}`.trim().toUpperCase() || 'USUARIO'
    : 'USUARIO'

  return (
    <>
      {/* Overlay (Mobile) */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`cont-sidebar fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col justify-between border-r transition-transform duration-200 ease-in-out lg:relative ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* ── Logo Bar ──────────────────────────────── */}
        <div>
          <div className="cont-logo-bar flex h-[72px] items-center gap-3 px-5">
            <div className="cont-logo-box flex h-9 w-9 items-center justify-center">
              <span className="text-lg font-bold text-[var(--cont-accent)]">G</span>
            </div>
            <div className="flex flex-col">
              <span className="cont-logo-title text-base font-bold tracking-[2px] text-[var(--cont-logo-text)]">
                GESPRECON
              </span>
              <span className="cont-logo-subtitle text-[9px] font-semibold tracking-widest text-[var(--cont-logo-subtext)]">
                CONTABILIDAD RCP
              </span>
            </div>
          </div>

          {/* ── Navigation ──────────────────────────── */}
          <nav className="flex flex-col py-4 overflow-y-auto max-h-[calc(100vh-144px)]">
            {/* Dashboard Section */}
            <SectionTitle label="DASHBOARD" />
            <NavButton
              label={DASHBOARD_ITEM.label}
              active={isActive(DASHBOARD_ITEM.path)}
              dotColor="var(--cont-accent)"
              onClick={() => handleNavigate(DASHBOARD_ITEM.path)}
            />

            <div className="cont-divider mx-5 my-2" />

            {/* Apertura Section */}
            <SectionTitle label="APERTURA" dotColor="var(--cont-accent)" />
            {APERTURA_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Movimientos Section */}
            <SectionTitle label="MOVIMIENTOS" dotColor="var(--cont-blue)" />
            {MOVIMIENTOS_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Estados Financieros Section */}
            <SectionTitle label="ESTADOS FINANCIEROS" dotColor="var(--cont-success)" />
            {ESTADOS_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Catálogo Section */}
            <SectionTitle label="CATÁLOGO" dotColor="var(--cont-warning)" />
            {CATALOGO_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Nómina Section */}
            <SectionTitle label="NÓMINA" dotColor="var(--cont-blue)" />
            {NOMINA_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Exportación Section */}
            <SectionTitle label="EXPORTACIÓN" dotColor="var(--cont-warning)" />
            {EXPORTACION_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}

            <div className="cont-divider mx-5 my-2" />

            {/* Configuración Section */}
            <SectionTitle label="CONFIGURACIÓN" dotColor="var(--cont-secondary)" />
            {CONFIG_ITEMS.map((item) => (
              <NavButton
                key={item.path}
                label={item.label}
                active={isActive(item.path)}
                onClick={() => handleNavigate(item.path)}
              />
            ))}
          </nav>
        </div>

        {/* ── Account Box ───────────────────────────── */}
        <div className="cont-account-box flex h-16 items-center gap-3 px-5">
          <span className="inline-block h-2.5 w-2.5 bg-[var(--cont-accent)]" />
          <div className="flex flex-col gap-0.5">
            <span className="cont-account-name text-[11px] font-bold tracking-widest">
              {userName}
            </span>
            <span className="cont-account-status font-mono text-[10px] tracking-widest text-[var(--cont-accent)]">
              [ACTIVO]
            </span>
          </div>
        </div>
      </aside>
    </>
  )
}

/* ── Sub-components ──────────────────────────────────── */

function SectionTitle({ label, dotColor }: { label: string; dotColor?: string }) {
  const dotRef = useRef<HTMLSpanElement>(null)
  const labelRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (dotRef.current && dotColor) {
      dotRef.current.style.setProperty('--cont-section-dot-color', dotColor)
    }
    if (labelRef.current) {
      labelRef.current.style.setProperty(
        '--cont-section-label-color',
        dotColor || 'var(--cont-sidebar-text-muted)'
      )
    }
  }, [dotColor])

  return (
    <div className="flex h-9 items-center gap-2 px-5">
      {dotColor && (
        <span ref={dotRef} className="inline-block h-2 w-2 cont-section-title-dot" />
      )}
      <span
        ref={labelRef}
        className="font-mono text-[9px] font-bold tracking-[1.5px] cont-section-title-label"
      >
        {label}
      </span>
    </div>
  )
}

function NavButton({
  label,
  active,
  dotColor,
  onClick,
}: {
  label: string
  active: boolean
  dotColor?: string
  onClick: () => void
}) {
  const dotRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (dotRef.current) {
      const color = active
        ? dotColor || 'var(--cont-accent)'
        : dotColor || 'var(--cont-sidebar-divider)'
      dotRef.current.style.setProperty('--cont-nav-dot-color', color)
    }
  }, [active, dotColor])

  return (
    <button
      onClick={onClick}
      className={`cont-sidebar-nav-item flex h-9 w-full items-center gap-2.5 text-left transition-colors ${
        active
          ? 'active border-l-[3px] px-[17px] [border-left-color:var(--cont-accent)]'
          : 'border-l-[3px] border-transparent px-[17px]'
      }`}
    >
      <span ref={dotRef} className="inline-block h-[5px] w-[5px] cont-nav-button-dot" />
      <span className={`text-[11px] tracking-[0.5px] ${active ? 'font-bold' : 'font-medium'}`}>
        {label}
      </span>
    </button>
  )
}
