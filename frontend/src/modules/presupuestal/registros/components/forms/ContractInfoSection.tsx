/**
 * Sección de información contractual detallada
 * Incluye tipo de contrato, modalidad de selección, objeto y plazos
 */

import React from 'react'
import type { Control, UseFormSetValue, UseFormRegister, UseFormWatch } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Controller } from 'react-hook-form'
import { CheckCircle } from 'lucide-react'
import type { CrearRPData } from '../../types/rp.types'
import { DateUtils } from '../../utils/rpUtils'
import { TipoContrato, TIPO_CONTRATO_LABELS, MODALIDAD_SELECCION_LABELS, TIPO_PAGO_CONTRALORIA_LABELS, FUENTE_FINANCIACION_LABELS, MODALIDAD_TIPOS_CONTRATO_MAP } from '../../types/rp.types'
import type { CDPDisponible } from '../../services/rpService'
import { logger } from '@/utils/logger'

interface CDPSeleccionadoWrapper {
  cdp: CDPDisponible
  valor_disponible?: number
}

interface ContractInfoSectionProps {
  control: Control<CrearRPData>
  register: UseFormRegister<CrearRPData>
  watch: UseFormWatch<CrearRPData>
  setValue: UseFormSetValue<CrearRPData>
  cdpSeleccionado?: CDPSeleccionadoWrapper | null
}

export const ContractInfoSection: React.FC<ContractInfoSectionProps> = ({
  control,
  register,
  watch,
  setValue,
  cdpSeleccionado
}) => {
  // Obtener el valor actual del tipo de pago
  const tipoPagoContraloria = watch('tipo_pago_contraloria')
  
  // Función para determinar si es un proceso contractual (no TP*)
  const esProcesoContractual = (tipoPago: string): boolean => {
    return Boolean(tipoPago && !tipoPago.startsWith('TP'))
  }

  // Función para determinar si el tipo de operación del CDP es contractual
  const esOperacionContractual = (tipoOperacion: string): boolean => {
    return Boolean(tipoOperacion && tipoOperacion.startsWith('C'))
  }

  // Mapear tipo de operación del CDP a tipo de contrato
  const mapearTipoOperacionAContrato = (tipoOperacion: string): TipoContrato | undefined => {
    const mapeo: Record<string, TipoContrato> = {
      'C1': TipoContrato.PRESTACION_SERVICIOS,
      'C2': TipoContrato.CONSULTORIA,
      'C3': TipoContrato.PRESTACION_SERVICIOS, // Mantenimiento -> Prestación de Servicios
      'C4': TipoContrato.OBRA_PUBLICA,
      'C5': TipoContrato.SUMINISTRO,
      'C6': TipoContrato.CONCESION,
      'C7': TipoContrato.COMODATO,
      'C8': TipoContrato.ARRENDAMIENTO,
      'C9': TipoContrato.PRESTACION_SERVICIOS, // Seguros -> Prestación de Servicios
      'C10': TipoContrato.INTERADMINISTRATIVO,
      'C11': TipoContrato.EMPRESTITO,
      'C12': TipoContrato.PRESTACION_SERVICIOS // Otros -> Prestación de Servicios por defecto
    }
    return mapeo[tipoOperacion]
  }

  // useEffect para calcular plazo_ejecucion y duracion_meses desde las fechas ingresadas
  React.useEffect(() => {
    const fechaInicio = watch('fecha_inicio_contrato')
    const fechaFin = watch('fecha_fin_contrato')
    
    if (fechaInicio && fechaFin) {
      try {
        // Calcular días de diferencia
        const diasDiferencia = DateUtils.calcularDiasEntreFechas(fechaInicio, fechaFin)
        
        if (diasDiferencia > 0) {
          // Asignar plazo de ejecución en días
          setValue('plazo_ejecucion', diasDiferencia)
          
          // Calcular duración en meses (redondeado)
          const mesesDiferencia = DateUtils.calcularMesesEntreFechas(fechaInicio, fechaFin)
          setValue('duracion_meses', mesesDiferencia)
        }
      } catch (error) {
        logger.error('Error calculando plazo y duración:', error)
      }
    }
  }, [watch('fecha_inicio_contrato'), watch('fecha_fin_contrato'), setValue, watch])

  // useEffect para validar y resetear tipo_contrato cuando cambia modalidad_seleccion
  React.useEffect(() => {
    const modalidadSeleccionada = watch('modalidad_seleccion')
    const tipoContratoActual = watch('tipo_contrato')
    
    // Si hay una modalidad seleccionada y un tipo de contrato actual
    if (modalidadSeleccionada && tipoContratoActual) {
      // Obtener los tipos aplicables para la modalidad
      const tiposAplicables = MODALIDAD_TIPOS_CONTRATO_MAP[modalidadSeleccionada as keyof typeof MODALIDAD_TIPOS_CONTRATO_MAP] || []
      
      // Si el tipo de contrato actual NO está en la lista de aplicables, resetearlo
      if (!tiposAplicables.includes(tipoContratoActual as TipoContrato)) {
        setValue('tipo_contrato', '' as any)
      }
    }
  }, [watch('modalidad_seleccion'), watch, setValue])

  // useEffect para autocompletar información basada en el CDP
  React.useEffect(() => {    
    if (cdpSeleccionado?.cdp) {
      // Pequeño delay para asegurar que el formulario esté listo
      const timeout = setTimeout(() => {
        const cdpData = cdpSeleccionado.cdp
        
        // Mapear tipo de operación del CDP a tipo de pago Contraloría
        if (cdpData.tipo_operacion) {
          setValue('tipo_pago_contraloria', cdpData.tipo_operacion as CrearRPData['tipo_pago_contraloria'])
          
          // Si es contractual, mapear también el tipo de contrato
          const esContractual = esOperacionContractual(cdpData.tipo_operacion)
          if (esContractual) {
            const tipoContrato = mapearTipoOperacionAContrato(cdpData.tipo_operacion)
            if (tipoContrato) {
              setValue('tipo_contrato', tipoContrato)
            }
          }
        }

        // Mapear fuente de financiación del CDP
        if (cdpData.fuente_financiacion) {
          setValue('fuente_financiacion', cdpData.fuente_financiacion as CrearRPData['fuente_financiacion'])
        }

        // Autocompletar objeto contractual desde el CDP
        if (cdpData.objeto_gasto) {
          const objetoEnMayusculas = cdpData.objeto_gasto.toUpperCase()
          setValue('objeto_contractual', objetoEnMayusculas, { shouldValidate: true })
        }
      }, 100)

      return () => clearTimeout(timeout)
    }
  }, [cdpSeleccionado, setValue])
  return (
    <Card className="bg-pres-bg-card border-pres-border transition-colors">
      <CardHeader>
        <CardTitle className="text-sm font-medium flex items-center gap-2 text-pres-text">
          <CheckCircle className="h-4 w-4" />
          4. Información del Contrato
        </CardTitle>
        <p className="text-xs text-pres-text-secondary mt-1">
          Información según normativa colombiana (Ley 80/1993 y Ley 1150/2007)
        </p>
      </CardHeader>
      <CardContent className="space-y-4">

        {/* Información heredada del CDP y Clasificación Oficial */}
        {cdpSeleccionado?.cdp && (
          <div className="p-4 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800/50 rounded-md transition-colors">
            <p className="text-sm font-medium text-blue-800 dark:text-blue-300 mb-3">
              📋 Información Heredada del CDP - Clasificación Oficial Contraloría
            </p>
            
            {/* Información de clasificación */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <span className="font-medium text-xs">Es Contractual:</span>
                <br />
                <span className={`font-medium text-xs ${tipoPagoContraloria && esProcesoContractual(tipoPagoContraloria) ? 'text-green-700 dark:text-green-400' : 'text-orange-700 dark:text-orange-400'}`}>
                  {tipoPagoContraloria ? (esProcesoContractual(tipoPagoContraloria) ? 'Sí (C1-C12)' : 'No (TP1-TP5)') : 'Seleccione tipo de pago'}
                </span>
              </div>
              {tipoPagoContraloria && esProcesoContractual(tipoPagoContraloria) && (
                <div>
                  <span className="font-medium text-xs">Tipo Contrato:</span>
                  <br />
                  <span className="text-green-700 dark:text-green-400 text-xs">
                    {cdpSeleccionado.cdp.tipo_operacion ? 
                      TIPO_CONTRATO_LABELS[mapearTipoOperacionAContrato(cdpSeleccionado.cdp.tipo_operacion) || TipoContrato.PRESTACION_SERVICIOS] :
                      'Definir según tipo de pago'
                    }
                  </span>
                </div>
              )}
            </div>

            {/* Campos de formulario integrados */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-3 bg-white dark:bg-pres-bg-card rounded border border-blue-200 dark:border-blue-800/50 transition-colors">
              <div>
                <Label htmlFor="tipo_pago_contraloria">Tipo de Pago *</Label>
                <Controller
                  name="tipo_pago_contraloria"
                  control={control}
                  render={({ field }) => (
                    <Select value={field.value} onValueChange={field.onChange}>
                      <SelectTrigger className="mt-1">
                        <SelectValue placeholder="Seleccione código tipo pago" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.entries(TIPO_PAGO_CONTRALORIA_LABELS).map(([key, label]) => (
                          <SelectItem key={key} value={key}>
                            {label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />
                <div className="text-xs text-pres-text-muted mt-1">
                  Código oficial para reporte a SIA OBSERVA
                </div>
              </div>

              <div>
                <Label htmlFor="fuente_financiacion">Fuente de Financiación *</Label>
                <Controller
                  name="fuente_financiacion"
                  control={control}
                  render={({ field }) => (
                    <Select value={field.value} onValueChange={field.onChange}>
                      <SelectTrigger className="mt-1">
                        <SelectValue placeholder="Seleccione fuente financiación" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.entries(FUENTE_FINANCIACION_LABELS).map(([key, label]) => (
                          <SelectItem key={key} value={key}>
                            {label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />
                <div className="text-xs text-pres-text-muted mt-1">
                  Origen de los recursos según Contraloría
                </div>
              </div>
            </div>


          </div>
        )}

        {/* Campos contractuales - Solo visibles para procesos contractuales (C1-C12) */}
        {esProcesoContractual(tipoPagoContraloria) ? (
          <div className="space-y-4 p-4 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800/50 rounded-md transition-colors">
            <p className="text-sm font-medium text-blue-800 dark:text-blue-300 mb-3">
              📋 Información del Proceso de Contratación (Según SIA OBSERVA)
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <Label htmlFor="modalidad_seleccion">Modalidad de Selección *</Label>
            <Controller
              name="modalidad_seleccion"
              control={control}
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Seleccione modalidad" />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(MODALIDAD_SELECCION_LABELS).map(([key, label]) => (
                      <SelectItem key={key} value={key}>
                        {label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            />
            <div className="text-xs text-pres-text-muted mt-1">
              Según Ley 1150/2007 y SIA OBSERVA
            </div>
          </div>

          <div>
            <Label htmlFor="tipo_contrato">Tipo de Contrato *</Label>
            <Controller
              name="tipo_contrato"
              control={control}
              render={({ field }) => {
                const modalidadSeleccionada = watch('modalidad_seleccion');
                
                // Obtener tipos de contrato aplicables según la modalidad seleccionada
                const tiposAplicables = modalidadSeleccionada 
                  ? MODALIDAD_TIPOS_CONTRATO_MAP[modalidadSeleccionada as keyof typeof MODALIDAD_TIPOS_CONTRATO_MAP] || []
                  : [];
                
                // Filtrar las etiquetas para mostrar solo los tipos aplicables
                const tiposDisponibles = modalidadSeleccionada
                  ? Object.entries(TIPO_CONTRATO_LABELS).filter(([key]) => 
                      tiposAplicables.includes(key as TipoContrato)
                    )
                  : Object.entries(TIPO_CONTRATO_LABELS);
                
                return (
                  <Select 
                    value={field.value} 
                    onValueChange={field.onChange}
                    disabled={!modalidadSeleccionada}
                  >
                    <SelectTrigger className="mt-1">
                      <SelectValue placeholder={
                        modalidadSeleccionada 
                          ? "Seleccione tipo de contrato"
                          : "Primero seleccione una modalidad"
                      } />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposDisponibles.length > 0 ? (
                        tiposDisponibles.map(([key, label]) => (
                          <SelectItem key={key} value={key}>
                            {label}
                          </SelectItem>
                        ))
                      ) : (
                        <SelectItem value="no-options" disabled>
                          No hay tipos disponibles para esta modalidad
                        </SelectItem>
                      )}
                    </SelectContent>
                  </Select>
                );
              }}
            />
            <div className="text-xs text-pres-text-muted mt-1">
              {watch('modalidad_seleccion') 
                ? "Tipos aplicables según la modalidad seleccionada"
                : "Según Ley 80/1993 - Seleccione primero una modalidad"
              }
            </div>
          </div>

          {/* Procedimiento/Causal según modalidad */}
          <div className="md:col-span-2">
            <Label htmlFor="procedimiento_causal">Procedimiento/Causal</Label>
            <Controller
              name="modalidad_seleccion"
              control={control}
              render={({ field }) => {
                const modalidadSeleccionada = field.value;
                
                // Procedimientos básicos según modalidad (versión inicial)
                const procedimientosPorModalidad: Record<string, { value: string; label: string }[]> = {
                  'CONTRATACION_DIRECTA': [
                    { value: 'PRESTACION_SERVICIOS_PROFESIONALES', label: 'Prestación de Servicios Profesionales y Apoyo' },
                    { value: 'CONTRATOS_INTERADMINISTRATIVOS', label: 'Contratos Interadministrativos' },
                    { value: 'CONVENIOS_COOPERACION', label: 'Convenios de Cooperación Interinstitucional' },
                    { value: 'URGENCIA_MANIFIESTA', label: 'Urgencia Manifiesta' },
                    { value: 'OTROS', label: 'Otras formas de Contratación Directa' }
                  ],
                  'LICITACION_PUBLICA': [
                    { value: 'LICITACION_PUBLICA', label: 'Licitación Pública' },
                    { value: 'SUBASTA_INVERSA', label: 'Subasta Inversa - Licitación Pública' }
                  ],
                  'SELECCION_ABREVIADA': [
                    { value: 'MENOR_CUANTIA', label: 'Contratación de Menor Cuantía' },
                    { value: 'SERVICIOS_SALUD', label: 'Prestación de Servicios de Salud' },
                    { value: 'OTROS_SA', label: 'Otros procedimientos de Selección Abreviada' }
                  ],
                  'MINIMA_CUANTIA': [
                    { value: 'MINIMA_CUANTIA', label: 'Mínima Cuantía' }
                  ],
                  'CONCURSO_MERITOS': [
                    { value: 'CONCURSO_MERITOS', label: 'Concurso de Méritos' }
                  ],
                  'OTRA_MODALIDAD': [
                    { value: 'OTRA_MODALIDAD', label: 'Otra Modalidad' }
                  ]
                };

                const procedimientosDisponibles = modalidadSeleccionada 
                  ? procedimientosPorModalidad[modalidadSeleccionada] || []
                  : [];

                return (
                  <Select 
                    disabled={!modalidadSeleccionada} 
                    value={modalidadSeleccionada ? undefined : ''}
                    onValueChange={() => {}}
                  >
                    <SelectTrigger className="mt-1">
                      <SelectValue placeholder={
                        modalidadSeleccionada 
                          ? "Seleccione el procedimiento específico"
                          : "Primero seleccione una modalidad de selección"
                      } />
                    </SelectTrigger>
                    <SelectContent>
                      {procedimientosDisponibles.map((procedimiento) => (
                        <SelectItem key={procedimiento.value} value={procedimiento.value}>
                          {procedimiento.label}
                        </SelectItem>
                      ))}
                      {procedimientosDisponibles.length === 0 && modalidadSeleccionada && (
                        <SelectItem value="EN_DESARROLLO" disabled>
                          Procedimientos en desarrollo para esta modalidad
                        </SelectItem>
                      )}
                    </SelectContent>
                  </Select>
                );
              }}
            />
            <div className="text-xs text-pres-text-muted mt-1">
              {tipoPagoContraloria && esProcesoContractual(tipoPagoContraloria) 
                ? "Causal específica según modalidad seleccionada"
                : "Disponible solo para procesos contractuales (C1-C12)"
              }
            </div>
          </div>
          
          <div>
            <Label htmlFor="numero_contrato">Número de Contrato</Label>
            <Input
              id="numero_contrato"
              {...register('numero_contrato')}
              className="mt-1"
              placeholder="Ej: CT-001-2025"
            />
          </div>
          
          <div>
            <Label htmlFor="fecha_contrato">Fecha del Contrato</Label>
            <Input
              id="fecha_contrato"
              type="date"
              {...register('fecha_contrato')}
              className="mt-1"
              title="Las fechas se mostrarán en formato dd-MM-yyyy"
            />
            <div className="text-xs text-pres-text-muted mt-1">
              📅 Formato de visualización: dd-MM-yyyy
            </div>
          </div>
          
          <div>
            <Label htmlFor="fecha_inicio_contrato">Fecha de Inicio del Contrato *</Label>
            <Input
              id="fecha_inicio_contrato"
              type="date"
              {...register('fecha_inicio_contrato')}
              className="mt-1"
              title="Ingrese la fecha de inicio del contrato"
            />
            <div className="text-xs text-pres-text-muted mt-1">
              📅 Fecha en que inicia la ejecución del contrato
            </div>
          </div>
          
          <div>
            <Label htmlFor="fecha_fin_contrato">Fecha de Fin del Contrato *</Label>
            <Input
              id="fecha_fin_contrato"
              type="date"
              {...register('fecha_fin_contrato')}
              className="mt-1"
              title="Ingrese la fecha de finalización del contrato"
            />
            <div className="text-xs text-pres-text-muted mt-1">
              📅 Fecha en que finaliza la ejecución del contrato
            </div>
          </div>
          
          <div>
            <Label htmlFor="plazo_ejecucion">Plazo de Ejecución (días)</Label>
            <Input
              id="plazo_ejecucion"
              type="number"
              {...register('plazo_ejecucion', { valueAsNumber: true })}
              className="mt-1 bg-pres-bg-inset transition-colors"
              readOnly
              title="Se calcula automáticamente desde las fechas de inicio y fin"
            />
            <div className="text-xs text-pres-text-muted mt-1">
              🔄 Se calcula automáticamente
            </div>
          </div>
          
          <div>
            <Label htmlFor="duracion_meses">Duración (meses)</Label>
            <Input
              id="duracion_meses"
              type="number"
              {...register('duracion_meses', { valueAsNumber: true })}
              className="mt-1 bg-pres-bg-inset transition-colors"
              readOnly
              title="Se calcula automáticamente desde las fechas de inicio y fin"
            />
            <div className="text-xs text-pres-text-muted mt-1">
              🔄 Se calcula automáticamente (valor entero)
            </div>
          </div>
            </div>
          </div>
        ) : (
          <div className="p-4 bg-orange-50 dark:bg-orange-950/20 border border-orange-200 dark:border-orange-800/50 rounded-md transition-colors">
            <div className="flex items-start gap-3">
              <div className="text-2xl">💡</div>
              <div className="flex-1">
                <p className="text-sm font-medium text-orange-800 dark:text-orange-300 mb-1">
                  Registro Presupuestal sin Proceso Contractual (TP1-TP5)
                </p>
                <p className="text-xs text-orange-700 dark:text-orange-400">
                  Este tipo de compromiso no requiere información contractual. Los campos de modalidad de selección, 
                  tipo de contrato y fechas de contrato no son aplicables para gastos de nómina, seguridad social, 
                  servicios públicos, transferencias u otros pagos no contractuales.
                </p>
              </div>
            </div>
          </div>
        )}

        <div>
          <Label htmlFor="objeto_contractual">Descripción del Compromiso *</Label>
          <Textarea
            id="objeto_contractual"
            {...register('objeto_contractual')}
            className="mt-1 uppercase"
            rows={3}
            placeholder={
              cdpSeleccionado?.cdp?.objeto_gasto 
                ? "El objeto del CDP se ha cargado automáticamente. Puede modificarlo si es necesario..."
                : "Describir el objeto del compromiso presupuestal..."
            }
            onChange={(e) => {
              const upperValue = e.target.value.toUpperCase()
              setValue('objeto_contractual', upperValue)
              e.target.value = upperValue
            }}
          />
          <div className="text-xs text-pres-text-muted mt-1">
            El texto se convertirá automáticamente a mayúsculas
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export default ContractInfoSection
