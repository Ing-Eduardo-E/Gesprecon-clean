/**
 * Modal para generar asiento contable de nómina
 * 
 * Este componente permite:
 * - Generar asiento contable a partir de una liquidación de nómina
 * - Configurar detalles contables
 * - Previsualizar el asiento antes de generarlo
 */

import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
// import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { FileText, Calculator, CheckCircle, AlertTriangle, TrendingUp, Eye } from 'lucide-react'
import axios from 'axios'

import type { GenerarAsientoNominaData, PlantillaContableNomina, ResultadoIntegracion } from '../types/integration.types'
import { contabilidadIntegrationService } from '../services/integrationService'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { getTodayISO } from '@/utils/dateUtils'

import type { LiquidacionNomina, AsientoContable, GenerarAsientoContableModalProps } from './AsientoContableHelpers'
import { generarDetallesDesdePlantilla, formatearMoneda, tiposOrigen, DetallesAsientoTable } from './AsientoContableHelpers'
import { logger } from '@/utils/logger'

export const GenerarAsientoContableModal: React.FC<GenerarAsientoContableModalProps> = ({
  open,
  onOpenChange,
  liquidacionNomina,
  onSuccess
}) => {
  const { vigenciaActual } = useVigenciaContext()
  // CRÍTICO: nunca usar año del sistema como fallback.
  const vigenciaAnio = vigenciaActual?.anio ?? 0

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [resultado, setResultado] = useState<ResultadoIntegracion | null>(null)
  const [plantillas, setPlantillas] = useState<PlantillaContableNomina[]>([])
  const [plantillaSeleccionada, setPlantillaSeleccionada] = useState<PlantillaContableNomina | null>(null)
  
  const [formData, setFormData] = useState<GenerarAsientoNominaData>({
    periodo_contable: '',
    fecha_asiento: getTodayISO(),
    descripcion: '',
    origen: {
      tipo: 'LIQUIDACION_NOMINA',
      documento_referencia: '',
      periodo_nomina: {
        mes: new Date().getMonth() + 1,
        año: vigenciaAnio
      }
    },
    detalles: [],
    total_debito: 0,
    total_credito: 0,
    usuario_genera: '',
    empresa: ''
  })

  // Resetear formulario cuando se cierra el modal
  useEffect(() => {
    if (!open) {
      setResultado(null)
      setPlantillaSeleccionada(null)
      setFormData({
        periodo_contable: '',
        fecha_asiento: getTodayISO(),
        descripcion: '',
        origen: {
          tipo: 'LIQUIDACION_NOMINA',
          documento_referencia: '',
          periodo_nomina: {
            mes: new Date().getMonth() + 1,
            año: vigenciaAnio
          }
        },
        detalles: [],
        total_debito: 0,
        total_credito: 0,
        usuario_genera: '',
        empresa: ''
      })
    }
  }, [open])

  // Cargar plantillas contables al abrir el modal
  useEffect(() => {
    if (open) {
      const cargarPlantillas = async () => {
        try {
          const plantillasData = await contabilidadIntegrationService.obtenerPlantillasContables()
          setPlantillas(plantillasData)
        } catch (error) {
          logger.error('Error al cargar plantillas contables:', error)
        }
      }
      
      cargarPlantillas()
    }
  }, [open])

  // Pre-llenar datos si hay una liquidación de nómina
  useEffect(() => {
    if (liquidacionNomina && open) {
      const totalDevengado = liquidacionNomina.resumen?.total_devengado || 0
      // const totalDescuentos = liquidacionNomina.resumen?.total_descuentos || 0
      
      setFormData(prev => ({
        ...prev,
        descripcion: `Asiento contable de nómina - ${liquidacionNomina.periodo?.mes}/${liquidacionNomina.periodo?.año}`,
        origen: {
          ...prev.origen,
          documento_referencia: `LIQ_NOMINA_${liquidacionNomina.periodo?.mes}_${liquidacionNomina.periodo?.año}`,
          periodo_nomina: liquidacionNomina.periodo || prev.origen.periodo_nomina
        },
        total_debito: totalDevengado,
        total_credito: totalDevengado
      }))
    }
  }, [liquidacionNomina, open])

  // Cuando se selecciona una plantilla, actualizar los detalles
  useEffect(() => {
    if (plantillaSeleccionada) {
      // Aquí podríamos generar los detalles automáticamente basados en la plantilla
      // y los datos de la liquidación de nómina
      const detalles = liquidacionNomina ? generarDetallesDesdePlantilla(plantillaSeleccionada, liquidacionNomina) : []
      
      setFormData(prev => ({
        ...prev,
        detalles,
        total_debito: detalles.reduce((sum, det) => sum + det.valor_debito, 0),
        total_credito: detalles.reduce((sum, det) => sum + det.valor_credito, 0)
      }))
    }
  }, [plantillaSeleccionada, liquidacionNomina])

  const onSubmit = async () => {
    setIsSubmitting(true)
    setResultado(null)

    try {
      // Validaciones adicionales antes de enviar
      if (formData.detalles.length === 0) {
        setResultado({
          exito: false,
          mensaje: 'Debe agregar al menos un detalle al asiento contable.'
        })
        setIsSubmitting(false)
        return
      }

      if (formData.total_debito !== formData.total_credito) {
        setResultado({
          exito: false,
          mensaje: 'El asiento contable no está balanceado. El total débito debe ser igual al total crédito.'
        })
        setIsSubmitting(false)
        return
      }

      if (!formData.descripcion.trim()) {
        setResultado({
          exito: false,
          mensaje: 'La descripción del asiento es obligatoria.'
        })
        setIsSubmitting(false)
        return
      }

      const resultadoGeneracion = await contabilidadIntegrationService.generarAsientoNomina(formData)
      
      setResultado(resultadoGeneracion)
      
      if (resultadoGeneracion.exito && resultadoGeneracion.datos) {
        if (onSuccess) {
          onSuccess(resultadoGeneracion.datos as unknown as AsientoContable)
          setTimeout(() => {
            onOpenChange(false)
          }, 1500)
        }
      }
    } catch (error) {
      logger.error('Error al generar asiento contable de nómina:', error)
      
      // Manejo específico de errores
      let mensajeError = 'Error al procesar la solicitud. Intente nuevamente.'
      
      if (axios.isAxiosError(error)) {
        const status = error.response?.status
        const data = error.response?.data as { mensaje?: string }
        
        switch (status) {
          case 400:
            mensajeError = data?.mensaje || 'Datos de entrada inválidos. Verifique la información.'
            break
          case 401:
            mensajeError = 'No tiene permisos para realizar esta acción.'
            break
          case 403:
            mensajeError = 'Acceso denegado. Contacte al administrador.'
            break
          case 404:
            mensajeError = 'No se encontró la plantilla contable o las cuentas especificadas.'
            break
          case 409:
            mensajeError = 'Ya existe un asiento contable con esta referencia.'
            break
          case 500:
            mensajeError = 'Error interno del servidor. Contacte al administrador.'
            break
          default:
            mensajeError = data?.mensaje || `Error del servidor (${status}). Intente nuevamente.`
        }
      }
      
      setResultado({
        exito: false,
        mensaje: mensajeError
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Generar Asiento Contable de Nómina
          </DialogTitle>
          <DialogDescription>
            Genere el asiento contable correspondiente a la liquidación de nómina.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Datos básicos del asiento */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calculator className="h-4 w-4" />
                1. Datos del Asiento
              </CardTitle>
              <CardDescription>
                Información básica del asiento contable.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="periodo_contable">Período Contable</Label>
                  <Input
                    type="text"
                    id="periodo_contable"
                    value={formData.periodo_contable}
                    onChange={(e) => setFormData(prev => ({ ...prev, periodo_contable: e.target.value }))}
                    placeholder="Ej: 2024-02"
                  />
                </div>

                <div>
                  <Label htmlFor="fecha_asiento">Fecha del Asiento</Label>
                  <Input
                    type="date"
                    id="fecha_asiento"
                    value={formData.fecha_asiento}
                    onChange={(e) => setFormData(prev => ({ ...prev, fecha_asiento: e.target.value }))}
                  />
                </div>

                <div className="col-span-2">
                  <Label htmlFor="descripcion">Descripción</Label>
                  <Input
                    type="text"
                    id="descripcion"
                    value={formData.descripcion}
                    onChange={(e) => setFormData(prev => ({ ...prev, descripcion: e.target.value }))}
                    placeholder="Descripción del asiento"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="tipo_origen">Tipo de Origen</Label>
                  <Select 
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      origen: {
                        ...prev.origen,
                        tipo: value as 'LIQUIDACION_NOMINA' | 'PRESTACIONES_SOCIALES' | 'VALENCIA' | 'VACACIONES'
                      }
                    }))}
                    value={formData.origen.tipo}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposOrigen.map(tipo => (
                        <SelectItem key={tipo.value} value={tipo.value}>
                          {tipo.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  <Label htmlFor="documento_referencia">Documento de Referencia</Label>
                  <Input
                    type="text"
                    id="documento_referencia"
                    value={formData.origen.documento_referencia}
                    onChange={(e) => setFormData(prev => ({ 
                      ...prev, 
                      origen: { 
                        ...prev.origen, 
                        documento_referencia: e.target.value 
                      } 
                    }))}
                    placeholder="Número o código de referencia"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Plantillas contables */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-4 w-4" />
                2. Plantilla Contable
              </CardTitle>
              <CardDescription>
                Seleccione una plantilla para pre-configurar los detalles del asiento.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="plantilla">Plantilla</Label>
                  <Select 
                    onValueChange={(value) => {
                      const plantilla = plantillas.find(p => p.id === value)
                      setPlantillaSeleccionada(plantilla || null)
                    }}
                    value={plantillaSeleccionada?.id || ''}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {plantillas.map(plantilla => (
                        <SelectItem key={plantilla.id} value={plantilla.id}>
                          {plantilla.nombre}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  {plantillaSeleccionada && (
                    <div className="p-3 bg-gray-50 rounded-md">
                      <p className="font-medium">{plantillaSeleccionada.nombre}</p>
                      <p className="text-sm text-gray-500">{plantillaSeleccionada.tipo}</p>
                    </div>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Detalles del asiento */}
          <DetallesAsientoTable
            detalles={formData.detalles}
            totalDebito={formData.total_debito}
            totalCredito={formData.total_credito}
          />
          {/* Resultado de la operación */}
          {resultado && (
            <Alert className={resultado.exito ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'}>
              <div className="flex items-center gap-2">
                {resultado.exito ? (
                  <CheckCircle className="h-4 w-4 text-green-600" />
                ) : (
                  <AlertTriangle className="h-4 w-4 text-red-600" />
                )}
                <AlertDescription className={resultado.exito ? 'text-green-800' : 'text-red-800'}>
                  {resultado.mensaje}
                </AlertDescription>
              </div>
            </Alert>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isSubmitting}
            >
              Cerrar
            </Button>
            <Button
              type="button"
              onClick={onSubmit}
              disabled={isSubmitting || formData.detalles.length === 0 || formData.total_debito !== formData.total_credito || !formData.descripcion.trim()}
            >
              {isSubmitting ? 'Generando...' : 'Generar Asiento'}
            </Button>
          </DialogFooter>
        </div>
      </DialogContent>
    </Dialog>
  )
}