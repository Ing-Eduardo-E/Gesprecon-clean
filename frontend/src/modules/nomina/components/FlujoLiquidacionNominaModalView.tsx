import React from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Progress } from '@/components/ui/progress'
import { Calculator, DollarSign, Users, FileText, CheckCircle, AlertTriangle, TrendingUp, Clock, Settings, Calendar } from 'lucide-react'
import type { FlujoLiquidacionNomina, ResultadoIntegracion } from '../types/integration.types'

export interface EmpleadoLiquidacion {
  id: number
  nombre: string
  identificacion: string
  cargo: string
  salario_basico: number
  calculos?: {
    total_devengado: number
    total_descuentos: number
    neto_pagar: number
  }
}

export type ConfiguracionType = {
  validar_disponibilidad: boolean
  generar_rp: boolean
  generar_op: boolean
  generar_asiento: boolean
  conciliar_contabilidad: boolean
}

export type FormDataType = {
  periodo: { mes: number; año: number; tipo_quincena: 'PRIMERA' | 'SEGUNDA' | 'COMPLETA' }
  empleados: EmpleadoLiquidacion[]
  resumen: {
    total_empleados: number; total_devengado: number; total_descuentos: number
    total_neto: number; total_prestaciones: number; total_parafiscales: number
  }
}

export interface FlujoLiquidacionNominaModalViewProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  configuracion: ConfiguracionType
  setConfiguracion: React.Dispatch<React.SetStateAction<ConfiguracionType>>
  formData: FormDataType
  setFormData: React.Dispatch<React.SetStateAction<FormDataType>>
  liquidacion: FlujoLiquidacionNomina | null
  resultado: ResultadoIntegracion | null
  pasoActual: number
  isSubmitting: boolean
  onIniciarLiquidacion: () => Promise<void>
  onProcesarPaso: (paso: number) => Promise<void>
}

export function FlujoLiquidacionNominaModalView({
  open, onOpenChange, configuracion, setConfiguracion, formData, setFormData,
  liquidacion, resultado, pasoActual, isSubmitting,
  onIniciarLiquidacion: iniciarLiquidacion,
  onProcesarPaso: procesarPaso,
}: FlujoLiquidacionNominaModalViewProps) {
  const formatearMoneda = (valor: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP'
    }).format(valor)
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

  const tiposQuincena = [
    { value: 'PRIMERA', label: 'Primera Quincena' },
    { value: 'SEGUNDA', label: 'Segunda Quincena' },
    { value: 'COMPLETA', label: 'Mes Completo' }
  ]

  const obtenerEstadoPaso = (paso: number) => {
    if (paso < pasoActual) return 'completado'
    if (paso === pasoActual) return 'activo'
    return 'pendiente'
  }

  const obtenerIconoPaso = (paso: number) => {
    switch (paso) {
      case 1: return <Calculator className="h-4 w-4" />
      case 2: return <DollarSign className="h-4 w-4" />
      case 3: return <FileText className="h-4 w-4" />
      case 4: return <FileText className="h-4 w-4" />
      case 5: return <FileText className="h-4 w-4" />
      case 6: return <CheckCircle className="h-4 w-4" />
      default: return <Clock className="h-4 w-4" />
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            Flujo Completo de Liquidación de Nómina
          </DialogTitle>
          <DialogDescription>
            Proceso completo de liquidación de nómina con integración presupuestal y contable.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Configuración del proceso */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings className="h-4 w-4" />
                1. Configuración del Proceso
              </CardTitle>
              <CardDescription>
                Seleccione los pasos que desea ejecutar en el proceso de liquidación.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="validar_disponibilidad"
                    checked={configuracion.validar_disponibilidad}
                    onChange={(e) => setConfiguracion(prev => ({
                      ...prev,
                      validar_disponibilidad: e.target.checked
                    }))}
                    aria-label="Validar disponibilidad presupuestal"
                  />
                  <Label htmlFor="validar_disponibilidad">Validar disponibilidad presupuestal</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="generar_rp"
                    checked={configuracion.generar_rp}
                    onChange={(e) => setConfiguracion(prev => ({
                      ...prev,
                      generar_rp: e.target.checked
                    }))}
                    aria-label="Generar RP automáticamente"
                  />
                  <Label htmlFor="generar_rp">Generar RP automáticamente</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="generar_op"
                    checked={configuracion.generar_op}
                    onChange={(e) => setConfiguracion(prev => ({
                      ...prev,
                      generar_op: e.target.checked
                    }))}
                    aria-label="Generar OP automáticamente"
                  />
                  <Label htmlFor="generar_op">Generar OP automáticamente</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="generar_asiento"
                    checked={configuracion.generar_asiento}
                    onChange={(e) => setConfiguracion(prev => ({
                      ...prev,
                      generar_asiento: e.target.checked
                    }))}
                    aria-label="Generar asiento contable"
                  />
                  <Label htmlFor="generar_asiento">Generar asiento contable</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="conciliar_contabilidad"
                    checked={configuracion.conciliar_contabilidad}
                    onChange={(e) => setConfiguracion(prev => ({
                      ...prev,
                      conciliar_contabilidad: e.target.checked
                    }))}
                    aria-label="Conciliar con contabilidad"
                  />
                  <Label htmlFor="conciliar_contabilidad">Conciliar con contabilidad</Label>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Datos del período */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-4 w-4" />
                2. Período de Liquidación
              </CardTitle>
              <CardDescription>
                Información del período de nómina a liquidar.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <Label htmlFor="mes">Mes</Label>
                  <Select
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      periodo: {
                        ...prev.periodo,
                        mes: Number(value)
                      }
                    }))}
                    value={formData.periodo.mes.toString()}
                    aria-label="Seleccionar mes del período"
                  >
                    <SelectTrigger aria-label="Mes del período">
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
                    value={formData.periodo.año}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      periodo: {
                        ...prev.periodo,
                        año: Number(e.target.value)
                      }
                    }))}
                    placeholder="Año"
                    aria-label="Año del período"
                    min="2020"
                    max="2030"
                  />
                </div>

                <div>
                  <Label htmlFor="tipo_quincena">Tipo</Label>
                  <Select
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      periodo: {
                        ...prev.periodo,
                        tipo_quincena: value as 'PRIMERA' | 'SEGUNDA' | 'COMPLETA'
                      }
                    }))}
                    value={formData.periodo.tipo_quincena}
                    aria-label="Tipo de quincena"
                  >
                    <SelectTrigger aria-label="Tipo de quincena">
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposQuincena.map(tipo => (
                        <SelectItem key={tipo.value} value={tipo.value}>
                          {tipo.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Resumen de la liquidación */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4" />
                3. Resumen de la Liquidación
              </CardTitle>
              <CardDescription>
                Resumen de valores calculados para la liquidación de nómina.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <p className="text-sm text-gray-500">Total Empleados</p>
                  <p className="text-xl font-bold text-nomin-accent-copper">
                    {formData.resumen.total_empleados}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Devengado</p>
                  <p className="text-xl font-bold text-green-600">
                    {formatearMoneda(formData.resumen.total_devengado)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Descuentos</p>
                  <p className="text-xl font-bold text-red-600">
                    {formatearMoneda(formData.resumen.total_descuentos)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Neto</p>
                  <p className="text-xl font-bold text-nomin-accent-copper">
                    {formatearMoneda(formData.resumen.total_neto)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Prestaciones</p>
                  <p className="text-xl font-bold text-purple-600">
                    {formatearMoneda(formData.resumen.total_prestaciones)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Parafiscales</p>
                  <p className="text-xl font-bold text-orange-600">
                    {formatearMoneda(formData.resumen.total_parafiscales)}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Progreso del proceso */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-4 w-4" />
                4. Progreso del Proceso
              </CardTitle>
              <CardDescription>
                Estado actual del proceso de liquidación.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                {[1, 2, 3, 4, 5, 6].map((paso) => (
                  <div key={paso} className="flex items-center space-x-3">
                    <div className={`flex items-center justify-center w-8 h-8 rounded-full ${
                      obtenerEstadoPaso(paso) === 'completado' ? 'bg-green-100' : 
                      obtenerEstadoPaso(paso) === 'activo' ? 'bg-nomin-accent-copper/10' : 'bg-gray-100'
                    }`}>
                      {obtenerIconoPaso(paso)}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <p className="font-medium">
                          {paso === 1 && 'Iniciar liquidación'}
                          {paso === 2 && 'Validar disponibilidad presupuestal'}
                          {paso === 3 && 'Generar RP'}
                          {paso === 4 && 'Generar OP'}
                          {paso === 5 && 'Generar asiento contable'}
                          {paso === 6 && 'Conciliar con contabilidad'}
                        </p>
                        {(paso === 3 || paso === 4 || paso === 5 || paso === 6) && (
                          <Badge variant="outline" className="text-xs bg-blue-50 text-blue-700 border-blue-200">
                            Automático al aprobar
                          </Badge>
                        )}
                      </div>
                      {paso === pasoActual && (
                        <div className="mt-1">
                          <Button
                            type="button"
                            onClick={() => procesarPaso(paso)}
                            disabled={isSubmitting || paso > pasoActual}
                            className="text-xs"
                            aria-label={`Ejecutar paso ${paso}: ${
                              paso === 1 ? 'Iniciar liquidación' :
                              paso === 2 ? 'Validar disponibilidad presupuestal' :
                              paso === 3 ? 'Generar RP' :
                              paso === 4 ? 'Generar OP' :
                              paso === 5 ? 'Generar asiento contable' :
                              'Conciliar con contabilidad'
                            }`}
                          >
                            {isSubmitting ? 'Procesando...' : 'Ejecutar paso'}
                          </Button>
                        </div>
                      )}
                    </div>
                    {paso < pasoActual && (
                      <div className="flex items-center">
                        <Badge className="bg-green-100 text-green-800">
                          Completado
                        </Badge>
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* Barra de progreso general */}
              <div className="mt-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium">Proceso general</span>
                  <span className="text-sm text-gray-500">
                    {liquidacion ? `Estado: ${liquidacion.estado}` : 'No iniciado'}
                  </span>
                </div>
                <Progress value={liquidacion ? (pasoActual - 1) / 5 * 100 : 0} className="w-full" />
              </div>
            </CardContent>
          </Card>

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
              aria-label="Cerrar modal de liquidación de nómina"
            >
              Cerrar
            </Button>
            {!liquidacion && (
              <Button
                type="button"
                onClick={iniciarLiquidacion}
                disabled={isSubmitting}
                aria-label="Iniciar proceso de liquidación de nómina"
              >
                {isSubmitting ? 'Iniciando...' : 'Iniciar Liquidación'}
              </Button>
            )}
            {liquidacion && liquidacion.estado === 'EN_PROCESO' && (
              <Button
                type="button"
                onClick={() => procesarPaso(pasoActual)}
                disabled={isSubmitting}
                aria-label="Continuar con el siguiente paso del proceso"
              >
                {isSubmitting ? 'Procesando...' : 'Continuar Proceso'}
              </Button>
            )}
            {liquidacion && liquidacion.estado === 'COMPLETADO' && (
              <Button
                type="button"
                onClick={() => {
                  if (onSuccess) {
                    onSuccess(liquidacion)
                    setTimeout(() => {
                      onOpenChange(false)
                    }, 1500)
                  }
                }}
                className="bg-green-600 hover:bg-green-700"
                aria-label="Ver detalles de la liquidación completa"
              >
                Ver Liquidación Completa
              </Button>
            )}
          </DialogFooter>
        </div>
      </DialogContent>
    </Dialog>
  )
}