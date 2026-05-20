/**
 * Modal para el flujo completo de liquidación de nómina
 * 
 * Este componente permite:
 * - Gestionar el proceso completo de liquidación de nómina
 * - Validar disponibilidad presupuestal
 * - Generar RP y OP automáticamente
 * - Generar asiento contable
 * - Conciliar nómina con contabilidad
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
import { Progress } from '@/components/ui/progress'
import {
  Calculator,
  DollarSign,
  Users,
  FileText,
  CheckCircle,
  AlertTriangle,
  TrendingUp,
  Clock,
  Settings,
  Calendar
} from 'lucide-react'

import type { FlujoLiquidacionNomina, ResultadoIntegracion } from '../types/integration.types'
import type { RP } from '@/modules/presupuestal/registros/types/rp.types'
import type { AsientoContable } from '@/modules/contabilidad/types/asiento-contable.types'
import { 
  liquidacionNominaService,
  presupuestalIntegrationService,
  contabilidadIntegrationService
} from '../services/integrationService'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { getTodayISO } from '@/utils/dateUtils'

import { FlujoLiquidacionNominaModalView } from './FlujoLiquidacionNominaModalView'
import type { ConfiguracionType, FormDataType } from './FlujoLiquidacionNominaModalView'
import { logger } from '@/utils/logger'

interface FlujoLiquidacionNominaModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (liquidacion: FlujoLiquidacionNomina) => void
}

export const FlujoLiquidacionNominaModal: React.FC<FlujoLiquidacionNominaModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  const { vigenciaActual } = useVigenciaContext()
  // CRÍTICO: nunca usar año del sistema como fallback.
  const vigenciaAnio = vigenciaActual?.anio ?? 0

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [resultado, setResultado] = useState<ResultadoIntegracion | null>(null)
  const [liquidacion, setLiquidacion] = useState<FlujoLiquidacionNomina | null>(null)
  const [pasoActual, setPasoActual] = useState(1)
  const [configuracion, setConfiguracion] = useState({
    validar_disponibilidad: true,
    generar_rp: true,
    generar_op: true,
    generar_asiento: true,
    conciliar_contabilidad: true
  })
  
  // Interfaz para los empleados en el formulario de liquidación
  interface EmpleadoLiquidacion {
    id: number
    beneficiario_id: number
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

  const [formData, setFormData] = useState({
    periodo: {
      mes: new Date().getMonth() + 1,
      año: vigenciaAnio,
      tipo_quincena: 'COMPLETA' as 'PRIMERA' | 'SEGUNDA' | 'COMPLETA'
    },
    empleados: [] as EmpleadoLiquidacion[],
    resumen: {
      total_empleados: 0,
      total_devengado: 0,
      total_descuentos: 0,
      total_neto: 0,
      total_prestaciones: 0,
      total_parafiscales: 0
    }
  })

  // Resetear formulario cuando se cierra el modal
  useEffect(() => {
    if (!open) {
      setResultado(null)
      setLiquidacion(null)
      setPasoActual(1)
      setFormData({
        periodo: {
          mes: new Date().getMonth() + 1,
          año: vigenciaAnio,
          tipo_quincena: 'COMPLETA' as 'PRIMERA' | 'SEGUNDA' | 'COMPLETA'
        },
        empleados: [] as EmpleadoLiquidacion[],
        resumen: {
          total_empleados: 0,
          total_devengado: 0,
          total_descuentos: 0,
          total_neto: 0,
          total_prestaciones: 0,
          total_parafiscales: 0
        }
      })
    }
  }, [open])

  const iniciarLiquidacion = async () => {
    setIsSubmitting(true)
    setResultado(null)

    try {
      const resultadoInicio = await liquidacionNominaService.iniciarLiquidacion({
        periodo: formData.periodo,
        resumen: formData.resumen
      })
      
      setResultado(resultadoInicio)
      
      if (resultadoInicio.exito && resultadoInicio.datos) {
        setLiquidacion(resultadoInicio.datos as unknown as FlujoLiquidacionNomina)
        setPasoActual(2)
      }
    } catch (error) {
      logger.error('Error al iniciar liquidación de nómina:', error)
      setResultado({
        exito: false,
        mensaje: 'Error al procesar la solicitud. Intente nuevamente.'
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  const procesarPaso = async (paso: number) => {
    if (!liquidacion) return

    setIsSubmitting(true)
    setResultado(null)

    try {
      let resultadoPaso: ResultadoIntegracion

      switch (paso) {
        case 2: // Validar disponibilidad presupuestal
          if (configuracion.validar_disponibilidad) {
            resultadoPaso = await presupuestalIntegrationService.validarDisponibilidadNomina({
              vigencia_fiscal: vigenciaAnio,
              periodo_nomina: {
                mes: formData.periodo.mes,
                año: formData.periodo.año
              },
              valor_total_nomina: formData.resumen.total_neto,
              rubros_presupuestales: [],
              valida: true,
              mensaje: 'Validación preliminar'
            })
          } else {
            resultadoPaso = { exito: true, mensaje: 'Validación de disponibilidad omitida por configuración' }
          }
          break

        case 3: // Generar RP
          if (configuracion.generar_rp) {
            resultadoPaso = await presupuestalIntegrationService.generarRPNomina({
              vigencia_fiscal: vigenciaAnio,
              fecha_expedicion: getTodayISO(),
              tipo_pago_contraloria: 'TP1',
              fuente_financiacion: 'FF1',
              periodo_nomina: {
                mes: formData.periodo.mes,
                año: formData.periodo.año,
                tipo_quincena: formData.periodo.tipo_quincena === 'COMPLETA' ? undefined : formData.periodo.tipo_quincena
              },
              empleados: formData.empleados.map((emp: EmpleadoLiquidacion) => ({
                empleado_id: emp.id || 0,
                beneficiario_id: emp.beneficiario_id || 0,
                valor_devengado: emp.calculos?.total_devengado || 0,
                valor_descuentos: emp.calculos?.total_descuentos || 0,
                valor_neto: emp.calculos?.neto_pagar || 0
              })),
              total_devengado: formData.resumen.total_devengado,
              total_descuentos: formData.resumen.total_descuentos,
              total_neto: formData.resumen.total_neto,
              observaciones: `RP de nómina - ${formData.periodo.mes}/${formData.periodo.año}`,
              usuario_solicita: 'usuario_actual'
            })
          } else {
            resultadoPaso = { exito: true, mensaje: 'Generación de RP omitida por configuración' }
          }
          break

        case 4: // Generar OP
          if (configuracion.generar_op && liquidacion.documentos?.rp) {
            resultadoPaso = await presupuestalIntegrationService.generarOPNomina({
              rp_id: (liquidacion.documentos?.rp as RP)?.id || 0,
              periodo_nomina: {
                mes: formData.periodo.mes,
                año: formData.periodo.año,
                tipo_quincena: formData.periodo.tipo_quincena === 'COMPLETA' ? undefined : formData.periodo.tipo_quincena
              },
              concepto_obligacion: `Obligación de nómina - ${formData.periodo.mes}/${formData.periodo.año}`,
              valor_bruto: formData.resumen.total_neto,
              documentos_soporte: [{
                tipo: 'LIQUIDACION_NOMINA',
                numero: `LIQ_NOMINA_${formData.periodo.mes}_${formData.periodo.año}`,
                fecha: getTodayISO(),
                descripcion: 'Liquidación de nómina',
                valor: formData.resumen.total_neto
              }],
              observaciones: `OP de nómina - ${formData.periodo.mes}/${formData.periodo.año}`,
              lugar_pago: 'Banco'
            })
          } else {
            resultadoPaso = { exito: true, mensaje: 'Generación de OP omitida por configuración' }
          }
          break

        case 5: // Generar asiento contable
          if (configuracion.generar_asiento) {
            resultadoPaso = await contabilidadIntegrationService.generarAsientoNomina({
              periodo_contable: `${formData.periodo.año}-${formData.periodo.mes.toString().padStart(2, '0')}`,
              fecha_asiento: getTodayISO(),
              descripcion: `Asiento contable de nómina - ${formData.periodo.mes}/${formData.periodo.año}`,
              origen: {
                tipo: 'LIQUIDACION_NOMINA',
                documento_referencia: `LIQ_NOMINA_${formData.periodo.mes}_${formData.periodo.año}`,
                periodo_nomina: formData.periodo
              },
              detalles: [
                // Débito - Nómina
                {
                  cuenta_contable: '5105', // Nómina por pagar
                  nombre_cuenta: 'Nómina por pagar',
                  descripcion: 'Total nómina a pagar',
                  valor_debito: formData.resumen.total_neto,
                  valor_credito: 0
                },
                // Crédito - Banco
                {
                  cuenta_contable: '1110', // Banco
                  nombre_cuenta: 'Banco',
                  descripcion: 'Banco para pago de nómina',
                  valor_debito: 0,
                  valor_credito: formData.resumen.total_neto
                }
              ],
              total_debito: formData.resumen.total_neto,
              total_credito: formData.resumen.total_neto,
              usuario_genera: 'usuario_actual',
              empresa: 'empresa_actual'
            })
          } else {
            resultadoPaso = { exito: true, mensaje: 'Generación de asiento contable omitida por configuración' }
          }
          break

        case 6: // Conciliar nómina con contabilidad
          if (configuracion.conciliar_contabilidad && liquidacion.documentos?.asiento_contable) {
            resultadoPaso = await contabilidadIntegrationService.conciliarNominaContable({
              periodo: {
                mes: formData.periodo.mes,
                año: formData.periodo.año
              },
              total_nomina: formData.resumen.total_neto,
              total_devengado: formData.resumen.total_devengado,
              total_descuentos: formData.resumen.total_descuentos,
              total_prestaciones: formData.resumen.total_prestaciones,
              asientos_generados: [{
                asiento_id: (liquidacion.documentos?.asiento_contable as AsientoContable)?.id || '',
                numero_asiento: (liquidacion.documentos?.asiento_contable as AsientoContable)?.numero || '',
                fecha: (liquidacion.documentos?.asiento_contable as AsientoContable)?.fecha || getTodayISO(),
                total_debito: (liquidacion.documentos?.asiento_contable as AsientoContable)?.total_debito || 0,
                total_credito: (liquidacion.documentos?.asiento_contable as AsientoContable)?.total_credito || 0,
                estado: (liquidacion.documentos?.asiento_contable as AsientoContable)?.estado || 'GENERADO'
              }],
              diferencia_devengado: 0,
              diferencia_descuentos: 0,
              diferencia_total: 0,
              conciliada: true,
              observaciones: 'Conciliación automática de nómina',
              usuario_concilia: 'usuario_actual',
              fecha_conciliacion: getTodayISO()
            })
          } else {
            resultadoPaso = { exito: true, mensaje: 'Conciliación omitida por configuración' }
          }
          break

        default:
          resultadoPaso = { exito: false, mensaje: 'Paso no válido' }
      }

      setResultado(resultadoPaso)
      
      if (resultadoPaso.exito) {
        // Actualizar el estado de la liquidación
        const liquidacionActualizada = {
          ...liquidacion,
          estado: pasoActual === 6 ? 'COMPLETADO' : 'EN_PROCESO',
          documentos: {
            ...liquidacion.documentos,
            ...(paso === 3 && { rp: resultadoPaso.datos }),
            ...(paso === 4 && { op: resultadoPaso.datos }),
            ...(paso === 5 && { asiento_contable: resultadoPaso.datos })
          }
        }
        
        setLiquidacion(liquidacionActualizada as FlujoLiquidacionNomina)
        
        if (paso < 6) {
          setPasoActual(paso + 1)
        } else {
          // Liquidación completada
          if (onSuccess) {
            onSuccess(liquidacionActualizada as FlujoLiquidacionNomina)
            setTimeout(() => {
              onOpenChange(false)
            }, 1500)
          }
        }
      }
    } catch (error) {
      logger.error(`Error al procesar paso ${paso}:`, error)
      setResultado({
        exito: false,
        mensaje: `Error al procesar paso ${paso}. Intente nuevamente.`
      })
    } finally {
      setIsSubmitting(false)
    }
  }


  return (
    <FlujoLiquidacionNominaModalView
      open={open}
      onOpenChange={onOpenChange}
      configuracion={configuracion}
      setConfiguracion={setConfiguracion}
      formData={formData as FormDataType}
      setFormData={setFormData as React.Dispatch<React.SetStateAction<FormDataType>>}
      liquidacion={liquidacion}
      resultado={resultado}
      pasoActual={pasoActual}
      isSubmitting={isSubmitting}
      onIniciarLiquidacion={iniciarLiquidacion}
      onProcesarPaso={procesarPaso}
    />
  )
}
