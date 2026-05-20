import React, { useMemo, useCallback } from 'react'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { FechaHabilPicker } from '@/modules/configuracion'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { TIPO_OPERACION_LABELS, type FuenteFinanciacionCDP } from '../types/cdp.types'
import type { CDPFormData } from '../types/cdp.types'
import TablaRubrosCompacta from './TablaRubrosCompacta'
import { Keyboard } from 'lucide-react'

interface CDPFormDatosProps {
  formData: Partial<CDPFormData>
  updateField: (field: keyof CDPFormData, value: unknown) => void
  errors?: Record<string, string>
  loadingNumero?: boolean
  dependenciasOpciones: Array<{ value: string, label: string }>
  onDisponibilidadChange: (valida: boolean, mensaje: string) => void
  esEdicion?: boolean
}

export const CDPFormDatos: React.FC<CDPFormDatosProps> = ({
  formData,
  updateField,
  errors = {},
  loadingNumero = false,
  dependenciasOpciones,
  onDisponibilidadChange,
  esEdicion = false
}) => {

  // ========== BPIN ==========
  const { user } = useAuth()
  const usaBPIN = user?.empresa?.usa_bpin ?? false

  const requiereBPIN = useMemo(() => {
    if (!usaBPIN) return false
    if (!formData.detalles || formData.detalles.length === 0) return false
    return formData.detalles.some(d => d.rubro_id)
  }, [usaBPIN, formData.detalles])

  // ========== MEMOIZACIÓN PARA EVITAR LOOP INFINITO ==========

  // Memoizar array de líneas para TablaRubrosCompacta
  const lineasMemoizadas = useMemo(() => {
    return Array.isArray(formData.detalles)
      ? formData.detalles.map(d => ({
        rubro_id: d.rubro_id,
        valor: d.valor,
        fuente_financiacion: d.fuente_financiacion as FuenteFinanciacionCDP | undefined,
        centro_costos: d.centro_costos
      }))
      : []
  }, [formData.detalles])

  // Memoizar callback onLineasChange
  const handleLineasChange = useCallback((lineas: Array<{
    rubro_id?: number
    valor?: number
    fuente_financiacion?: FuenteFinanciacionCDP
    centro_costos?: string
    tipo_operacion?: string
  }>) => {
    const detalles = lineas.map((linea) => ({
      rubro_id: linea.rubro_id,
      valor: linea.valor,
      fuente_financiacion: linea.fuente_financiacion,
      centro_costos: linea.centro_costos,
      tipo_operacion: linea.tipo_operacion
    }))
    updateField('detalles', detalles)
  }, [updateField])

  // Memoizar callback onSumaChange
  const handleSumaChange = useCallback((valor: number) => {
    updateField('valor_solicitado', valor)
  }, [updateField])

  // Memoizar objeto de errores
  const erroresMemoizados = useMemo(() => ({
    rubro_presupuestal: errors.rubro_presupuestal,
    valor_solicitado: errors.valor_solicitado,
    detalles: errors.detalles
  }), [errors.rubro_presupuestal, errors.valor_solicitado, errors.detalles])

  return (
    <div className="space-y-2">

      {/* Información Técnica del CDP */}
      <Card className="rounded-sm border-pres-border shadow-sm transition-colors">
        <CardHeader className="px-1.5 py-0.5 bg-pres-bg-inset border-b border-pres-border transition-colors">
          <CardTitle className="pres-subtitle text-pres-text transition-colors">Información Técnica del CDP</CardTitle>
          <CardDescription className="pres-code text-pres-text-secondary transition-colors">
            Datos básicos y numeración automática del certificado
          </CardDescription>
        </CardHeader>
        <CardContent className="px-1.5 py-1 bg-pres-bg-card transition-colors">
          <div className="grid grid-cols-12 gap-1 text-[11px]">
            {/* Número CDP */}
            <div className="col-span-4">
              <Label className="pres-code text-pres-text-secondary transition-colors">Número CDP</Label>
              <Input
                className="h-6 text-[11px] px-1.5 bg-pres-bg-inset text-pres-text border-pres-border transition-colors"
                value={formData.numero_cdp || (loadingNumero ? 'Cargando...' : '')}
                disabled
                placeholder="Auto-generado"
              />
            </div>

            {/* Fecha de Expedición */}
            <div className="col-span-4">
              <FechaHabilPicker
                label="Fecha de Expedición"
                value={formData.fecha_expedicion || formData.fecha_elaboracion}
                onChange={(value) => updateField('fecha_expedicion', value)}
                soloHabiles={true}
                placeholder="Seleccione fecha"
              />
            </div>

            {/* Vigencia CDP (días) */}
            <div className="col-span-4">
              <Label className="pres-code text-pres-text-secondary transition-colors">Vigencia CDP (días)</Label>
              <Input
                className="h-6 text-[11px] px-1.5 bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all"
                type="number"
                min="1"
                max="365"
                value={formData.dias_vigencia_cdp || 30}
                onChange={(e) => updateField('dias_vigencia_cdp', parseInt(e.target.value) || 30)}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Selección de Rubro */}
      <Card className="rounded-sm border-pres-border shadow-sm transition-colors">
        <CardHeader className="px-1.5 py-0.5 bg-pres-bg-inset border-b border-pres-border transition-colors">
          <CardTitle className="pres-subtitle text-pres-text transition-colors">Rubro Presupuestal</CardTitle>
        </CardHeader>
        <CardContent className="px-1.5 py-1 bg-pres-bg-card transition-colors">
          <div className="space-y-1">
            {/* TablaRubrosCompacta con props MEMOIZADAS para evitar loop infinito */}
            <TablaRubrosCompacta
              lineas={lineasMemoizadas}
              onLineasChange={handleLineasChange}
              onSumaChange={handleSumaChange}
              onDisponibilidadChange={onDisponibilidadChange}
              errors={erroresMemoizados}
              esEdicion={esEdicion}
            />
          </div>
        </CardContent>
      </Card>

      {/* Datos de la Operación */}
      <Card className="rounded-sm border-pres-border shadow-sm transition-colors">
        <CardHeader className="px-1.5 py-0.5 bg-pres-bg-inset border-b border-pres-border transition-colors">
          <CardTitle className="pres-subtitle text-pres-text transition-colors">Datos de la Operación</CardTitle>
        </CardHeader>
        <CardContent className="px-1.5 py-1 bg-pres-bg-card transition-colors">
          <div className="space-y-2">
            {/* Primera fila: Dependencia Solicitante y Situación de Fondos */}
            <div className="grid grid-cols-2 gap-2">
              {/* Dependencia Solicitante */}
              <div>
                <Label className="pres-code text-pres-text-secondary transition-colors mb-1 block">Dependencia Solicitante *</Label>
                <Select
                  value={formData.dependencia_solicitante || ''}
                  onValueChange={(value) => updateField('dependencia_solicitante', value)}
                  required
                >
                  <SelectTrigger className="h-6 text-[11px] px-1.5 bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all">
                    <SelectValue placeholder="Seleccionar dependencia..." />
                  </SelectTrigger>
                  <SelectContent className="bg-pres-bg-card border-pres-border shadow-lg">
                    {dependenciasOpciones
                      .filter((dep, index, array) => dep.value && array.findIndex(d => d.value === dep.value) === index)
                      .map((dep) => (
                        <SelectItem key={dep.value} value={dep.value} className="text-[11px] text-pres-text">
                          {dep.label}
                        </SelectItem>
                      ))
                    }
                  </SelectContent>
                </Select>
                {errors.dependencia_solicitante && (
                  <div className="text-red-500 dark:text-red-400 text-[10px] mt-0.5 transition-colors">{errors.dependencia_solicitante}</div>
                )}
              </div>

              {/* Situación de Fondos */}
              <div>
                <Label className="pres-code text-pres-text-secondary transition-colors mb-1 block">Situación de Fondos *</Label>
                <Select
                  value={formData.situacion_fondos || 'APROPIACION'}
                  onValueChange={(value) => updateField('situacion_fondos', value)}
                  required
                >
                  <SelectTrigger className="h-6 text-[11px] px-1.5 bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all">
                    <SelectValue placeholder="Seleccionar situación..." />
                  </SelectTrigger>
                  <SelectContent className="bg-pres-bg-card border-pres-border shadow-lg">
                    <SelectItem value="APROPIACION" className="text-[11px] text-pres-text">
                      Apropiación Vigente
                    </SelectItem>
                    <SelectItem value="VIGENCIAS_FUTURAS" className="text-[11px] text-pres-text">
                      Vigencias Futuras
                    </SelectItem>
                  </SelectContent>
                </Select>
                {errors.situacion_fondos && (
                  <div className="text-red-500 dark:text-red-400 text-[10px] mt-0.5 transition-colors">{errors.situacion_fondos}</div>
                )}
              </div>
            </div>

            {/* Segunda fila: Tipo de Operación */}
            <div>
              <Label className="pres-code text-pres-text-secondary transition-colors mb-1 block">Tipo de Operación *</Label>
              <Select
                value={formData.tipo_operacion || '__no_selection__'}
                onValueChange={(value) => updateField('tipo_operacion', value === '__no_selection__' ? undefined : value)}
                required
              >
                <SelectTrigger className="h-6 text-[11px] px-1.5 bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all">
                  <SelectValue placeholder="Seleccionar tipo de operación..." />
                </SelectTrigger>
                <SelectContent className="bg-pres-bg-card border-pres-border shadow-lg">
                  <SelectItem value="__no_selection__" className="text-[11px] text-pres-text-muted">
                    Seleccione tipo de operación...
                  </SelectItem>
                  {Object.entries(TIPO_OPERACION_LABELS).map(([key, label]) => (
                    <SelectItem key={key} value={key} className="text-[11px] text-pres-text">
                      {label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.tipo_operacion && (
                <div className="text-red-500 dark:text-red-400 text-[10px] mt-0.5 transition-colors">{errors.tipo_operacion}</div>
              )}
            </div>

            {/* Tercera fila: Objeto del Gasto (ancho completo) */}
            <div>
              <Label className="pres-code text-pres-text-secondary transition-colors mb-1 block">Objeto del Gasto *</Label>
              <Textarea
                className="min-h-[60px] text-[11px] px-1.5 py-1 resize-none uppercase bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 placeholder:text-pres-text-muted transition-all"
                value={formData.objeto_gasto || ''}
                onChange={(e) => updateField('objeto_gasto', e.target.value.toUpperCase())}
                placeholder="DESCRIBA DETALLADAMENTE EL OBJETO DEL GASTO..."
                required
              />
              {errors.objeto_gasto && (
                <div className="text-red-500 dark:text-red-400 text-[10px] mt-0.5 transition-colors">{errors.objeto_gasto}</div>
              )}
            </div>

            {/* Cuarta fila: Observaciones (ancho completo, opcional) */}
            <div>
              <Label className="pres-code text-pres-text-secondary transition-colors mb-1 block">
                Observaciones
                <span className="text-pres-text-muted ml-1 transition-colors">(Opcional)</span>
              </Label>
              <Textarea
                className="min-h-[50px] text-[11px] px-1.5 py-1 resize-none bg-pres-bg-card text-pres-text border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 placeholder:text-pres-text-muted transition-all"
                value={formData.observaciones || ''}
                onChange={(e) => updateField('observaciones', e.target.value)}
                placeholder="Observaciones adicionales sobre el CDP..."
              />
              {errors.observaciones && (
                <div className="text-red-500 dark:text-red-400 text-[10px] mt-0.5 transition-colors">{errors.observaciones}</div>
              )}
            </div>

            {/* BPIN — tarjeta informativa read-only, solo para Alcaldías/Gobernaciones */}
            {requiereBPIN && formData.bpin_info && (
              <div className="grid grid-cols-1 gap-2 border-t border-pres-border pt-2 mt-2">
                <div className="rounded-md border border-blue-200 bg-blue-50 dark:bg-blue-950/30 dark:border-blue-800 p-2">
                  <p className="pres-code text-blue-700 dark:text-blue-400 text-[10px] font-semibold mb-1">
                    PROYECTO BPIN
                  </p>
                  <p className="text-[11px] text-pres-text font-mono">
                    {formData.bpin_info.codigo_bpin ?? '—'}
                  </p>
                  {formData.bpin_info.producto_meta && (
                    <p className="text-[10px] text-pres-text-secondary mt-0.5">
                      {formData.bpin_info.producto_meta}
                      {formData.bpin_info.meta_fisica && (
                        <span className="ml-1 font-medium">
                          · Meta: {formData.bpin_info.meta_fisica} {formData.bpin_info.unidad_medida}
                        </span>
                      )}
                    </p>
                  )}
                </div>
              </div>
            )}
            {requiereBPIN && !formData.bpin_info && (
              <div className="mt-2 p-2 rounded border border-amber-200 bg-amber-50 dark:bg-amber-950/30 text-[10px] text-amber-700 dark:text-amber-400">
                ⚠ El rubro seleccionado no tiene código BPIN asignado. Configúrelo en Gestión BPIN.
              </div>
            )}

          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default CDPFormDatos