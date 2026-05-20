/**
 * Modal para validar disponibilidad presupuestal para nómina
 * 
 * Este componente permite:
 * - Validar disponibilidad presupuestal para un período de nómina
 * - Mostrar detalles de rubros afectados
 * - Generar recomendaciones de ajuste
 */

import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Calculator, DollarSign, AlertTriangle, CheckCircle, TrendingUp, TrendingDown } from 'lucide-react'
import axios from 'axios'

import type { ValidacionDisponibilidadNomina, ResultadoIntegracion } from '../types/integration.types'
import { presupuestalIntegrationService } from '../services/integrationService'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { logger } from '@/utils/logger'

interface ValidacionDisponibilidadPresupuestalModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (validacion: ValidacionDisponibilidadNomina) => void
}

export const ValidacionDisponibilidadPresupuestalModal: React.FC<ValidacionDisponibilidadPresupuestalModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  const { vigenciaActual } = useVigenciaContext()
  // CRÍTICO: nunca usar año del sistema como fallback.
  const vigenciaAnio = vigenciaActual?.anio ?? 0

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [resultado, setResultado] = useState<ResultadoIntegracion | null>(null)
  const [validacion, setValidacion] = useState<ValidacionDisponibilidadNomina | null>(null)
  
  const [formData, setFormData] = useState({
    vigencia_fiscal: vigenciaAnio,
    periodo_nomina: {
      mes: new Date().getMonth() + 1,
      año: vigenciaAnio
    },
    valor_total_nomina: 0
  })

  // Resetear formulario cuando se cierra el modal
  useEffect(() => {
    if (!open) {
      setResultado(null)
      setValidacion(null)
      setFormData({
        vigencia_fiscal: vigenciaAnio,
        periodo_nomina: {
          mes: new Date().getMonth() + 1,
          año: vigenciaAnio
        },
        valor_total_nomina: 0
      })
    }
  }, [open])

  const onSubmit = async () => {
    setIsSubmitting(true)
    setResultado(null)

    try {
      // Validaciones adicionales antes de enviar
      if (formData.valor_total_nomina <= 0) {
        setResultado({
          exito: false,
          mensaje: 'El valor total de la nómina debe ser mayor a cero.'
        })
        setIsSubmitting(false)
        return
      }

      if (formData.vigencia_fiscal < 2000 || formData.vigencia_fiscal > 2100) {
        setResultado({
          exito: false,
          mensaje: 'La vigencia fiscal debe estar en un rango válido (2000-2100).'
        })
        setIsSubmitting(false)
        return
      }

      const resultadoValidacion = await presupuestalIntegrationService.validarDisponibilidadNomina(formData as ValidacionDisponibilidadNomina)
      
      setResultado(resultadoValidacion)
      
      if (resultadoValidacion.exito && resultadoValidacion.datos) {
        const validacionDatos = resultadoValidacion.datos as unknown as ValidacionDisponibilidadNomina
        setValidacion(validacionDatos)
        
        if (onSuccess) {
          onSuccess(validacionDatos)
        }
      }
    } catch (error) {
      logger.error('Error al validar disponibilidad presupuestal:', error)
      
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
            mensajeError = 'No se encontró información presupuestal para los datos proporcionados.'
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

  const meses = [
    { value: 1, label: 'Enero' },
    { value: 2, label: 'Febrero' },
    { value: 3, label: 'Marzo' },
    { value: 4, label: 'Abril' },
    { value: 5, label: 'Mayo' },
    { value: 6, label: 'Junio' },
    { value: 7, label: 'Julio' },
    { value: 8, label: 'Agosto' },
    { value: 9, label: 'Septiembre' },
    { value: 10, label: 'Octubre' },
    { value: 11, label: 'Noviembre' },
    { value: 12, label: 'Diciembre' }
  ]

  const formatearMoneda = (valor: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP'
    }).format(valor)
  }

  const obtenerEstadoRubro = (rubro: { valor_disponible: number; valor_requerido: number; diferencia: number }) => {
    if (rubro.diferencia >= 0) {
      return { texto: 'Disponible', color: 'bg-green-100 text-green-800', icon: CheckCircle }
    } else {
      return { texto: 'Deficit', color: 'bg-red-100 text-red-800', icon: AlertTriangle }
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Calculator className="h-5 w-5" />
            Validación de Disponibilidad Presupuestal
          </DialogTitle>
          <DialogDescription>
            Verifique la disponibilidad presupuestal antes de procesar la nómina del período.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Datos de la nómina */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <DollarSign className="h-4 w-4" />
                1. Datos de la Nómina
              </CardTitle>
              <CardDescription>
                Información básica del período de nómina a validar.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <Label htmlFor="vigencia_fiscal">Vigencia Fiscal</Label>
                  <Input
                    type="number"
                    id="vigencia_fiscal"
                    value={formData.vigencia_fiscal}
                    onChange={(e) => setFormData(prev => ({ 
                      ...prev, 
                      vigencia_fiscal: Number(e.target.value) 
                    }))}
                    placeholder="Año"
                  />
                </div>

                <div>
                  <Label htmlFor="mes">Mes</Label>
                  <Select 
                    onValueChange={(value) => setFormData(prev => ({ 
                      ...prev, 
                      periodo_nomina: { 
                        ...prev.periodo_nomina, 
                        mes: Number(value) 
                      } 
                    }))}
                    value={formData.periodo_nomina.mes.toString()}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {meses.map(mes => (
                        <SelectItem key={mes.value} value={mes.value.toString()}>
                          {mes.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  <Label htmlFor="año">Año</Label>
                  <Input
                    type="number"
                    id="año"
                    value={formData.periodo_nomina.año}
                    onChange={(e) => setFormData(prev => ({ 
                      ...prev, 
                      periodo_nomina: { 
                        ...prev.periodo_nomina, 
                        año: Number(e.target.value) 
                      } 
                    }))}
                    placeholder="Año"
                  />
                </div>

                <div className="col-span-3">
                  <Label htmlFor="valor_total_nomina">Valor Total de Nómina</Label>
                  <Input
                    type="number"
                    id="valor_total_nomina"
                    value={formData.valor_total_nomina}
                    onChange={(e) => setFormData(prev => ({ 
                      ...prev, 
                      valor_total_nomina: Number(e.target.value) 
                    }))}
                    placeholder="0"
                    className="text-lg font-semibold"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Resultado de la validación */}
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

          {/* Detalle de rubros presupuestales */}
          {validacion && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-4 w-4" />
                  2. Detalle de Rubros Presupuestales
                </CardTitle>
                <CardDescription>
                  Análisis de disponibilidad por rubro presupuestal.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {/* Resumen general */}
                  <div className="p-4 bg-gray-50 rounded-md">
                    <div className="grid grid-cols-3 gap-4 text-center">
                      <div>
                        <p className="text-sm text-gray-500">Valor Requerido</p>
                        <p className="text-xl font-bold text-blue-600">
                          {formatearMoneda(validacion.valor_total_nomina)}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Valor Disponible</p>
                        <p className="text-xl font-bold text-green-600">
                          {formatearMoneda(
                            validacion.rubros_presupuestales.reduce((sum, rubro) => sum + rubro.valor_disponible, 0)
                          )}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Estado General</p>
                        <Badge className={validacion.valida ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}>
                          {validacion.valida ? 'VÁLIDA' : 'NO VÁLIDA'}
                        </Badge>
                      </div>
                    </div>
                  </div>

                  {/* Tabla de rubros */}
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse border border-gray-200">
                      <thead>
                        <tr className="bg-gray-50">
                          <th className="border border-gray-200 px-4 py-2 text-left">Rubro</th>
                          <th className="border border-gray-200 px-4 py-2 text-right">Disponible</th>
                          <th className="border border-gray-200 px-4 py-2 text-right">Requerido</th>
                          <th className="border border-gray-200 px-4 py-2 text-right">Diferencia</th>
                          <th className="border border-gray-200 px-4 py-2 text-center">Estado</th>
                        </tr>
                      </thead>
                      <tbody>
                        {validacion.rubros_presupuestales.map((rubro, index) => {
                          const estado = obtenerEstadoRubro(rubro)
                          const Icono = estado.icon
                          
                          return (
                            <tr key={index} className="hover:bg-gray-50">
                              <td className="border border-gray-200 px-4 py-2">
                                <div>
                                  <p className="font-medium">{rubro.nombre}</p>
                                  <p className="text-sm text-gray-500">{rubro.codigo}</p>
                                </div>
                              </td>
                              <td className="border border-gray-200 px-4 py-2 text-right">
                                {formatearMoneda(rubro.valor_disponible)}
                              </td>
                              <td className="border border-gray-200 px-4 py-2 text-right">
                                {formatearMoneda(rubro.valor_requerido)}
                              </td>
                              <td className="border border-gray-200 px-4 py-2 text-right">
                                <div className="flex items-center justify-end gap-1">
                                  {rubro.diferencia < 0 && <TrendingDown className="h-4 w-4 text-red-500" />}
                                  {rubro.diferencia > 0 && <TrendingUp className="h-4 w-4 text-green-500" />}
                                  <span className={rubro.diferencia < 0 ? 'text-red-600' : rubro.diferencia > 0 ? 'text-green-600' : 'text-gray-600'}>
                                    {formatearMoneda(Math.abs(rubro.diferencia))}
                                  </span>
                                </div>
                              </td>
                              <td className="border border-gray-200 px-4 py-2 text-center">
                                <Badge className={estado.color}>
                                  <div className="flex items-center gap-1">
                                    <Icono className="h-3 w-3" />
                                    {estado.texto}
                                  </div>
                                </Badge>
                              </td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>

                  {/* Mensaje de validación */}
                  <div className={`p-4 rounded-md ${validacion.valida ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'}`}>
                    <div className="flex items-center gap-2">
                      {validacion.valida ? (
                        <CheckCircle className="h-5 w-5 text-green-600" />
                      ) : (
                        <AlertTriangle className="h-5 w-5 text-red-600" />
                      )}
                      <p className={`font-medium ${validacion.valida ? 'text-green-800' : 'text-red-800'}`}>
                        {validacion.mensaje}
                      </p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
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
              disabled={isSubmitting || formData.valor_total_nomina <= 0}
            >
              {isSubmitting ? 'Validando...' : 'Validar Disponibilidad'}
            </Button>
          </DialogFooter>
        </div>
      </DialogContent>
    </Dialog>
  )
}