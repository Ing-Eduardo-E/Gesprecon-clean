/**
 * Componente para visualizar modificaciones presupuestales (SOLO LECTURA)
 * Diseño simplificado: muestra tipo, rubros afectados y acto administrativo
 * CUMPLE REGLAS CLAUDE.md: <400 líneas, embebible, con botón cerrar
 */

import { memo } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { X, FileText, Calendar, FileCheck, TrendingUp, TrendingDown, ArrowLeft } from 'lucide-react'

import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useModificacionPresupuestal } from '../../hooks/useModificacionPresupuestal'
import { formatISODate } from '@/utils/dateUtils'
import type { RubroAfectado } from '../../types/modificaciones.types'
import { formatearMoneda as formatCurrency } from '@/lib/utils/formatters'
import { getModuleColors } from '@/lib/module-colors'
import { cn } from '@/lib/theme'

interface VisualizarModificacionProps {
  onCerrar: () => void
  modificacionId: number
}

const obtenerColorTipo = (tipo: string): string => {
  const colores: Record<string, string> = {
    ADICION: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-200 border-emerald-300 dark:border-emerald-700',
    REDUCCION: 'bg-rose-100 text-rose-800 dark:bg-rose-900/30 dark:text-rose-200 border-rose-300 dark:border-rose-700',
    CONTRACREDITO: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-200 border-blue-300 dark:border-blue-700',
    APLAZAMIENTO: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-200 border-amber-300 dark:border-amber-700',
    DESAPLAZAMIENTO: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-200 border-purple-300 dark:border-purple-700'
  }
  return colores[tipo] || 'bg-slate-100 text-slate-800 dark:bg-slate-900/30 dark:text-slate-200 border-slate-300 dark:border-slate-700'
}

const obtenerIconoTipo = (tipo: string) => {
  switch (tipo) {
    case 'ADICION':
      return <TrendingUp className="h-4 w-4" />
    case 'REDUCCION':
      return <TrendingDown className="h-4 w-4" />
    default:
      return <FileCheck className="h-4 w-4" />
  }
}

export default memo(function VisualizarModificacion({
  onCerrar,
  modificacionId
}: VisualizarModificacionProps) {
  const { vigenciaActual } = useVigenciaContext()

  const vigenciaAnio = vigenciaActual?.anio ?? 0 // Sin fallback a fecha del sistema

  const {
    form,
    cargando,
    modificacionActual,
    rubrosIngresos,
    rubrosGastos,
    documentoExistente,
    tiposModificacion
  } = useModificacionPresupuestal(vigenciaAnio, modificacionId)

  const datosForm = form.getValues()
  const moduleColors = getModuleColors('presupuestal')

  if (cargando) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent mx-auto"></div>
          <p className="pres-description mt-4 text-pres-text-secondary transition-colors">Cargando modificación...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-pres-bg transition-colors py-4">
      <div className="max-w-7xl mx-auto px-4">
        {/* Header con gradiente modular */}
        <div className={cn('rounded-lg shadow-md mb-4 p-5 transition-colors', `bg-gradient-to-br ${moduleColors.gradient}`)}>
          <div className="flex items-center justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-1">
                <FileCheck className="h-6 w-6 text-white" style={{ filter: 'drop-shadow(0 2px 4px rgba(0, 0, 0, 0.6))' }} />
                <h1 className="pres-value text-xl text-white transition-colors">DETALLE DE MODIFICACIÓN</h1>
                <Badge className="bg-white/20 border-white/30 text-white hover:bg-white/30 transition-colors">
                  {modificacionActual?.numero_solicitud || 'Sin número'}
                </Badge>
              </div>
              <p className="pres-code text-blue-100 transition-colors ml-9">Vigencia Fiscal {vigenciaAnio || 'No definida'}</p>
            </div>
            <Button 
              variant="ghost" 
              size="sm" 
              onClick={onCerrar} 
              className="h-8 w-8 p-0 bg-white/10 hover:bg-white/20 transition-colors"
              title="Cerrar"
            >
              <X className="h-5 w-5 text-white" />
            </Button>
          </div>
        </div>

        {/* Contenido Principal */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Columna Principal - Información de la Modificación */}
          <div className="lg:col-span-2 space-y-4">

            {/* Tipo(s) de Modificación - Borde Violeta */}
            <Card className="border-l-4 border-violet-500 dark:border-violet-400 border-t border-r border-b border-pres-border shadow-sm bg-pres-bg-card transition-colors">
              <CardHeader className="pb-1.5 pt-2.5 px-3">
                <CardTitle className="pres-subtitle text-violet-700 dark:text-violet-300 transition-colors">Tipo de Modificación</CardTitle>
              </CardHeader>
              <CardContent className="pt-1.5 px-3 pb-2.5">
                <div className="flex flex-wrap gap-1.5">
                  {(modificacionActual?.tipos_modificacion && modificacionActual.tipos_modificacion.length > 0
                    ? modificacionActual.tipos_modificacion
                    : [modificacionActual?.tipo_modificacion]).filter(Boolean).map((tipo: string, index: number) => (
                      <Badge key={index} className={cn(obtenerColorTipo(tipo), 'border px-2 py-0.5 text-xs font-semibold transition-colors')}>
                        <span className="mr-1">{obtenerIconoTipo(tipo)}</span>
                        {tipo}
                      </Badge>
                    ))}
                </div>
              </CardContent>
            </Card>

            {/* Objeto/Justificación - Borde Índigo */}
            <Card className="border-l-4 border-indigo-500 dark:border-indigo-400 border-t border-r border-b border-pres-border shadow-sm bg-pres-bg-card transition-colors">
              <CardHeader className="pb-1.5 pt-2.5 px-3">
                <CardTitle className="pres-subtitle text-indigo-700 dark:text-indigo-300 transition-colors">Justificación</CardTitle>
              </CardHeader>
              <CardContent className="pt-1.5 px-3 pb-2.5">
                <p className="pres-description text-xs text-pres-text-secondary leading-snug transition-colors">
                  {modificacionActual?.objeto || modificacionActual?.justificacion || 'Sin justificación'}
                </p>
              </CardContent>
            </Card>

            {/* Rubros de Ingresos - Borde Verde */}
            {(modificacionActual?.rubros_ingresos_afectados || []).length > 0 && (
              <Card className="border-l-4 border-emerald-500 dark:border-emerald-400 border-t border-r border-b border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                <CardHeader className="pb-2 pt-3 px-4 bg-emerald-50/50 dark:bg-emerald-900/10 border-b border-emerald-200 dark:border-emerald-800 transition-colors">
                  <CardTitle className="pres-subtitle text-emerald-700 dark:text-emerald-300 flex items-center gap-2 transition-colors">
                    <TrendingUp className="h-4 w-4" />
                    Rubros de Ingresos Afectados
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-3 px-4 pb-3">
                  <div className="space-y-2">
                    {(modificacionActual?.rubros_ingresos_afectados || []).map((rubro: RubroAfectado & { rubro?: number }, index: number) => {
                      const rubroData = rubrosIngresos.find(r => String(r.id) === String(rubro.rubro_id || rubro.rubro))
                      const tipoOperacion = (modificacionActual?.tipos_modificacion && modificacionActual.tipos_modificacion.length > 0 ? modificacionActual.tipos_modificacion[0] : modificacionActual?.tipo_modificacion)
                      const esReduccion = tipoOperacion === 'REDUCCION'

                      return (
                        <div key={index} className="flex items-start justify-between p-3 bg-emerald-50/30 dark:bg-emerald-900/10 border border-emerald-200 dark:border-emerald-800 rounded-md hover:bg-emerald-50 dark:hover:bg-emerald-900/20 transition-all">
                          <div className="flex-1 pr-3">
                            <div className="pres-code text-emerald-800 dark:text-emerald-200 mb-0.5 transition-colors">
                              {rubroData?.codigo_completo || `ID: ${rubro.rubro_id}`}
                            </div>
                            <div className="text-xs text-pres-text-secondary transition-colors">
                              {rubroData?.nombre_cuenta || 'Rubro no encontrado'}
                            </div>
                            {rubro.justificacion && (
                              <p className="text-xs text-pres-text-muted mt-1 italic transition-colors">
                                {rubro.justificacion}
                              </p>
                            )}
                          </div>
                          <div className="text-right flex-shrink-0">
                            <div className="pres-value-sm text-base text-emerald-700 dark:text-emerald-300 transition-colors">
                              {formatCurrency(rubro.valor_modificacion)}
                            </div>
                            <Badge className="mt-1 bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-200 border-emerald-300 dark:border-emerald-700 text-xs transition-colors">
                              {esReduccion ? 'Disminución' : 'Aumento'}
                            </Badge>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Rubros de Gastos - Borde Rojo */}
            {(modificacionActual?.rubros_gastos_afectados || []).length > 0 && (
              <Card className="border-l-4 border-rose-500 dark:border-rose-400 border-t border-r border-b border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                <CardHeader className="pb-2 pt-3 px-4 bg-rose-50/50 dark:bg-rose-900/10 border-b border-rose-200 dark:border-rose-800 transition-colors">
                  <CardTitle className="pres-subtitle text-rose-700 dark:text-rose-300 flex items-center gap-2 transition-colors">
                    <TrendingDown className="h-4 w-4" />
                    Rubros de Gastos Afectados
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-3 px-4 pb-3">
                  <div className="space-y-2">
                    {(modificacionActual?.rubros_gastos_afectados || []).map((rubro: RubroAfectado & { rubro?: number }, index: number) => {
                      const rubroData = rubrosGastos.find(r => String(r.id) === String(rubro.rubro_id || rubro.rubro))
                      const tipoOperacion = (modificacionActual?.tipos_modificacion && modificacionActual.tipos_modificacion.length > 0 ? modificacionActual.tipos_modificacion[0] : modificacionActual?.tipo_modificacion)
                      const esReduccion = tipoOperacion === 'REDUCCION'

                      return (
                        <div key={index} className="flex items-start justify-between p-3 bg-rose-50/30 dark:bg-rose-900/10 border border-rose-200 dark:border-rose-800 rounded-md hover:bg-rose-50 dark:hover:bg-rose-900/20 transition-all">
                          <div className="flex-1 pr-3">
                            <div className="pres-code text-rose-800 dark:text-rose-200 mb-0.5 transition-colors">
                              {rubroData?.codigo_completo || `ID: ${rubro.rubro_id}`}
                            </div>
                            <div className="text-xs text-pres-text-secondary transition-colors">
                              {rubroData?.nombre_cuenta || 'Rubro no encontrado'}
                            </div>
                            {rubro.justificacion && (
                              <p className="text-xs text-pres-text-muted mt-1 italic transition-colors">
                                {rubro.justificacion}
                              </p>
                            )}
                          </div>
                          <div className="text-right flex-shrink-0">
                            <div className="pres-value-sm text-base text-rose-700 dark:text-rose-300 transition-colors">
                              {formatCurrency(rubro.valor_modificacion)}
                            </div>
                            <Badge className="mt-1 bg-rose-100 text-rose-800 dark:bg-rose-900/30 dark:text-rose-200 border-rose-300 dark:border-rose-700 text-xs transition-colors">
                              {esReduccion ? 'Disminución' : 'Afectación'}
                            </Badge>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Columna Derecha - Acto Administrativo - Borde Azul */}
          <div>
            <Card className="border-l-4 border-blue-500 dark:border-blue-400 border-t border-r border-b border-pres-border shadow-sm sticky top-4 bg-pres-bg-card transition-colors">
              <CardHeader className="pb-2 pt-3 px-4 bg-blue-50/50 dark:bg-blue-900/10 border-b border-blue-200 dark:border-blue-800 transition-colors">
                <CardTitle className="pres-subtitle text-blue-700 dark:text-blue-300 flex items-center gap-2 transition-colors">
                  <FileCheck className="h-4 w-4" />
                  Acto Administrativo
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-3 px-4 pb-3 space-y-3">
                <div>
                  <label className="pres-code text-pres-text-secondary uppercase tracking-wide transition-colors">Número de Acto</label>
                  <p className="pres-value-sm text-sm text-pres-text mt-0.5 transition-colors">
                    {modificacionActual?.numero_acto_administrativo || 'Sin número'}
                  </p>
                </div>

                <div>
                  <label className="pres-code text-pres-text-secondary uppercase tracking-wide flex items-center gap-1 transition-colors">
                    <Calendar className="h-3 w-3" />
                    Fecha de Expedición
                  </label>
                  <p className="text-xs text-pres-text-secondary mt-0.5 transition-colors">
                    {modificacionActual?.fecha_expedicion
                      ? formatISODate(modificacionActual.fecha_expedicion, {
                        year: 'numeric',
                        month: 'long',
                        day: 'numeric'
                      })
                      : 'Sin fecha'}
                  </p>
                </div>

                {documentoExistente && (
                  <div className="pt-2 border-t border-pres-border transition-colors">
                    <label className="pres-code text-pres-text-secondary uppercase tracking-wide mb-1.5 block transition-colors">
                      Documento
                    </label>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => window.open(documentoExistente.url, '_blank')}
                      className="w-full bg-blue-50 dark:bg-blue-900/30 border-blue-300 dark:border-blue-700 text-blue-700 dark:text-blue-300 hover:bg-blue-100 dark:hover:bg-blue-900/50 transition-colors h-8 text-xs"
                    >
                      <FileText className="h-3 w-3 mr-1.5" />
                      Ver Documento PDF
                    </Button>
                  </div>
                )}

                <div className="pt-2 border-t border-pres-border transition-colors">
                  <div className="p-2 bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-800 rounded-md transition-colors">
                    <p className="pres-code text-emerald-800 dark:text-emerald-200 transition-colors">
                      ✓ Modificación autorizada mediante acto administrativo oficial
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Botón Volver */}
        <div className="mt-6 flex justify-center">
          <Button
            onClick={onCerrar}
            className={cn(
              'px-8 py-2 transition-all',
              `bg-gradient-to-br ${moduleColors.gradient} text-white hover:opacity-90`
            )}
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Volver al Listado
          </Button>
        </div>
      </div>
    </div>
  )
})