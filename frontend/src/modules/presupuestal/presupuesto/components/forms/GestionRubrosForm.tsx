/**
 * Componente mejorado para gestión de rubros presupuestales
 * Nuevo diseño siguiendo guías GUIA_ESTANDAR_FORMULARIOS.md y GUIA_COLORES_MODULARES.md
 *
 * FASE 1: Integra sistema de aprobación de presupuestos
 * FASE 2: Conecta datos reales del backend y búsqueda funcional
 */

import { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Plus,
  Settings,
  Lock,
  HelpCircle,
  X,
  TrendingUp,
  TrendingDown,
  CheckCircle2,
  AlertTriangle,
  Search,
  List,
  Loader2
} from 'lucide-react'
import { toast } from 'sonner'
import { cn } from '@/lib/theme'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import { TablaRubros, FormularioRubroInline } from '.'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useTutorial } from '@/hooks/tutorials/useTutorial'
import { gestionRubrosFormTutorial } from '@/hooks/tutorials/tutorialConfigs'
import { useResumenPresupuestal } from '../../../hooks/useResumenPresupuestal'
import './GestionRubrosForm.css'

interface Props {
  tipoPresupuesto: TipoPresupuesto
  className?: string
  onClose?: () => void
  /** Función para verificar si el presupuesto está aprobado (viene del padre RubrosPresupuestalesPage) */
  estaAprobado?: (tipo: TipoPresupuesto, vigencia: number) => boolean
  /** Función para verificar si está en modo post-aprobación (viene del padre RubrosPresupuestalesPage) */
  estaModoPostAprobacion?: (tipo: TipoPresupuesto, vigencia: number) => boolean
}

export function GestionRubrosForm({ tipoPresupuesto, className = '', onClose, estaAprobado, estaModoPostAprobacion }: Props) {
  const [mostrandoFormulario, setMostrandoFormulario] = useState(false)
  const [actualizarTabla, setActualizarTabla] = useState(0)
  const [tipoActivo, setTipoActivo] = useState<TipoPresupuesto>(tipoPresupuesto)
  const [inputBusqueda, setInputBusqueda] = useState('') // Input del usuario
  const [terminoBusqueda, setTerminoBusqueda] = useState('') // Término con debounce

  // Hook de contexto
  const { vigenciaActual } = useVigenciaContext()

  // Hook de tutoriales
  const { startTutorial } = useTutorial()

  // Hook para obtener datos reales del resumen presupuestal
  const { datos: resumenData, cargando: cargandoResumen, actualizar: actualizarResumen } = useResumenPresupuestal(vigenciaActual?.anio)

  // Verificar si el presupuesto está aprobado (para bloquear ediciones)
  const presupuestoAprobado = estaAprobado ? estaAprobado(tipoActivo, vigenciaActual?.anio || 0) : false

  // Verificar si está en modo post-aprobación (desaprobado temporalmente para crear nuevos rubros con $0)
  const modoPostAprobacion = estaModoPostAprobacion ? estaModoPostAprobacion(tipoActivo, vigenciaActual?.anio || 0) : false

  // Debounce para la búsqueda (300ms de retraso)
  useEffect(() => {
    const timer = setTimeout(() => {
      setTerminoBusqueda(inputBusqueda)
    }, 300)

    return () => clearTimeout(timer)
  }, [inputBusqueda])

  // Actualizar resumen cuando cambie la tabla
  useEffect(() => {
    if (actualizarTabla > 0) {
      actualizarResumen()
    }
  }, [actualizarTabla, actualizarResumen])

  const handleMostrarFormulario = useCallback(() => {
    if (presupuestoAprobado) {
      toast.warning('Presupuesto bloqueado', {
        description: 'No se pueden crear rubros en un presupuesto aprobado'
      })
      return
    }
    setMostrandoFormulario(true)
  }, [presupuestoAprobado])

  const handleGuardarRubro = useCallback(() => {
    setMostrandoFormulario(false)
    setActualizarTabla(prev => prev + 1)
    toast.success('Rubro guardado exitosamente')
  }, [])

  const handleCancelarFormulario = useCallback(() => {
    setMostrandoFormulario(false)
  }, [])

  const handleBusqueda = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    setInputBusqueda(e.target.value)
  }, [])

  const esIngreso = tipoActivo === TipoPresupuesto.INGRESO

  // Calcular estado de equilibrio
  const estadoEquilibrio = resumenData?.equilibrio
  const diferencia = estadoEquilibrio?.diferencia || 0
  const balanceado = estadoEquilibrio?.estado_equilibrio === 'equilibrado'

  return (
    <div className={cn('space-y-2.5 px-4 bg-pres-bg min-h-screen py-6', className)}>
      {/* ========== HEADER PRINCIPAL ========== */}
      <div className="space-y-1.5">
        {/* Top Row - Code + Actions */}
        <div className="flex items-center justify-between">
          <span className="pres-code text-pres-accent-blue transition-colors">
            [SYSTEM:PRESUPUESTAL]
          </span>

          <div className="flex items-center gap-2">
            {/* Botón de ayuda */}
            <Button
              variant="outline"
              size="sm"
              onClick={() => startTutorial(gestionRubrosFormTutorial, true)}
              className="h-7 px-2.5 gap-1.5 text-xs hover:bg-blue-50 dark:hover:bg-blue-950/50 transition-colors"
              title="Ver tutorial de gestión de rubros"
            >
              <HelpCircle className="h-3.5 w-3.5 text-pres-accent-blue" />
              <span className="font-medium">Ayuda</span>
            </Button>

            {/* Badge de estado bloqueado */}
            {presupuestoAprobado && (
              <div className="flex items-center gap-1.5 px-2.5 py-1 bg-amber-100 dark:bg-amber-950/50 border border-amber-300 dark:border-amber-700/50 rounded transition-colors">
                <Lock className="h-3.5 w-3.5 text-amber-700 dark:text-amber-400" />
                <span className="pres-code text-xs text-amber-900 dark:text-amber-300">
                  Bloqueado
                </span>
              </div>
            )}

            {/* Botón cerrar */}
            {onClose && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onClose}
                className="h-8 w-8 p-0 bg-red-100 dark:bg-red-900/30 hover:bg-red-200 dark:hover:bg-red-900/50 transition-colors"
              >
                <X className="h-4 w-4 text-red-600 dark:text-red-400" />
              </Button>
            )}
          </div>
        </div>

        {/* Title Row */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-700 dark:from-blue-500 dark:to-indigo-600 flex items-center justify-center shadow-md transition-colors">
            <Settings className="w-5 h-5 text-white icon-drop-shadow" />
          </div>

          <div className="flex flex-col gap-1">
            <h1 className="pres-value text-xl text-blue-900 dark:text-blue-200 transition-colors font-bold">
              GESTIÓN DE RUBROS PRESUPUESTALES
            </h1>
            <p className="pres-description text-sm text-indigo-700 dark:text-indigo-300 transition-colors">
              Administración de rubros de ingresos y gastos según clasificación CCPET
            </p>
          </div>
        </div>
      </div>

      {/* Divider */}
      <div className="h-px w-full bg-pres-border transition-colors" />

      {/* ========== STATS OVERVIEW ========== */}
      <Card className="bg-pres-bg-card border-pres-border transition-colors shadow-sm">
        <CardContent className="p-2.5">
          {cargandoResumen ? (
            <div className="flex items-center justify-center py-6">
              <Loader2 className="h-5 w-5 animate-spin text-pres-accent-blue" />
              <span className="ml-2 text-xs text-pres-text-secondary">Cargando resumen...</span>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
              {/* Total Ingresos */}
              <div className="flex flex-col gap-0.5 p-2.5 bg-gradient-to-br from-green-50 to-emerald-100 dark:from-green-950/30 dark:to-emerald-950/20 border-2 border-green-300 dark:border-green-700/40 rounded-lg transition-all shadow-sm hover:shadow-md">
                <span className="pres-code text-[10px] text-green-700 dark:text-green-300 font-semibold transition-colors">
                  TOTAL INGRESOS
                </span>
                <span className="text-lg font-bold text-green-700 dark:text-green-300 leading-none transition-colors font-space-grotesk">
                  ${((resumenData?.ingresos?.total || 0) / 1000000).toFixed(3)}M
                </span>
                <span className="pres-code text-[10px] text-green-600 dark:text-green-400 transition-colors">
                  {resumenData?.ingresos?.cantidad || 0} rubros
                </span>
              </div>

              {/* Total Gastos */}
              <div className="flex flex-col gap-0.5 p-2.5 bg-gradient-to-br from-red-50 to-rose-100 dark:from-red-950/30 dark:to-rose-950/20 border-2 border-red-300 dark:border-red-700/40 rounded-lg transition-all shadow-sm hover:shadow-md">
                <span className="pres-code text-[10px] text-red-700 dark:text-red-300 font-semibold transition-colors">
                  TOTAL GASTOS
                </span>
                <span className="text-lg font-bold text-red-700 dark:text-red-300 leading-none transition-colors font-space-grotesk">
                  ${((resumenData?.gastos?.total || 0) / 1000000).toFixed(3)}M
                </span>
                <span className="pres-code text-[10px] text-red-600 dark:text-red-400 transition-colors">
                  {resumenData?.gastos?.cantidad || 0} rubros
                </span>
              </div>

              {/* Balance */}
              <div className="flex flex-col gap-0.5 p-2.5 bg-gradient-to-br from-purple-50 to-violet-100 dark:from-purple-950/30 dark:to-violet-950/20 border-2 border-purple-300 dark:border-purple-700/40 rounded-lg transition-all shadow-sm hover:shadow-md">
                <span className="pres-code text-[10px] text-purple-700 dark:text-purple-300 font-semibold transition-colors">
                  BALANCE
                </span>
                <span className="text-lg font-bold text-purple-700 dark:text-purple-300 leading-none transition-colors font-space-grotesk">
                  ${(Math.abs(diferencia) / 1000000).toFixed(3)}M
                </span>
                <div className={cn(
                  "inline-flex items-center gap-1 px-1.5 py-0.5 rounded w-fit transition-colors text-[10px]",
                  balanceado
                    ? "bg-green-200 dark:bg-green-800/40 border border-green-400 dark:border-green-600"
                    : "bg-amber-200 dark:bg-amber-800/40 border border-amber-400 dark:border-amber-600"
                )}>
                  {balanceado ? (
                    <>
                      <CheckCircle2 className="h-2.5 w-2.5 text-green-700 dark:text-green-300" />
                      <span className="pres-code text-green-800 dark:text-green-200 font-semibold">
                        Balanceado
                      </span>
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="h-2.5 w-2.5 text-amber-700 dark:text-amber-300" />
                      <span className="pres-code text-amber-800 dark:text-amber-200 font-semibold">
                        {estadoEquilibrio?.estado_equilibrio === 'superavit' ? 'Superávit' : 'Déficit'}
                      </span>
                    </>
                  )}
                </div>
              </div>

              {/* Vigencia Fiscal */}
              <div className="flex flex-col gap-0.5 p-2.5 bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-blue-950/30 dark:to-indigo-950/20 border-2 border-blue-300 dark:border-blue-700/40 rounded-lg transition-all shadow-sm hover:shadow-md">
                <span className="pres-code text-[10px] text-blue-700 dark:text-blue-300 font-semibold transition-colors">
                  VIGENCIA FISCAL
                </span>
                <span className="text-2xl font-bold text-blue-700 dark:text-blue-300 leading-none transition-colors font-space-grotesk">
                  {vigenciaActual?.anio ?? 0}
                </span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* ========== TABS INGRESOS/GASTOS ========== */}
      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={() => setTipoActivo(TipoPresupuesto.INGRESO)}
          className={cn(
            'flex items-center justify-center gap-2 px-4 py-2 rounded-lg font-bold text-sm tracking-wide transition-all shadow-sm',
            esIngreso
              ? 'bg-gradient-to-br from-green-500 via-green-600 to-emerald-700 text-white scale-105 shadow-lg border-2 border-green-400'
              : 'bg-pres-bg-inset text-pres-text-muted dark:text-slate-600 border border-pres-border hover:bg-pres-bg-inset'
          )}
        >
          <TrendingUp className={cn("h-4 w-4", esIngreso ? "animate-pulse" : "")} />
          <span className="font-space-grotesk-spaced">INGRESOS</span>
        </button>

        <button
          onClick={() => setTipoActivo(TipoPresupuesto.GASTO)}
          className={cn(
            'flex items-center justify-center gap-2 px-4 py-2 rounded-lg font-bold text-sm tracking-wide transition-all shadow-sm',
            !esIngreso
              ? 'bg-gradient-to-br from-red-500 via-red-600 to-rose-700 text-white scale-105 shadow-lg border-2 border-red-400'
              : 'bg-pres-bg-inset text-pres-text-muted dark:text-slate-600 border border-pres-border hover:bg-pres-bg-inset'
          )}
        >
          <TrendingDown className={cn("h-4 w-4", !esIngreso ? "animate-pulse" : "")} />
          <span className="font-space-grotesk-spaced">GASTOS</span>
        </button>
      </div>

      {/* ========== FORMULARIO NUEVO RUBRO (cuando está activo) ========== */}
      {mostrandoFormulario && (
        <Card className={cn(
          'transition-colors shadow-md border-2',
          modoPostAprobacion
            ? 'bg-amber-50 dark:bg-amber-950/30 border-amber-500 dark:border-amber-500/70'
            : 'bg-pres-bg-card border-blue-500 dark:border-blue-500/70'
        )}>
          <CardHeader className="pb-2.5 pt-3 space-y-0">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div className="flex items-center gap-2">
                <div className={cn(
                  'w-7 h-7 rounded flex items-center justify-center',
                  modoPostAprobacion
                    ? 'bg-amber-100 dark:bg-amber-900/50'
                    : 'bg-blue-100 dark:bg-blue-950/50'
                )}>
                  <Plus className={cn(
                    'h-3.5 w-3.5',
                    modoPostAprobacion ? 'text-amber-600 dark:text-amber-400' : 'text-pres-accent-blue'
                  )} />
                </div>
                <h3 className="pres-title text-pres-text transition-colors">
                  NUEVO RUBRO DE {esIngreso ? 'INGRESO' : 'GASTO'}
                </h3>
              </div>

              <div className="flex items-center gap-2">
                {/* Indicador de modo post-aprobación */}
                {modoPostAprobacion && (
                  <div className="flex items-center gap-1.5 px-2 py-1 bg-amber-100 dark:bg-amber-900/50 border border-amber-300 dark:border-amber-700 rounded text-[10px] font-medium text-amber-800 dark:text-amber-300">
                    <AlertTriangle className="h-3 w-3" />
                    Modo post-aprobación — El nuevo rubro tipo C se creará con $0
                  </div>
                )}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleCancelarFormulario}
                  className="h-7 text-xs transition-colors"
                >
                  Cancelar
                </Button>
              </div>
            </div>
          </CardHeader>

          <CardContent className="p-3.5">
            <table className="w-full">
              <tbody>
                {/*
                  CRÍTICO: Se pasan estaAprobado y estaModoPostAprobacion para que
                  useFormularioRubroInline calcule permitirValorCero=true y envíe
                  creado_post_aprobacion=true al backend cuando estamos en modo
                  post-aprobación. Sin esto, el schema Zod exige valor > 0 y el
                  backend rechaza el rubro con $0 como si fuera un borrador puro.
                */}
                <FormularioRubroInline
                  tipoPresupuesto={tipoActivo}
                  onGuardar={handleGuardarRubro}
                  onCancelar={handleCancelarFormulario}
                  columnas={8}
                  estaAprobado={estaAprobado}
                  estaModoPostAprobacion={estaModoPostAprobacion}
                />
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {/* Botón Nuevo Rubro (cuando NO está el formulario activo) */}
      {!mostrandoFormulario && (
        <div className="flex items-center justify-between gap-3">
          {/* Aviso de modo post-aprobación */}
          {modoPostAprobacion && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-amber-50 dark:bg-amber-900/30 border border-amber-300 dark:border-amber-700 rounded text-[11px] text-amber-800 dark:text-amber-300">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
              <span>
                <strong>Modo post-aprobación:</strong> Puede crear nuevos rubros tipo C con $0.
                Los rubros originales están protegidos.
              </span>
            </div>
          )}
          <div className="ml-auto">
            <Button
              onClick={handleMostrarFormulario}
              disabled={presupuestoAprobado}
              className={cn(
                'gap-2 transition-all',
                modoPostAprobacion
                  ? 'bg-gradient-to-br from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700'
                  : esIngreso
                    ? 'bg-gradient-to-br from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700'
                    : 'bg-gradient-to-br from-red-500 to-rose-600 hover:from-red-600 hover:to-rose-700',
                'text-white shadow-sm text-sm'
              )}
              data-tutorial="btn-nuevo-rubro"
            >
              {presupuestoAprobado ? (
                <>
                  <Lock className="w-3.5 h-3.5" />
                  Bloqueado
                </>
              ) : (
                <>
                  <Plus className="w-3.5 h-3.5" />
                  {modoPostAprobacion ? 'Nuevo Rubro (con $0)' : 'Nuevo Rubro'}
                </>
              )}
            </Button>
          </div>
        </div>
      )}

      {/* ========== TABLA DE RUBROS ========== */}
      <Card className="bg-pres-bg-card border-pres-border transition-colors shadow-sm">
        {/* Table Header */}
        <CardHeader className="bg-pres-bg-inset border-b border-pres-border transition-colors py-2.5 px-3.5">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <List className="h-3.5 w-3.5 text-pres-text-secondary" />
              <h3 className="pres-title text-pres-text transition-colors">
                RUBROS CONFIGURADOS
              </h3>
            </div>

            {/* Search bar */}
            <div className="relative w-56">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3 w-3 text-pres-text-muted" />
              <Input
                value={inputBusqueda}
                onChange={handleBusqueda}
                placeholder="Buscar rubros..."
                className="pl-8 pr-7 h-8 bg-pres-bg-card border-pres-border text-xs transition-colors font-ibm-plex-mono"
              />
              {inputBusqueda && (
                <button
                  onClick={() => setInputBusqueda('')}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-pres-text-muted hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                  title="Limpiar búsqueda"
                >
                  <X className="h-3 w-3" />
                </button>
              )}
            </div>
          </div>
        </CardHeader>

        {/* Table Content */}
        <CardContent className="p-0">
          <TablaRubros
            tipoPresupuesto={tipoActivo}
            terminoBusqueda={terminoBusqueda}
            key={`${tipoActivo}-${actualizarTabla}`}
            estaAprobado={estaAprobado}
            estaModoPostAprobacion={estaModoPostAprobacion}
          />
        </CardContent>
      </Card>
    </div>
  )
}

export default GestionRubrosForm
