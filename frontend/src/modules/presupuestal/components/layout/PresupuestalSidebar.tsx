/**
 * Sidebar del Módulo Presupuestal
 * Diseño basado en dashboard-presupuestal.pen
 * Respeta tema claro/oscuro via variables --pres-sidebar-*
 */

import React, { useEffect, useRef, useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { ChevronDown } from 'lucide-react'
import './PresupuestalSidebar.css'

const STORAGE_KEY = 'pres-sidebar-open-section'

function loadOpenSection(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY) || null
  } catch {
    return null
  }
}

interface PresupuestalSidebarProps {
  isOpen: boolean
  onClose: () => void
}

interface NavItem {
  label: string
  path: string
}

const DASHBOARD_ITEM: NavItem = {
  label: 'RESUMEN GENERAL',
  path: '/dashboard/presupuestal',
}

const PRESUPUESTO_ITEMS: NavItem[] = [
  { label: 'Rubros', path: '/dashboard/presupuestal/presupuesto/rubros' },
  { label: 'Vigencias Futuras', path: '/dashboard/presupuestal/vigencias-futuras' },
]

const MODIFICACIONES_ITEMS: NavItem[] = [
  { label: 'Gestionar Modificaciones', path: '/dashboard/presupuestal/modificaciones' },
]

const INGRESOS_ITEMS: NavItem[] = [
  { label: 'Rubros de Ingreso', path: '/dashboard/presupuestal/ingresos' },
  { label: 'DRXC', path: '/dashboard/presupuestal/ingresos/drxc' },
  { label: 'Reintegros', path: '/dashboard/presupuestal/ingresos/reintegros' },
  { label: 'Deudores', path: '/dashboard/presupuestal/ingresos/deudores' },
]

const GASTOS_ITEMS: NavItem[] = [
  { label: 'Disponibilidades (CDP)', path: '/dashboard/presupuestal/cdp' },
  { label: 'Registros (RP)', path: '/dashboard/presupuestal/registros' },
  { label: 'Obligaciones (OP)', path: '/dashboard/presupuestal/obligaciones' },
  { label: 'Pagos (PP)', path: '/dashboard/presupuestal/pagos' },
  { label: 'PAC', path: '/dashboard/presupuestal/pac' },
  { label: 'Reservas', path: '/dashboard/presupuestal/reservas' },
  { label: 'Deducciones', path: '/dashboard/presupuestal/deducciones' },
  { label: 'Órdenes Pago NP', path: '/dashboard/presupuestal/ordenes-pago-np' },
  { label: 'Cierre Vigencia', path: '/dashboard/presupuestal/cierre-vigencia' },
]

const CONTABLE_ITEMS: NavItem[] = [
  { label: 'Asientos Automáticos', path: '/dashboard/presupuestal/contable/asientos' },
  { label: 'Plan de Cuentas', path: '/dashboard/presupuestal/contable/plan-cuentas' },
]

const REPORTES_EJECUCION_ITEMS: NavItem[] = [
  { label: 'Disponibilidad', path: '/dashboard/presupuestal/reportes/disponibilidad' },
  { label: 'Ejecución Ingresos', path: '/dashboard/presupuestal/reportes/ejecucion-ingresos' },
  { label: 'Ejecución Gastos', path: '/dashboard/presupuestal/reportes/registro' },
  { label: 'Modificaciones', path: '/dashboard/presupuestal/reportes/modificaciones' },
  { label: 'Movimientos Mensuales', path: '/dashboard/presupuestal/reportes/movimientos-mensuales' },
]

const REPORTES_DOCUMENTOS_ITEMS: NavItem[] = [
  { label: 'CDPs por Rubro', path: '/dashboard/presupuestal/reportes/cdps-por-rubro' },
  { label: 'RPs por Rubro', path: '/dashboard/presupuestal/reportes/rps-por-rubro' },
]

const REPORTES_CONTRALORIA_ITEMS: NavItem[] = [
  { label: 'Contraloría (SIA)', path: '/dashboard/presupuestal/reportes/contraloria' },
]

export const PresupuestalSidebar: React.FC<PresupuestalSidebarProps> = ({ isOpen, onClose }) => {
  const navigate = useNavigate()
  const location = useLocation()
  const { user } = useAuth()
  const [openSection, setOpenSection] = useState<string | null>(loadOpenSection)

  const toggleSection = (key: string) => {
    setOpenSection(prev => {
      const next = prev === key ? null : key
      if (next) localStorage.setItem(STORAGE_KEY, next)
      else localStorage.removeItem(STORAGE_KEY)
      return next
    })
  }

  const handleNavigate = (path: string) => {
    navigate(path)
    onClose()
  }

  const isActive = (path: string) =>
    path.includes('/reportes/')
      ? location.pathname.startsWith(path)
      : location.pathname === path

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
        className={`pres-sidebar fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col justify-between border-r border-pres-sidebar-divider transition-transform duration-200 ease-in-out lg:relative ${isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
          }`}
      >
        {/* ── Logo Bar ──────────────────────────────── */}
        <div>
          <div className="flex h-[72px] items-center gap-3 bg-pres-accent-yellow px-5">
            <div className="flex h-9 w-9 items-center justify-center bg-[#1A1A1A]">
              <span className="text-lg font-bold text-pres-accent-yellow">G</span>
            </div>
            <span className="text-base font-bold tracking-[2px] text-[#1A1A1A]">
              GESPRECON
            </span>
          </div>

          {/* ── Navigation ──────────────────────────── */}
          <nav className="flex flex-col py-4">
            {/* Dashboard Section */}
            <SectionTitle label="DASHBOARD" />
            <NavButton
              label={DASHBOARD_ITEM.label}
              active={isActive(DASHBOARD_ITEM.path)}
              dotColor="#FFD600"
              onClick={() => handleNavigate(DASHBOARD_ITEM.path)}
            />

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Presupuesto Section */}
            <CollapsibleSection
              label="PRESUPUESTO"
              dotColor="#3B82F6"
              sectionKey="presupuesto"
              isCollapsed={openSection !== 'presupuesto'}
              onToggle={() => toggleSection('presupuesto')}
            >
              {PRESUPUESTO_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
              {user?.empresa?.usa_bpin && (
                <NavButton
                  label="Gestión BPIN"
                  active={isActive('/dashboard/presupuestal/presupuesto/bpin')}
                  onClick={() => handleNavigate('/dashboard/presupuestal/presupuesto/bpin')}
                />
              )}
            </CollapsibleSection>

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Modificaciones Section */}
            <CollapsibleSection
              label="MODIFICACIONES"
              dotColor="#A78BFA"
              sectionKey="modificaciones"
              isCollapsed={openSection !== 'modificaciones'}
              onToggle={() => toggleSection('modificaciones')}
            >
              {MODIFICACIONES_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
            </CollapsibleSection>

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Ingresos Section */}
            <CollapsibleSection
              label="INGRESOS"
              dotColor="#4ADE80"
              sectionKey="ingresos"
              isCollapsed={openSection !== 'ingresos'}
              onToggle={() => toggleSection('ingresos')}
            >
              {INGRESOS_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
            </CollapsibleSection>

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Gastos Section */}
            <CollapsibleSection
              label="GASTOS"
              dotColor="#FFD600"
              sectionKey="gastos"
              isCollapsed={openSection !== 'gastos'}
              onToggle={() => toggleSection('gastos')}
            >
              {GASTOS_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
            </CollapsibleSection>

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Contable Section */}
            <CollapsibleSection
              label="CONTABLE"
              dotColor="#60A5FA"
              sectionKey="contable"
              isCollapsed={openSection !== 'contable'}
              onToggle={() => toggleSection('contable')}
            >
              {CONTABLE_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
            </CollapsibleSection>

            {/* Divider */}
            <div className="pres-divider mx-5 my-2" />

            {/* Reportes Section */}
            <CollapsibleSection
              label="REPORTES"
              dotColor="#38BDF8"
              sectionKey="reportes"
              isCollapsed={openSection !== 'reportes'}
              onToggle={() => toggleSection('reportes')}
            >
              {REPORTES_EJECUCION_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
              {REPORTES_DOCUMENTOS_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
              {REPORTES_CONTRALORIA_ITEMS.map((item) => (
                <NavButton
                  key={item.path}
                  label={item.label}
                  active={isActive(item.path)}
                  dotColor="#EF4444"
                  onClick={() => handleNavigate(item.path)}
                />
              ))}
            </CollapsibleSection>
          </nav>
        </div>

        {/* ── Account Box ───────────────────────────── */}
        <div className="flex h-16 items-center gap-3 bg-pres-sidebar-account px-5">
          <span className="inline-block h-2.5 w-2.5 bg-pres-accent-yellow" />
          <div className="flex flex-col gap-0.5">
            <span className="text-[11px] font-bold tracking-widest text-pres-sidebar-text-active">
              {userName}
            </span>
            <span className="font-mono text-[10px] tracking-widest text-pres-accent-yellow">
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
      dotRef.current.style.setProperty('--section-dot-color', dotColor)
    }
    if (labelRef.current) {
      labelRef.current.style.setProperty('--section-label-color', dotColor || 'var(--pres-sidebar-text-muted)')
    }
  }, [dotColor])

  return (
    <div className="flex h-9 items-center gap-2 px-5">
      {dotColor && (
        <span
          ref={dotRef}
          className="inline-block h-2 w-2 section-title-dot"
        />
      )}
      <span
        ref={labelRef}
        className="font-mono text-[9px] font-bold tracking-[1.5px] section-title-label"
      >
        {label}
      </span>
    </div>
  )
}

function CollapsibleSection({
  label,
  dotColor,
  sectionKey: _sectionKey,
  isCollapsed,
  onToggle,
  children,
}: {
  label: string
  dotColor?: string
  sectionKey: string
  isCollapsed: boolean
  onToggle: () => void
  children: React.ReactNode
}) {
  const dotRef = useRef<HTMLSpanElement>(null)
  const labelRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (dotRef.current && dotColor) {
      dotRef.current.style.setProperty('--section-dot-color', dotColor)
    }
    if (labelRef.current) {
      labelRef.current.style.setProperty('--section-label-color', dotColor || 'var(--pres-sidebar-text-muted)')
    }
  }, [dotColor])

  return (
    <div>
      <button
        onClick={onToggle}
        className="sidebar-section-toggle flex h-9 w-full items-center justify-between gap-2 px-5"
        aria-expanded={!isCollapsed}
      >
        <div className="flex items-center gap-2">
          {dotColor && (
            <span ref={dotRef} className="inline-block h-2 w-2 section-title-dot" />
          )}
          <span
            ref={labelRef}
            className="font-mono text-[9px] font-bold tracking-[1.5px] section-title-label"
          >
            {label}
          </span>
        </div>
        <ChevronDown
          className={`sidebar-chevron h-3 w-3 ${isCollapsed ? 'collapsed' : ''}`}
        />
      </button>
      <div className={`sidebar-section-items ${isCollapsed ? 'collapsed' : ''}`}>
        <div>{children}</div>
      </div>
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
        ? (dotColor || '#FFD600')
        : (dotColor || 'var(--pres-sidebar-divider)')
      dotRef.current.style.setProperty('--nav-dot-color', color)
    }
  }, [active, dotColor])

  return (
    <button
      onClick={onClick}
      className={`pres-sidebar-nav-item flex h-9 w-full items-center gap-2.5 text-left transition-colors ${active
        ? 'active border-l-[3px] border-pres-accent-yellow px-[17px]'
        : 'border-l-[3px] border-transparent px-[17px]'
        } ${dotColor ? 'px-5' : 'pl-9'}`}
    >
      <span
        ref={dotRef}
        className="inline-block h-[5px] w-[5px] nav-button-dot"
      />
      <span
        className={`text-[11px] tracking-[0.5px] ${active ? 'font-bold' : 'font-medium'
          }`}
      >
        {label}
      </span>
    </button>
  )
}
