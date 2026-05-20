/**
 * Formulario principal de creación de presupuestos
 * Dashboard principal para gestión de presupuestos de ingresos y gastos
 * REFACTORIZADO: Ahora embebible en DashboardLayout siguiendo reglas CLAUDE.md
 * ACTUALIZADO: Estilos estandarizados según GUIA_ESTANDAR_FORMULARIOS.md
 */

import { useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { RefreshCw, TrendingUp, TrendingDown, Calculator, BarChart3, X, FileBarChart, CheckCircle, Settings, BookOpen, Info } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useUserPreferences } from '@/contexts/UserPreferencesContext'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import { useResumenPresupuestal } from '../../hooks/useResumenPresupuestal'
import { useAprobaciones } from '../../hooks/useAprobaciones'
import TablaRubros from './TablaRubros'
import FormularioPresupuestoGastos from './FormularioPresupuestoGastos'
import FormularioAprobacion from '../../../modificaciones/components/FormularioAprobacion'

interface CreacionPresupuestosProps {
  onCerrar?: () => void
}

export default function CreacionPresupuestos({ onCerrar }: CreacionPresupuestosProps) {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const { formatNumber } = useUserPreferences()

  // Extraer la vigencia fiscal (número) del objeto Vigencia
  const vigenciaFiscal = vigenciaActual?.anio ?? null

  const { resumen, cargandoResumen, cargarResumen } = useResumenPresupuestal(vigenciaFiscal)
  const { estaAprobado, permisos, cargarEstadosActuales } = useAprobaciones(vigenciaFiscal)
  
  const [vistaActual, setVistaActual] = useState<'dashboard' | 'ingresos' | 'gastos' | 'presupuesto-gastos' | 'aprobacion'>('dashboard')
  const [tipoAprobacion, setTipoAprobacion] = useState<TipoPresupuesto | null>(null)

  const handleCerrar = useCallback(() => {
    if (onCerrar) {
      onCerrar()
    } else {
      navigate('/dashboard')
    }
  }, [onCerrar, navigate])

  const handleCrearRubros = useCallback((tipo: TipoPresupuesto) => {
    setVistaActual(tipo === TipoPresupuesto.INGRESO ? 'ingresos' : 'gastos')
  }, [])

  const handleVolver = useCallback(() => {
    setVistaActual('dashboard')
    cargarResumen()
  }, [cargarResumen])

  const handleAprobar = useCallback((tipo: TipoPresupuesto) => {
    setTipoAprobacion(tipo)
    setVistaActual('aprobacion')
  }, [])

  const handleAprobacionExitosa = useCallback(async () => {
    await cargarEstadosActuales()
    await cargarResumen()
  }, [cargarEstadosActuales, cargarResumen])

  // Vista de aprobación
  if (vistaActual === 'aprobacion' && tipoAprobacion) {
    return (
      <FormularioAprobacion 
        onCerrar={handleVolver}
        onAprobacionExitosa={handleAprobacionExitosa}
      />
    )
  }

  // Vista de tabla de rubros
  if (vistaActual === 'ingresos' || vistaActual === 'gastos') {
    const tipoPresupuesto = vistaActual === 'ingresos' ? TipoPresupuesto.INGRESO : TipoPresupuesto.GASTO
    return (
      <TablaRubros 
        tipoPresupuesto={tipoPresupuesto}
      />
    )
  }
  
  // Vista de presupuesto de gastos con disponibilidad
  if (vistaActual === 'presupuesto-gastos') {
    return (
      <FormularioPresupuestoGastos 
        onCerrar={handleVolver}
      />
    )
  }

  // Vista principal del dashboard
  return (
    <div className="space-y-4 relative bg-pres-bg p-6 rounded-lg transition-colors">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <span className="pres-code text-pres-accent-blue transition-colors">
            [SYSTEM:PRESUPUESTAL]
          </span>
          <h1 className="pres-value text-2xl text-pres-text transition-colors">
            RUBROS PRESUPUESTALES
          </h1>
          <p className="pres-description text-pres-text-secondary transition-colors">
            Gestión integral de ingresos y gastos presupuestales según clasificación CCPET
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={cargarResumen}
            disabled={cargandoResumen}
            className="gap-1 h-8 px-3 text-xs bg-pres-bg-card border-pres-border hover:bg-pres-bg-inset transition-colors"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${cargandoResumen ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
          {/* Botón de cerrar */}
          <Button
            variant="outline"
            size="sm"
            onClick={handleCerrar}
            className="h-8 w-8 p-0 bg-pres-bg-card border-pres-border hover:bg-red-50 dark:hover:bg-red-900/30 hover:border-red-300 dark:hover:border-red-700 transition-colors"
            title="Cerrar y volver al dashboard"
          >
            <X className="h-4 w-4 text-pres-text-secondary" />
          </Button>
        </div>
      </div>

      {/* Resumen Presupuestal */}
      <Card className="bg-pres-bg-card border-pres-border transition-colors overflow-hidden">
        <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-slate-800 dark:to-slate-900 transition-colors">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/50 rounded-lg transition-colors">
              <BarChart3 className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <h2 className="pres-title text-pres-text transition-colors">
                RESUMEN PRESUPUESTAL
              </h2>
              <p className="pres-code text-pres-text-muted transition-colors">
                Estado consolidado de la vigencia fiscal
              </p>
            </div>
          </div>
        </div>
        <CardContent className="p-4">
          <div className="grid md:grid-cols-2 gap-4">
            {/* Total Ingresos */}
            <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4 border border-green-200 dark:border-green-800 transition-colors">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-green-600 dark:text-green-400" />
                  <span className="pres-title text-green-800 dark:text-green-300 transition-colors">Total Ingresos</span>
                </div>
                <Badge variant="outline" className="pres-code text-green-600 dark:text-green-400 border-green-300 dark:border-green-700 px-2 py-0.5 transition-colors">
                  {resumen.cantidadRubrosIngresos} rubros
                </Badge>
              </div>
              <div className="pres-value text-xl text-green-700 dark:text-green-300 transition-colors">
                {formatNumber(resumen.totalIngresos)}
              </div>
            </div>

            {/* Total Gastos */}
            <div className="bg-red-50 dark:bg-red-900/20 rounded-lg p-4 border border-red-200 dark:border-red-800 transition-colors">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <TrendingDown className="h-4 w-4 text-red-600 dark:text-red-400" />
                  <span className="pres-title text-red-800 dark:text-red-300 transition-colors">Total Gastos</span>
                </div>
                <Badge variant="outline" className="pres-code text-red-600 dark:text-red-400 border-red-300 dark:border-red-700 px-2 py-0.5 transition-colors">
                  {resumen.cantidadRubrosGastos} rubros
                </Badge>
              </div>
              <div className="pres-value text-xl text-red-700 dark:text-red-300 transition-colors">
                {formatNumber(resumen.totalGastos)}
              </div>
              <p className="pres-code text-red-600 dark:text-red-400 mt-1 transition-colors">
                Presupuesto inicial total
              </p>
            </div>
          </div>

          {/* Estado Presupuestal */}
          <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800 transition-colors">
            <div className="flex items-center gap-2 mb-2">
              <Calculator className="h-4 w-4 text-blue-600 dark:text-blue-400" />
              <span className="pres-title text-blue-800 dark:text-blue-300 transition-colors">Estado Presupuestal</span>
            </div>
            <div className="flex items-center gap-2">
              {resumen.equilibrado ? (
                <>
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                  <span className="pres-description text-green-700 dark:text-green-300 transition-colors">Presupuesto equilibrado</span>
                </>
              ) : (
                <>
                  <div className="w-2 h-2 bg-amber-500 rounded-full animate-pulse"></div>
                  <span className="pres-description text-amber-700 dark:text-amber-300 transition-colors">
                    Diferencia: {formatNumber(Math.abs(resumen.totalIngresos - resumen.totalGastos))}
                  </span>
                </>
              )}
            </div>
          </div>

          {/* Estado de Aprobaciones */}
          {vigenciaActual && (
            <div className="mt-3 p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg border border-purple-200 dark:border-purple-800 transition-colors">
              <div className="flex items-center gap-2 mb-2">
                <CheckCircle className="h-4 w-4 text-purple-600 dark:text-purple-400" />
                <span className="pres-title text-purple-800 dark:text-purple-300 transition-colors">Estado de Aprobaciones</span>
              </div>
              <div className="grid md:grid-cols-2 gap-3">
                <div className="flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full transition-colors ${
                    estaAprobado(TipoPresupuesto.INGRESO, vigenciaFiscal!) ? 'bg-green-500' : 'bg-amber-500'
                  }`}></div>
                  <span className="pres-code text-purple-700 dark:text-purple-300 transition-colors">
                    Ingresos: {estaAprobado(TipoPresupuesto.INGRESO, vigenciaFiscal!) ? 'Aprobado' : 'Pendiente'}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full transition-colors ${
                    estaAprobado(TipoPresupuesto.GASTO, vigenciaFiscal!) ? 'bg-green-500' : 'bg-amber-500'
                  }`}></div>
                  <span className="pres-code text-purple-700 dark:text-purple-300 transition-colors">
                    Gastos: {estaAprobado(TipoPresupuesto.GASTO, vigenciaFiscal!) ? 'Aprobado' : 'Pendiente'}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Balance Disponible */}
          <div className="mt-3 p-3 bg-pres-bg-inset rounded-lg border border-pres-border transition-colors">
            <div className="flex items-center gap-2 mb-2">
              <Calculator className="h-4 w-4 text-pres-text-secondary" />
              <span className="pres-title text-pres-text transition-colors">Balance Disponible</span>
            </div>
            <div className="grid md:grid-cols-2 gap-3">
              <div>
                <span className="pres-code text-pres-text-muted transition-colors">Ingresos presupuestados:</span>
                <div className="pres-code text-green-600 dark:text-green-400 transition-colors">{formatNumber(resumen.totalIngresos)}</div>
              </div>
              <div>
                <span className="pres-code text-pres-text-muted transition-colors">Gastos presupuestados:</span>
                <div className="pres-code text-red-600 dark:text-red-400 transition-colors">{formatNumber(resumen.totalGastos)}</div>
                {resumen.totalGastosDisponible !== resumen.totalGastos && (
                  <div className="pres-code text-pres-text-muted text-[10px] transition-colors">
                    Disponible: {formatNumber(resumen.totalGastosDisponible)}
                  </div>
                )}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Opciones de Gestión Presupuestal */}
      <div className="space-y-4">
        <h2 className="pres-title text-lg text-pres-text transition-colors">GESTIÓN PRESUPUESTAL</h2>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
          {/* Card Ingresos */}
          <Card className="bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md hover:border-green-300 dark:hover:border-green-700 group overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle transition-colors">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 dark:bg-green-900/40 rounded-lg group-hover:bg-green-200 dark:group-hover:bg-green-800/50 transition-colors">
                  <TrendingUp className="h-5 w-5 text-green-600 dark:text-green-400" />
                </div>
                <div>
                  <CardTitle className="pres-title text-pres-text transition-colors">Ingresos</CardTitle>
                  <p className="pres-code text-pres-text-muted transition-colors">
                    Rubros de ingresos
                  </p>
                </div>
              </div>
              <Badge variant="outline" className="pres-code text-green-600 dark:text-green-400 border-green-300 dark:border-green-700 px-2 py-0.5 transition-colors">
                Activo
              </Badge>
            </div>
            <CardContent className="p-4">
              <div className="space-y-3">
                <p className="pres-code text-pres-text-secondary transition-colors">
                  Clasificación de ingresos CCPET:
                </p>
                <ul className="pres-code space-y-1 text-pres-text-muted transition-colors">
                  <li>• Ingresos corrientes</li>
                  <li>• Recursos de capital</li>
                  <li>• Fondos especiales</li>
                  <li>• Transferencias</li>
                </ul>
                <div className="space-y-2 pt-2">
                  <Button
                    onClick={() => handleCrearRubros(TipoPresupuesto.INGRESO)}
                    className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white transition-all"
                  >
                    <Calculator className="h-4 w-4 mr-2" />
                    Crear Rubros de Ingresos
                  </Button>

                  {/* Botón de aprobación si tiene permisos */}
                  {permisos?.puede_aprobar && !estaAprobado(TipoPresupuesto.INGRESO, vigenciaFiscal ?? 0) && (
                    <Button
                      onClick={() => handleAprobar(TipoPresupuesto.INGRESO)}
                      variant="outline"
                      className="w-full h-9 text-sm font-medium border-green-500 dark:border-green-500 text-green-700 dark:text-green-400 hover:bg-green-50 dark:hover:bg-green-900/30 transition-colors"
                    >
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Aprobar Presupuesto
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Card Gastos */}
          <Card className="bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md hover:border-red-300 dark:hover:border-red-700 group overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle transition-colors">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-red-100 dark:bg-red-900/40 rounded-lg group-hover:bg-red-200 dark:group-hover:bg-red-800/50 transition-colors">
                  <TrendingDown className="h-5 w-5 text-red-600 dark:text-red-400" />
                </div>
                <div>
                  <CardTitle className="pres-title text-pres-text transition-colors">Gastos</CardTitle>
                  <p className="pres-code text-pres-text-muted transition-colors">
                    Rubros de gastos
                  </p>
                </div>
              </div>
              <Badge variant="outline" className="pres-code text-red-600 dark:text-red-400 border-red-300 dark:border-red-700 px-2 py-0.5 transition-colors">
                Activo
              </Badge>
            </div>
            <CardContent className="p-4">
              <div className="space-y-3">
                <p className="pres-code text-pres-text-secondary transition-colors">
                  Clasificación de gastos CCPET:
                </p>
                <ul className="pres-code space-y-1 text-pres-text-muted transition-colors">
                  <li>• Gastos de funcionamiento</li>
                  <li>• Gastos de inversión</li>
                  <li>• Servicio de la deuda</li>
                  <li>• Otros gastos</li>
                </ul>
                <div className="space-y-2 pt-2">
                  <Button
                    onClick={() => handleCrearRubros(TipoPresupuesto.GASTO)}
                    className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white transition-all"
                  >
                    <Calculator className="h-4 w-4 mr-2" />
                    Crear Rubros de Gastos
                  </Button>

                  {/* Botón de aprobación si tiene permisos */}
                  {permisos?.puede_aprobar && !estaAprobado(TipoPresupuesto.GASTO, vigenciaFiscal ?? 0) && (
                    <Button
                      onClick={() => handleAprobar(TipoPresupuesto.GASTO)}
                      variant="outline"
                      className="w-full h-9 text-sm font-medium border-red-500 dark:border-red-500 text-red-700 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/30 transition-colors"
                    >
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Aprobar Presupuesto
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Card Presupuesto de Gastos */}
          <Card className="bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md hover:border-blue-300 dark:hover:border-blue-700 group overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle transition-colors">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-100 dark:bg-blue-900/40 rounded-lg group-hover:bg-blue-200 dark:group-hover:bg-blue-800/50 transition-colors">
                  <FileBarChart className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                  <CardTitle className="pres-title text-pres-text transition-colors">Presupuesto Gastos</CardTitle>
                  <p className="pres-code text-pres-text-muted transition-colors">
                    Disponibilidad con CDPs
                  </p>
                </div>
              </div>
              <Badge variant="outline" className="pres-code text-blue-600 dark:text-blue-400 border-blue-300 dark:border-blue-700 px-2 py-0.5 transition-colors">
                Nuevo
              </Badge>
            </div>
            <CardContent className="p-4">
              <div className="space-y-3">
                <p className="pres-code text-pres-text-secondary transition-colors">
                  Disponibilidad presupuestal:
                </p>
                <ul className="pres-code space-y-1 text-pres-text-muted transition-colors">
                  <li>• Saldos disponibles por rubro</li>
                  <li>• Impacto de CDPs</li>
                  <li>• Compromisos y anulaciones</li>
                  <li>• Estados en tiempo real</li>
                </ul>
                <div className="pt-2">
                  <Button
                    onClick={() => setVistaActual('presupuesto-gastos')}
                    className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white transition-all"
                  >
                    <FileBarChart className="h-4 w-4 mr-2" />
                    Ver Presupuesto de Gastos
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Card Modificaciones Presupuestales */}
          <Card className="bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md hover:border-indigo-300 dark:hover:border-indigo-700 group overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle transition-colors">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-indigo-100 dark:bg-indigo-900/40 rounded-lg group-hover:bg-indigo-200 dark:group-hover:bg-indigo-800/50 transition-colors">
                  <Settings className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
                </div>
                <div>
                  <CardTitle className="pres-title text-pres-text transition-colors">Modificaciones</CardTitle>
                  <p className="pres-code text-pres-text-muted transition-colors">
                    Ajustes presupuestales
                  </p>
                </div>
              </div>
              <Badge variant="outline" className="pres-code text-indigo-600 dark:text-indigo-400 border-indigo-300 dark:border-indigo-700 px-2 py-0.5 transition-colors">
                Gestión
              </Badge>
            </div>
            <CardContent className="p-4">
              <div className="space-y-3">
                <p className="pres-code text-pres-text-secondary transition-colors">
                  Modificar presupuesto:
                </p>
                <ul className="pres-code space-y-1 text-pres-text-muted transition-colors">
                  <li>• Traslados entre rubros</li>
                  <li>• Adiciones presupuestales</li>
                  <li>• Reducciones</li>
                </ul>
                <div className="pt-2">
                  <Button
                    onClick={() => navigate('/presupuesto/modificaciones')}
                    className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-indigo-500 to-indigo-600 hover:from-indigo-600 hover:to-indigo-700 text-white transition-all"
                  >
                    <Settings className="h-4 w-4 mr-2" />
                    Gestionar Modificaciones
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Card Consulta de Catálogos */}
          <Card className="bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md hover:border-amber-300 dark:hover:border-amber-700 group overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-pres-border-subtle transition-colors">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-amber-100 dark:bg-amber-900/40 rounded-lg group-hover:bg-amber-200 dark:group-hover:bg-amber-800/50 transition-colors">
                  <BookOpen className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                </div>
                <div>
                  <CardTitle className="pres-title text-pres-text transition-colors">Catálogos</CardTitle>
                  <p className="pres-code text-pres-text-muted transition-colors">
                    Consultar clasificaciones
                  </p>
                </div>
              </div>
              <Badge variant="outline" className="pres-code text-amber-600 dark:text-amber-400 border-amber-300 dark:border-amber-700 px-2 py-0.5 transition-colors">
                Consulta
              </Badge>
            </div>
            <CardContent className="p-4">
              <div className="space-y-3">
                <p className="pres-code text-pres-text-secondary transition-colors">
                  Consultar catálogos:
                </p>
                <ul className="pres-code space-y-1 text-pres-text-muted transition-colors">
                  <li>• Clasificación CCPET</li>
                  <li>• Códigos Contraloría</li>
                  <li>• Homologación contable</li>
                </ul>
                <div className="pt-2">
                  <Button
                    onClick={() => navigate('/presupuesto/catalogos')}
                    className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white transition-all"
                  >
                    <BookOpen className="h-4 w-4 mr-2" />
                    Consultar Catálogos
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Información adicional */}
      <Card className="bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800 transition-colors">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/50 rounded-lg transition-colors">
              <Info className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <h3 className="pres-title text-blue-900 dark:text-blue-200 mb-1 transition-colors">
                Gestión Integrada de Presupuesto
              </h3>
              <p className="pres-description text-blue-800 dark:text-blue-300 transition-colors">
                El sistema permite crear rubros tanto de forma manual como mediante importación de archivos CSV,
                garantizando la homologación automática con el catálogo CCPET y manteniendo el equilibrio presupuestal.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}