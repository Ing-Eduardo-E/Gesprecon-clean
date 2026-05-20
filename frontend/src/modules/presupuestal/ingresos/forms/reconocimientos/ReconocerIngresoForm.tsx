/**
 * Formulario para reconocer nuevo ingreso (crear REC-YYYY-NNNN)
 * Patrón: Embedded Form con onClose obligatorio
 * MEJORADO: Integración con RubroPresupuestalSelector para importar datos del presupuesto aprobado
 * ACTUALIZADO: Usa SelectorDeudor en lugar de campos manuales de tercero
 * ACTUALIZADO: Incluye modal para crear deudor inline e importar desde Excel
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { X, Save, AlertCircle, TrendingUp } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { VisuallyHidden } from '@radix-ui/react-visually-hidden'
import { toast } from 'sonner'
import { toISODateString } from '@/utils/dateUtils'
import { useReconocerIngreso } from '../../hooks'
import type { ReconocerIngresoDTO } from '../../types'
import RubroPresupuestalSelector from '../../../disponibilidades/components/RubroPresupuestalSelector'
import { useRubroPresupuestalById } from '../../../disponibilidades/hooks/useRubrosPresupuestales'
import { RubrosPresupuestalesService } from '../../../disponibilidades/services/rubrosPresupuestalesService'
import { SelectorDeudor, CrearDeudorForm, ImportarDeudoresModal } from '@/modules/deudores'
import type { DeudorSelect, Deudor } from '@/modules/deudores'
import { FechaHabilPicker } from '@/modules/configuracion'
import { logger } from '@/utils/logger'

interface ReconocerIngresoFormProps {
  onClose: () => void // OBLIGATORIO - patrón embedded
  onSuccess?: () => void
  rubroIdInicial?: number
}

export const ReconocerIngresoForm: React.FC<ReconocerIngresoFormProps> = ({
  onClose,
  onSuccess,
  rubroIdInicial,
}) => {
  const [formData, setFormData] = useState<Partial<ReconocerIngresoDTO>>({
    rubro_id: rubroIdInicial,
  })

  const [rubroSeleccionadoId, setRubroSeleccionadoId] = useState<number | undefined>(rubroIdInicial)
  const [deudorSeleccionado, setDeudorSeleccionado] = useState<DeudorSelect | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [mostrarModalCrearDeudor, setMostrarModalCrearDeudor] = useState(false)
  const [mostrarModalImportar, setMostrarModalImportar] = useState(false)
  
  const reconocerMutation = useReconocerIngreso()
  const { data: rubroSeleccionado } = useRubroPresupuestalById(rubroSeleccionadoId)

  // Efecto: Actualizar formData cuando se selecciona un rubro
  useEffect(() => {
    if (rubroSeleccionado) {
      setFormData((prev) => ({
        ...prev,
        rubro_id: rubroSeleccionado.id,
        concepto: prev.concepto || `Reconocimiento de ingreso - ${rubroSeleccionado.nombre_cuenta}`,
      }))
      // Limpiar error de rubro si existía
      setErrors((prev) => {
        const newErrors = { ...prev }
        delete newErrors.rubro_id
        return newErrors
      })
    }
  }, [rubroSeleccionado])

  // Validación de valor reconocido vs disponible
  const validarValorReconocido = (valor: number): boolean => {
    if (!rubroSeleccionado) return true
    
    const disponible = parseFloat(rubroSeleccionado.disponible.toString())
    
    if (valor > disponible) {
      setErrors((prev) => ({
        ...prev,
        valor_reconocido: `El valor reconocido ($${valor.toLocaleString()}) supera el disponible ($${disponible.toLocaleString()})`
      }))
      return false
    }
    
    // Limpiar error si es válido
    setErrors((prev) => {
      const newErrors = { ...prev }
      delete newErrors.valor_reconocido
      return newErrors
    })
    
    return true
  }

  const handleChange = (
    e?: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
    fieldName?: string,
    fieldValue?: string
  ) => {
    const name = fieldName || (e && e.target.name)
    const value = fieldValue !== undefined ? fieldValue : (e && e.target.value)
    if (!name) return
    setFormData((prev) => ({ ...prev, [name]: value }))

    // Validación en tiempo real para valor_reconocido
    if (name === 'valor_reconocido' && value) {
      const valorNumerico = parseFloat(value)
      if (!isNaN(valorNumerico)) {
        validarValorReconocido(valorNumerico)
      }
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    // Validaciones finales
    if (!rubroSeleccionadoId) {
      setErrors((prev) => ({
        ...prev,
        rubro_id: 'Debe seleccionar un rubro de ingresos'
      }))
      return
    }

    if (!deudorSeleccionado) {
      setErrors((prev) => ({
        ...prev,
        deudor_id: 'Debe seleccionar un deudor'
      }))
      return
    }

    if (formData.valor_reconocido) {
      const valorNumerico = parseFloat(formData.valor_reconocido.toString())
      if (!validarValorReconocido(valorNumerico)) {
        return
      }
    }

    try {
      // Preparar datos para envío
      // Los inputs type="date" ya devuelven string en formato YYYY-MM-DD, 
      // no necesitamos convertirlos, solo enviarlos directamente
      const dataToSend: ReconocerIngresoDTO = {
        ...formData,
        deudor_id: deudorSeleccionado?.id,
        // Las fechas ya vienen en formato correcto del input, no convertir
        fecha_reconocimiento: formData.fecha_reconocimiento,
        fecha_vencimiento: formData.fecha_vencimiento,
      } as ReconocerIngresoDTO
      
      const resultado = await reconocerMutation.mutateAsync(dataToSend)
      
      toast.success('Ingreso reconocido exitosamente', {
        description: `${rubroSeleccionado?.codigo_completo} - ${RubrosPresupuestalesService.formatearValor(formData.valor_reconocido || 0)}`,
        duration: 5000,
      })
      
      onSuccess?.()
      onClose()
    } catch (error) {
      logger.error('Error al reconocer ingreso:', error)
      
      toast.error('Error al reconocer ingreso', {
        description: error instanceof Error ? error.message : 'Por favor, intente nuevamente',
        duration: 5000,
      })
      
      setErrors((prev) => ({
        ...prev,
        submit: 'Error al guardar el reconocimiento. Por favor, intente nuevamente.'
      }))
    }
  }

  return (
    <Card className="w-full bg-pres-bg">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <TrendingUp className="h-5 w-5" />
          Reconocer Nuevo Ingreso
        </CardTitle>
        <Button variant="ghost" size="sm" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Error general de submit */}
          {errors.submit && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{errors.submit}</AlertDescription>
            </Alert>
          )}

          {/* Selector de Rubro con búsqueda inteligente */}
          <div className="space-y-2">
            <Label htmlFor="rubro_selector">Rubro de Ingreso *</Label>
            <RubroPresupuestalSelector
              value={rubroSeleccionadoId}
              onValueChange={setRubroSeleccionadoId}
              placeholder="Buscar rubro de ingreso por código o nombre..."
              error={errors.rubro_id}
              mostrarSaldo={true}
              tipoPresupuesto="INGRESO"
            />
            <p className="text-xs text-muted-foreground">
              Solo se muestran rubros de INGRESO tipo C (cuentas finales) aprobados
            </p>
          </div>

          {/* Información del presupuesto del rubro seleccionado */}
          {rubroSeleccionado && (
            <Alert>
              <TrendingUp className="h-4 w-4" />
              <AlertDescription>
                <div className="grid grid-cols-2 gap-3 mt-2 text-sm">
                  <div>
                    <span className="font-medium">Presupuesto Inicial:</span>
                    <div className="text-muted-foreground">
                      {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.presupuesto_inicial || 0)}
                    </div>
                  </div>
                  <div>
                    <span className="font-medium">Presupuesto Actual:</span>
                    <div className="text-muted-foreground">
                      {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.presupuesto_actual || 0)}
                    </div>
                  </div>
                  <div>
                    <span className="font-medium">Ejecutado:</span>
                    <div className="text-muted-foreground">
                      {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.ejecutado || 0)}
                    </div>
                  </div>
                  <div>
                    <span className="font-medium">Disponible:</span>
                    <Badge variant={rubroSeleccionado.disponible > 0 ? "default" : "destructive"}>
                      {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.disponible || 0)}
                    </Badge>
                  </div>
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* Valor a Reconocer */}
          <div>
            <Label htmlFor="valor_reconocido">Valor a Reconocer *</Label>
            <Input
              id="valor_reconocido"
              name="valor_reconocido"
              type="number"
              step="0.01"
              min="0"
              value={formData.valor_reconocido || ''}
              onChange={handleChange}
              className={errors.valor_reconocido ? 'border-red-500' : ''}
              required
            />
            {errors.valor_reconocido && (
              <p className="text-sm text-destructive mt-1 flex items-center gap-1">
                <AlertCircle className="h-3 w-3" />
                {errors.valor_reconocido}
              </p>
            )}
          </div>

          {/* Selector de Deudor */}
          <div className="space-y-4 pt-4 border-t">
            <SelectorDeudor
              value={deudorSeleccionado}
              onChange={(deudor) => {
                setDeudorSeleccionado(deudor)
                // Limpiar error si se selecciona un deudor
                if (deudor) {
                  setErrors((prev) => {
                    const newErrors = { ...prev }
                    delete newErrors.deudor_id
                    return newErrors
                  })
                }
              }}
              label="Deudor (Tercero)"
              placeholder="Seleccionar deudor..."
              description="Persona o entidad que realizará el pago"
              required
              permitirCrear={true}
              onCrearNuevo={() => setMostrarModalCrearDeudor(true)}
              permitirImportar={true}
              onImportar={() => setMostrarModalImportar(true)}
            />
            {errors.deudor_id && (
              <p className="text-sm text-destructive flex items-center gap-1">
                <AlertCircle className="h-3 w-3" />
                {errors.deudor_id}
              </p>
            )}
            
            {/* Mostrar info del deudor seleccionado */}
            {deudorSeleccionado && (
              <div className="p-3 bg-pres-bg-inset rounded-md text-sm">
                <div className="font-medium">{deudorSeleccionado.nombre_completo}</div>
                <div className="text-pres-text-muted">{deudorSeleccionado.identificacion_completa}</div>
              </div>
            )}
          </div>

          {/* Modal para crear nuevo deudor */}
          <Dialog open={mostrarModalCrearDeudor} onOpenChange={setMostrarModalCrearDeudor}>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" aria-describedby={undefined}>
              <VisuallyHidden>
                <DialogTitle>Registrar Nuevo Deudor</DialogTitle>
              </VisuallyHidden>
              <CrearDeudorForm
                onClose={() => setMostrarModalCrearDeudor(false)}
                onSuccess={(deudorCreado: Deudor) => {
                  // Convertir Deudor a DeudorSelect para el selector
                  const deudorSelect: DeudorSelect = {
                    id: deudorCreado.id,
                    value: deudorCreado.id,
                    label: deudorCreado.nombre_completo,
                    nombre_completo: deudorCreado.nombre_completo,
                    numero_identificacion: deudorCreado.numero_identificacion,
                    identificacion_completa: deudorCreado.identificacion_completa || `${deudorCreado.tipo_identificacion} ${deudorCreado.numero_identificacion}`,
                  }
                  setDeudorSeleccionado(deudorSelect)
                  setMostrarModalCrearDeudor(false)
                  // Limpiar error de deudor
                  setErrors((prev) => {
                    const newErrors = { ...prev }
                    delete newErrors.deudor_id
                    return newErrors
                  })
                  toast.success('Deudor creado exitosamente', {
                    description: `${deudorCreado.nombre_completo} ha sido registrado y seleccionado`
                  })
                }}
              />
            </DialogContent>
          </Dialog>

          {/* Modal para importar deudores desde Excel */}
          <ImportarDeudoresModal
            open={mostrarModalImportar}
            onOpenChange={setMostrarModalImportar}
            onSuccess={() => {
              toast.success('Deudores importados', {
                description: 'Ya puede seleccionar un deudor de la lista actualizada'
              })
            }}
            tipoDeudorPredeterminado="USUARIO_SERVICIO"
          />

          {/* Concepto */}
          <div>
            <Label htmlFor="concepto">Concepto *</Label>
            <Textarea
              id="concepto"
              name="concepto"
              value={formData.concepto || ''}
              onChange={handleChange}
              rows={3}
              minLength={10}
              placeholder="Descripción detallada del reconocimiento de ingreso (mínimo 10 caracteres)"
              required
            />
          </div>

          {/* Fechas */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <FechaHabilPicker
                label="Fecha Reconocimiento *"
                value={formData.fecha_reconocimiento || ''}
                onChange={(val) => handleChange(undefined, 'fecha_reconocimiento', val)}
                soloHabiles={true}
                required
              />
            </div>

            <div>
              <FechaHabilPicker
                label="Fecha Vencimiento"
                value={formData.fecha_vencimiento || ''}
                onChange={(val) => handleChange(undefined, 'fecha_vencimiento', val)}
                soloHabiles={true}
              />
            </div>
          </div>

          {/* Documento Soporte */}
          <div>
            <Label htmlFor="numero_documento">Número de Documento Soporte</Label>
            <Input
              id="numero_documento"
              name="numero_documento"
              value={formData.numero_documento || ''}
              onChange={handleChange}
              placeholder="Ej: Factura #12345"
            />
          </div>

          {/* Observaciones */}
          <div>
            <Label htmlFor="observaciones">Observaciones</Label>
            <Textarea
              id="observaciones"
              name="observaciones"
              value={formData.observaciones || ''}
              onChange={handleChange}
              rows={2}
              placeholder="Observaciones adicionales (opcional)"
            />
          </div>

          {/* Botones de acción */}
          <div className="flex justify-end space-x-2 pt-4 border-t">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={reconocerMutation.isPending || !rubroSeleccionadoId}
            >
              <Save className="h-4 w-4 mr-2" />
              {reconocerMutation.isPending ? 'Guardando...' : 'Reconocer Ingreso'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
