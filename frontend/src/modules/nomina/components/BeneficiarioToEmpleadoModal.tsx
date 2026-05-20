/**
 * Modal para convertir un beneficiario existente en empleado
 * 
 * Este componente permite:
 * - Seleccionar un beneficiario existente
 * - Completar los datos específicos de nómina
 * - Crear el empleado con sincronización automática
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
import { User, Building2, Calendar, CreditCard, Shield, CheckCircle, AlertCircle } from 'lucide-react'

import { SelectorBeneficiario } from '@/modules/beneficiarios'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { BeneficiarioToEmpleadoData } from '../types/integration.types'
import { integrationService } from '../services/integrationService'
import { logger } from '@/utils/logger'

interface BeneficiarioToEmpleadoModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (empleadoCreado: unknown) => void
}

// Validación simple para el formulario
const validateForm = (data: Omit<BeneficiarioToEmpleadoData, 'beneficiario'>): Record<string, string> => {
  const errors: Record<string, string> = {}
  
  // Datos contractuales
  if (!data.tipo_contrato) errors.tipo_contrato = 'El tipo de contrato es requerido'
  if (!data.categoria) errors.categoria = 'La categoría es requerida'
  if (!data.salario_basico || data.salario_basico <= 0) errors.salario_basico = 'El salario básico es requerido y debe ser mayor a 0'
  if (!data.fecha_ingreso) errors.fecha_ingreso = 'La fecha de ingreso es requerida'
  if (!data.tipo_jornada) errors.tipo_jornada = 'El tipo de jornada es requerido'
  
  // Datos bancarios
  if (!data.tipo_cuenta) errors.tipo_cuenta = 'El tipo de cuenta es requerido'
  if (!data.numero_cuenta) errors.numero_cuenta = 'El número de cuenta es requerido'
  if (!data.banco) errors.banco = 'El banco es requerido'
  
  // Seguridad social
  if (!data.eps) errors.eps = 'La EPS es requerida'
  if (!data.fondo_pension) errors.fondo_pension = 'El fondo de pensiones es requerido'
  if (!data.fondo_cesantias) errors.fondo_cesantias = 'El fondo de cesantías es requerido'
  if (!data.arl) errors.arl = 'La ARL es requerida'
  if (!data.caja_compensacion) errors.caja_compensacion = 'La caja de compensación es requerida'
  
  return errors
}

export const BeneficiarioToEmpleadoModal: React.FC<BeneficiarioToEmpleadoModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  const [beneficiarioSeleccionado, setBeneficiarioSeleccionado] = useState<Beneficiario | null>(null)

  const [formData, setFormData] = useState<Omit<BeneficiarioToEmpleadoData, 'beneficiario'>>({
    tipo_contrato: '',
    categoria: '',
    salario_basico: 0,
    fecha_ingreso: '',
    tipo_jornada: '',
    tipo_cuenta: '',
    numero_cuenta: '',
    banco: '',
    eps: '',
    fondo_pension: '',
    fondo_cesantias: '',
    arl: '',
    caja_compensacion: ''
  })
  
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  // Resetear formulario cuando se cierra el modal
  useEffect(() => {
    if (!open) {
      setFormData({
        tipo_contrato: '',
        categoria: '',
        salario_basico: 0,
        fecha_ingreso: '',
        tipo_jornada: '',
        tipo_cuenta: '',
        numero_cuenta: '',
        banco: '',
        eps: '',
        fondo_pension: '',
        fondo_cesantias: '',
        arl: '',
        caja_compensacion: ''
      })
      setBeneficiarioSeleccionado(null)
      setResultado(null)
      setFormErrors({})
    }
  }, [open])

  // Cuando se selecciona un beneficiario, pre-llenar algunos campos si es posible
  useEffect(() => {
    if (beneficiarioSeleccionado) {
      // Aquí podríamos pre-llenar algunos campos basados en el tipo de beneficiario
      // Por ejemplo, si es EMPLEADO, podríamos usar valores por defecto
      if (beneficiarioSeleccionado.tipo_beneficiario === 'EMPLEADO') {
        setFormData(prev => ({
          ...prev,
          categoria: 'ADMINISTRATIVO',
          tipo_jornada: 'COMPLETA'
        }))
      }
    }
  }, [beneficiarioSeleccionado])

  const onSubmit = async () => {
    // Validar formulario
    const errors = validateForm(formData)
    if (Object.keys(errors).length > 0) {
      setFormErrors(errors)
      return
    }

    if (!beneficiarioSeleccionado) {
      setResultado({
        exito: false,
        mensaje: 'Debe seleccionar un beneficiario'
      })
      return
    }

    setIsSubmitting(true)
    setResultado(null)

    try {
      const datosCompletos: BeneficiarioToEmpleadoData = {
        ...formData,
        beneficiario: beneficiarioSeleccionado
      }

      const resultado = await integrationService.convertirBeneficiarioAEmpleado(datosCompletos)
      
      setResultado({
        exito: resultado.exito,
        mensaje: resultado.mensaje
      })

      if (resultado.exito && onSuccess) {
        onSuccess(resultado.datos)
        setTimeout(() => {
          onOpenChange(false)
        }, 1500)
      }
    } catch (error) {
      logger.error('Error al convertir beneficiario a empleado:', error)
      setResultado({
        exito: false,
        mensaje: 'Error al procesar la solicitud. Intente nuevamente.'
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <User className="h-5 w-5" />
            Convertir Beneficiario en Empleado
          </DialogTitle>
          <DialogDescription>
            Seleccione un beneficiario existente y complete los datos específicos de nómina para crear el empleado.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Selección de Beneficiario */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-4 w-4" />
                1. Seleccionar Beneficiario
              </CardTitle>
              <CardDescription>
                Busque y seleccione el beneficiario que desea convertir en empleado.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <SelectorBeneficiario
                value={beneficiarioSeleccionado}
                onChange={setBeneficiarioSeleccionado}
                label="Beneficiario a convertir"
                placeholder="Buscar beneficiario..."
                soloResponsables={false}
                tiposBeneficiario={['EMPLEADO']}
                required={true}
              />

              {beneficiarioSeleccionado && (
                <div className="mt-4 p-3 bg-gray-50 rounded-md">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium">{beneficiarioSeleccionado.nombre_completo}</p>
                      <p className="text-sm text-gray-500">{beneficiarioSeleccionado.numero_identificacion}</p>
                      <p className="text-sm text-gray-500">{beneficiarioSeleccionado.email}</p>
                    </div>
                    <Badge variant="outline">
                      {beneficiarioSeleccionado.tipo_beneficiario}
                    </Badge>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Datos Contractuales */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-4 w-4" />
                2. Datos Contractuales
              </CardTitle>
              <CardDescription>
                Información específica del contrato laboral.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="tipo_contrato">Tipo de Contrato</Label>
                  <Select onValueChange={(value) => setFormData(prev => ({ ...prev, tipo_contrato: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposContrato.map(tipo => (
                        <SelectItem key={tipo.value} value={tipo.value}>
                          {tipo.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {formErrors.tipo_contrato && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.tipo_contrato}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="categoria">Categoría</Label>
                  <Select onValueChange={(value) => setFormData(prev => ({ ...prev, categoria: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {categorias.map(cat => (
                        <SelectItem key={cat.value} value={cat.value}>
                          {cat.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {formErrors.categoria && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.categoria}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="salario_basico">Salario Básico</Label>
                  <Input
                    type="number"
                    id="salario_basico"
                    value={formData.salario_basico}
                    onChange={(e) => setFormData(prev => ({ ...prev, salario_basico: Number(e.target.value) }))}
                    placeholder="0"
                  />
                  {formErrors.salario_basico && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.salario_basico}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="tipo_jornada">Tipo de Jornada</Label>
                  <Select onValueChange={(value) => setFormData(prev => ({ ...prev, tipo_jornada: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposJornada.map(tipo => (
                        <SelectItem key={tipo.value} value={tipo.value}>
                          {tipo.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {formErrors.tipo_jornada && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.tipo_jornada}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="fecha_ingreso">Fecha de Ingreso</Label>
                  <Input
                    type="date"
                    id="fecha_ingreso"
                    value={formData.fecha_ingreso}
                    onChange={(e) => setFormData(prev => ({ ...prev, fecha_ingreso: e.target.value }))}
                  />
                  {formErrors.fecha_ingreso && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.fecha_ingreso}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="fecha_terminacion">Fecha de Terminación (opcional)</Label>
                  <Input
                    type="date"
                    id="fecha_terminacion"
                    value={formData.fecha_terminacion || ''}
                    onChange={(e) => setFormData(prev => ({ ...prev, fecha_terminacion: e.target.value }))}
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Datos Bancarios */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-4 w-4" />
                3. Datos Bancarios
              </CardTitle>
              <CardDescription>
                Información para el pago de nómina.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <Label htmlFor="tipo_cuenta">Tipo de Cuenta</Label>
                  <Select onValueChange={(value) => setFormData(prev => ({ ...prev, tipo_cuenta: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposCuenta.map(tipo => (
                        <SelectItem key={tipo.value} value={tipo.value}>
                          {tipo.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {formErrors.tipo_cuenta && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.tipo_cuenta}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cuenta">Número de Cuenta</Label>
                  <Input
                    id="numero_cuenta"
                    value={formData.numero_cuenta}
                    onChange={(e) => setFormData(prev => ({ ...prev, numero_cuenta: e.target.value }))}
                    placeholder="Número de cuenta"
                  />
                  {formErrors.numero_cuenta && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.numero_cuenta}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="banco">Banco</Label>
                  <Select
                    value={formData.banco}
                    onValueChange={(value) => setFormData(prev => ({ ...prev, banco: value }))}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione el banco" />
                    </SelectTrigger>
                    <SelectContent className="max-h-[300px]">
                      {BANCOS_COLOMBIA.map((banco) => (
                        <SelectItem key={banco} value={banco}>
                          {banco}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {formErrors.banco && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.banco}</p>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Seguridad Social */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="h-4 w-4" />
                4. Seguridad Social
              </CardTitle>
              <CardDescription>
                Información de afiliación a seguridad social.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="eps">EPS</Label>
                  <Input
                    id="eps"
                    value={formData.eps}
                    onChange={(e) => setFormData(prev => ({ ...prev, eps: e.target.value }))}
                    placeholder="Nombre de la EPS"
                  />
                  {formErrors.eps && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.eps}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="fondo_pension">Fondo de Pensiones</Label>
                  <Input
                    id="fondo_pension"
                    value={formData.fondo_pension}
                    onChange={(e) => setFormData(prev => ({ ...prev, fondo_pension: e.target.value }))}
                    placeholder="Nombre del fondo de pensiones"
                  />
                  {formErrors.fondo_pension && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.fondo_pension}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="fondo_cesantias">Fondo de Cesantías</Label>
                  <Input
                    id="fondo_cesantias"
                    value={formData.fondo_cesantias}
                    onChange={(e) => setFormData(prev => ({ ...prev, fondo_cesantias: e.target.value }))}
                    placeholder="Nombre del fondo de cesantías"
                  />
                  {formErrors.fondo_cesantias && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.fondo_cesantias}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="arl">ARL</Label>
                  <Input
                    id="arl"
                    value={formData.arl}
                    onChange={(e) => setFormData(prev => ({ ...prev, arl: e.target.value }))}
                    placeholder="Nombre de la ARL"
                  />
                  {formErrors.arl && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.arl}</p>
                  )}
                </div>

                <div className="col-span-2">
                  <Label htmlFor="caja_compensacion">Caja de Compensación</Label>
                  <Input
                    id="caja_compensacion"
                    value={formData.caja_compensacion}
                    onChange={(e) => setFormData(prev => ({ ...prev, caja_compensacion: e.target.value }))}
                    placeholder="Nombre de la caja de compensación"
                  />
                  {formErrors.caja_compensacion && (
                    <p className="text-sm text-red-500 mt-1">{formErrors.caja_compensacion}</p>
                  )}
                </div>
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
                  <AlertCircle className="h-4 w-4 text-red-600" />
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
              Cancelar
            </Button>
            <Button
              type="button"
              onClick={onSubmit}
              disabled={!beneficiarioSeleccionado || isSubmitting}
            >
              {isSubmitting ? 'Procesando...' : 'Convertir a Empleado'}
            </Button>
          </DialogFooter>
        </div>
      </DialogContent>
    </Dialog>
  )
}