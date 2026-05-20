/**
 * Formulario principal para crear Registros Presupuestales (RP)
 * Refactorizado en componentes modulares para mantener bajo 400 líneas
 */

import React from 'react'
import type { SubmitHandler } from 'react-hook-form'
import { Button } from '@/components/ui/button'
import { X } from 'lucide-react'
import { FechaHabilPicker } from '@/modules/configuracion'

// Componentes modulares
import MultiCDPSelection from './MultiCDPSelection'
// TODO: ContractValueSection commented out due to seleccionCDPs type mismatch
// import ContractValueSection from './ContractValueSection'
import ContractInfoSection from './ContractInfoSection'
import PaymentModalitySection from './PaymentModalitySection'
import CronogramDisplay from './CronogramDisplay'
import BeneficiarySelectionSection from './BeneficiarySelectionSection'

// Hook personalizado y tipos
import { useCrearRPForm } from '../../hooks/useCrearRPForm'
import type { CrearRPData, CronogramaPagoData } from '../../types/rp.types'
import type { DisponibilidadPresupuestal } from '../../../disponibilidades/types/cdp.types'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'

// Utilidades de fecha para evitar offset de timezone
import { toISODateString } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

interface CrearRPFormProps {
  cdp?: DisponibilidadPresupuestal
  beneficiario?: Beneficiario
  onSubmit: (data: CrearRPData) => Promise<void>
  onCancel: () => void
  loading?: boolean
}

export const CrearRPForm: React.FC<CrearRPFormProps> = ({
  // TODO: cdp parameter not used - type issues with DisponibilidadPresupuestal
  // cdp,
  beneficiario,
  onSubmit,
  onCancel,
  loading = false
}) => {
  // Usar hook personalizado para toda la lógica del formulario
  const {
    form,
    seleccionCDPs,
    setSeleccionCDPs,
    cronogramaGenerado,
    setCronogramaGenerado,
    loadingNumeroRP,
    valorContrato,
    tieneAnticipo,
    fechaContrato,
    esNomina,
    tipoPagoContraloria,
    esCompromisoContractual,
    mostrarInfoContrato,
    // TODO: diferenciaCDP not used - ContractValueSection commented out
    // diferenciaCDP,
    valorAnticipo,
    generarNumeroRP
  } = useCrearRPForm({ beneficiario })

  const {
    register,
    handleSubmit,
    control,
    watch,
    setValue,
    formState: { isValid, errors }
  } = form



  // Manejar cambios del cronograma editado por el usuario
  const handleCronogramaChange = (cronogramaActualizado: CronogramaPagoData[]) => {
    // TODO: Map to ensure descripcion is always present (required by cronogramaGenerado state type)
    setCronogramaGenerado(cronogramaActualizado.map(item => ({
      ...item,
      descripcion: item.descripcion || item.concepto || ''
    })))
  }

  const onFormSubmit: SubmitHandler<CrearRPData> = async (data) => {
    // Validación previa: verificar que haya beneficiario seleccionado
    if (!data.beneficiario_id || data.beneficiario_id <= 0) {
      logger.error('❌ Error de validación: Beneficiario no seleccionado')
      alert('Por favor, seleccione un beneficiario antes de continuar.')
      return
    }

    // 🔧 Limpiar y validar datos antes de enviar
    const dataLimpia: CrearRPData = {
      // Campos de identificación
      vigencia_fiscal: data.vigencia_fiscal || 0, // Usar vigencia del formulario, no del sistema
      // ✅ Convertir fecha a ISO sin timezone (convertir null a undefined)
      fecha_expedicion: data.fecha_expedicion ? (toISODateString(data.fecha_expedicion) ?? undefined) : undefined,

      // Valores y diferencias
      valor_total_cdps: seleccionCDPs?.valor_total_utilizado || 0,
      valor_contrato: data.valor_contrato || 0,
      liberar_diferencias: Boolean(data.liberar_diferencias),

      // Clasificación oficial Controlaría
      tipo_compromiso: data.tipo_compromiso,
      tipo_pago_contraloria: data.tipo_pago_contraloria,
      fuente_financiacion: data.fuente_financiacion,

      // Campos contractuales obligatorios
      objeto_contractual: data.objeto_contractual || '',
      plazo_ejecucion: data.plazo_ejecucion || 30,
      duracion_meses: data.duracion_meses || 1,
      // Beneficiario (el backend espera 'beneficiario_id' como ID numérico - obligatorio)
      beneficiario_id: data.beneficiario_id && data.beneficiario_id > 0 ? data.beneficiario_id : undefined,

      // Modalidad de pago
      modalidad_pago: data.modalidad_pago,
      tiene_anticipo: Boolean(data.tiene_anticipo),
      valor_anticipo: data.valor_anticipo || 0,
      porcentaje_anticipo: data.porcentaje_anticipo || 0,
      valor_saldo_contrato: (data.valor_contrato || 0) - (data.valor_anticipo || 0), // Calcular saldo
      es_nomina: Boolean(data.es_nomina),


      // Cronograma (usar cronograma_pagos según CrearRPData)
      cronograma_pagos: cronogramaGenerado.map(item => ({
        numero_cuota: item.numero_cuota,
        // ✅ Convertir fecha a ISO sin timezone (asegurar que no sea null)
        fecha_pago: toISODateString(item.fecha_pago) ?? '',
        valor_cuota: item.valor_cuota,
        concepto: item.concepto,
        descripcion: item.concepto, // TODO: Use concepto as descripcion for now (ElementoCronograma requires descripcion)
        porcentaje: item.porcentaje,
        requisitos: [] // Inicialmente sin requisitos
      })),

      // Campos contractuales (solo para procesos contractuales C1-C12)
      ...(esCompromisoContractual && data.tipo_contrato && {
        tipo_contrato: data.tipo_contrato
      }),
      ...(esCompromisoContractual && data.modalidad_seleccion && {
        modalidad_seleccion: data.modalidad_seleccion
      }),

      // Campos condicionales (solo si existen)
      ...(data.numero_contrato && { numero_contrato: data.numero_contrato }),
      // ✅ Convertir fecha a ISO sin timezone (asegurar que no sea null)
      ...(data.fecha_contrato && { fecha_contrato: toISODateString(data.fecha_contrato) ?? undefined }),
      ...(data.observaciones && { observaciones: data.observaciones }),

      // ⚠️ CAMPOS REQUERIDOS POR EL BACKEND:
      // cdp_ids - Array de IDs de CDPs (el backend NO acepta cdps_seleccionados)
      cdp_ids: seleccionCDPs?.cdps_seleccionados?.map(cdpSel => Number(cdpSel.cdp_id)) || [],

      // ✅ fecha_inicio_contrato y fecha_fin_contrato - Convertir a ISO sin timezone (asegurar que no sea null)
      ...(data.fecha_inicio_contrato && { fecha_inicio_contrato: toISODateString(data.fecha_inicio_contrato) ?? undefined }),
      ...(data.fecha_fin_contrato && { fecha_fin_contrato: toISODateString(data.fecha_fin_contrato) ?? undefined }),

      // Información de múltiples CDPs (mapear correctamente según serializer - para referencia)
      cdps_seleccionados: seleccionCDPs?.cdps_seleccionados?.map(cdpSel => ({
        cdp_id: String(cdpSel.cdp_id),
        valor_cdp_original: cdpSel.valor_disponible,
        valor_utilizado: cdpSel.valor_utilizado,
        valor_liberado: cdpSel.valor_liberado || 0,
        porcentaje_utilizacion: cdpSel.porcentaje_utilizacion || 0,
        observaciones: ''
      })) || [],

      // 🆕 RUBROS PRESUPUESTALES: Extraer de los CDPs seleccionados
      detalles_rubro: (() => {
        if (!seleccionCDPs?.cdps_seleccionados || seleccionCDPs.cdps_seleccionados.length === 0) {
          return []
        }

        // Mapa para consolidar rubros duplicados
        const rubrosMap = new Map<number, { rubro_id: number; valor: number; rubro_codigo: string; rubro_nombre: string }>()

        seleccionCDPs.cdps_seleccionados.forEach(cdpSel => {
          const rubros = cdpSel.rubros_editados || []
          const porcentajeUso = cdpSel.porcentaje_utilizacion || 100

          rubros.forEach(rubro => {
            // Si el CDP se usa al 100%, usar el valor exacto del rubro
            // Si se usa parcialmente, calcular proporción
            const valorRubro = porcentajeUso === 100
              ? rubro.valor_editado
              : (rubro.valor_editado * porcentajeUso) / 100

            if (rubrosMap.has(rubro.rubro_id)) {
              // Si el rubro ya existe, sumar el valor
              const rubroExistente = rubrosMap.get(rubro.rubro_id)!
              rubroExistente.valor += valorRubro
            } else {
              // Si es nuevo, agregarlo
              rubrosMap.set(rubro.rubro_id, {
                rubro_id: rubro.rubro_id,
                valor: valorRubro,
                rubro_codigo: rubro.rubro_codigo_completo,
                rubro_nombre: rubro.rubro_nombre
              })
            }
          })
        })

        // Convertir el Map a array y filtrar rubros con valor > 0
        return Array.from(rubrosMap.values())
          .filter(rubro => rubro.valor > 0.01) // Solo incluir rubros con valor significativo
          .map(rubro => ({
            rubro_id: rubro.rubro_id,
            valor: Number(rubro.valor.toFixed(2)) // Redondear a 2 decimales
          }))
      })(),

      // Campos adicionales que podrían ser necesarios (comentados porque no están en CrearRPData)
      // aplica_retencion_fuente: false,
      // porcentaje_retencion_fuente: 0,
      // aplica_retencion_iva: false, 
      // porcentaje_retencion_iva: 0,
      // aplica_retencion_ica: false,
      // porcentaje_retencion_ica: 0
    }

    await onSubmit(dataLimpia)
  }

  return (
    <div className="space-y-4 bg-pres-bg min-h-screen p-6">
      {/* Header con botón de cierre */}
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <span className="pres-code text-green-600 dark:text-green-400 transition-colors">
            [SYSTEM:PRESUPUESTAL:RP]
          </span>
          <h2 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
            CREAR REGISTRO PRESUPUESTAL
          </h2>
          <p className="pres-description text-pres-text-secondary transition-colors">
            Comprometer definitivamente los recursos de los CDPs seleccionados
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onCancel}
          className="h-9 w-9 p-0 hover:bg-red-50 dark:hover:bg-red-900/20 hover:border-red-300 dark:hover:border-red-700 transition-all"
          title="Cerrar formulario"
        >
          <X className="h-4 w-4 text-pres-text-secondary" />
        </Button>
      </div>

      <form onSubmit={handleSubmit(onFormSubmit)} className="space-y-6">
        {/* 1. Fecha de Expedición */}
        <div className="p-4 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800/50 rounded-md transition-colors">
          <h3 className="text-sm font-semibold text-blue-900 dark:text-blue-300 mb-3">📅 Información Básica del RP</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <FechaHabilPicker
                label="Fecha de Expedición *"
                value={watch('fecha_expedicion') || ''}
                onChange={(val) => setValue('fecha_expedicion', val)}
                soloHabiles={true}
                error={errors.fecha_expedicion?.message}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-blue-800 dark:text-blue-300 mb-1">
                Número de RP
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  {...register('numero_rp')}
                  placeholder={loadingNumeroRP ? "Generando número..." : "RP-2025-001"}
                  value={watch('numero_rp') || (loadingNumeroRP ? "Generando..." : "")}
                  className="flex-1 px-3 py-1.5 text-sm border border-blue-300 dark:border-blue-700 rounded bg-blue-50 dark:bg-blue-950/30 text-blue-700 dark:text-blue-300 transition-colors"
                  readOnly
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={generarNumeroRP}
                  disabled={loadingNumeroRP}
                  className="h-8 px-3 text-xs"
                >
                  {loadingNumeroRP ? 'Generando...' : 'Generar'}
                </Button>
              </div>
              <p className="text-xs text-blue-600 dark:text-blue-400 mt-1">
                {loadingNumeroRP ? "Obteniendo próximo número disponible..." : "Número autonumérico generado automáticamente"}
              </p>
            </div>
          </div>
        </div>

        {/* 🆕 Mensaje informativo sobre auto-configuración desde CDP */}
        {seleccionCDPs && seleccionCDPs.cdps_seleccionados && seleccionCDPs.cdps_seleccionados.length > 0 && (
          <div className="p-4 bg-indigo-50 dark:bg-indigo-950/20 border border-indigo-200 dark:border-indigo-800/50 rounded-md transition-colors">
            <p className="text-sm font-semibold text-indigo-900 dark:text-indigo-300 mb-2">
              🔧 Auto-configuración desde CDP
            </p>
            <div className="space-y-1 text-xs text-indigo-700 dark:text-indigo-300">
              {seleccionCDPs.cdps_seleccionados[0]?.cdp?.tipo_operacion && (
                <p>• Tipo de operación: <strong>{seleccionCDPs.cdps_seleccionados[0].cdp.tipo_operacion}</strong></p>
              )}
              {seleccionCDPs.cdps_seleccionados[0]?.cdp?.es_contractual !== undefined && (
                <p>• Naturaleza: <strong>{seleccionCDPs.cdps_seleccionados[0].cdp.es_contractual ? 'Contractual (C1-C12)' : 'No Contractual (TP1-TP5)'}</strong></p>
              )}
              {seleccionCDPs.cdps_seleccionados[0]?.cdp?.puede_heredar_fecha && (
                <p className="text-green-700 dark:text-green-400">✓ Este RP puede heredar la fecha de expedición del CDP</p>
              )}
              {seleccionCDPs.cdps_seleccionados[0]?.cdp?.puede_heredar_fecha === false && (
                <p className="text-amber-700 dark:text-amber-400">⚠ Compromiso contractual: verificar modalidad de selección para herencia de fecha</p>
              )}
            </div>
          </div>
        )}

        {/* 2. Selección de CDPs */}
        <MultiCDPSelection
          setValue={setValue}
          onSelectionChange={setSeleccionCDPs}
          valorContratoActual={valorContrato}
        />

        {/* 3. Valores y Diferencias Contractuales */}
        {/* TODO: seleccionCDPs type mismatch - ContractValueSection expects SeleccionMultipleCDP | null */}
        {/* <ContractValueSection 
          control={control}
          register={register}
          setValue={setValue}
          seleccionCDPs={seleccionCDPs || { 
            cantidad_cdps: 0, 
            valor_total_cdps: 0,
            valor_total_utilizado: 0, 
            valor_total_liberado: 0, 
            cdps_seleccionados: [] 
          }}
          diferenciaCDP={(diferenciaCDP as unknown) as { 
            tiene_diferencia: boolean
            valor_diferencia: number
            porcentaje_diferencia: number
            tipo?: 'ninguna' | 'menor' | 'mayor'
          } ?? { 
            tiene_diferencia: false, 
            valor_diferencia: 0, 
            porcentaje_diferencia: 0,
            tipo: 'ninguna' as const
          }}
        /> */}

        {/* 4. Beneficiario (siempre visible, determina el flujo) */}
        <BeneficiarySelectionSection
          control={control}
          watch={watch}
          setValue={setValue}
          errors={errors}
        />

        {/* 5. Información del Contrato - Solo si NO es nómina */}
        {mostrarInfoContrato && (
          <ContractInfoSection
            control={control}
            register={register}
            watch={watch}
            setValue={setValue}
          // TODO: cdpSeleccionado type mismatch - seleccionCDPs doesn't have cdps_seleccionados property
          // cdpSeleccionado={seleccionCDPs?.cdps_seleccionados?.[0]}
          />
        )}

        {/* 6. Secciones contractuales avanzadas - Solo para contratos reales */}
        {esCompromisoContractual && (
          <>
            <PaymentModalitySection
              control={control}
              register={register}
              tieneAnticipo={tieneAnticipo}
              valorAnticipo={valorAnticipo}
            />

            <CronogramDisplay
              cronogramaGenerado={cronogramaGenerado}
              valorContrato={valorContrato}
              fechaContrato={fechaContrato}
              onCronogramaChange={handleCronogramaChange}
              esNomina={esNomina}
            />
          </>
        )}

        {/* Información para usuarios sobre el tipo de compromiso */}
        {esNomina && (
          <div className="p-4 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800/50 rounded-md transition-colors">
            <p className="text-sm font-medium text-blue-800 dark:text-blue-300 mb-2">
              👥 Registro Presupuestal para Nómina
            </p>
            <p className="text-sm text-blue-700 dark:text-blue-400">
              Este RP se destinará al pago de salarios, prestaciones sociales o beneficios laborales.
              No requiere información contractual adicional ya que los beneficiarios son empleados de la entidad.
            </p>
          </div>
        )}

        {tipoPagoContraloria && tipoPagoContraloria.startsWith('TP') && !esNomina && (
          <div className="p-4 bg-green-50 dark:bg-green-950/20 border border-green-200 dark:border-green-800/50 rounded-md transition-colors">
            <p className="text-sm font-medium text-green-800 dark:text-green-300 mb-2">
              📋 Compromiso Presupuestal - {tipoPagoContraloria}
            </p>
            <p className="text-sm text-green-700 dark:text-green-400">
              Tipo de pago para transferencias presupuestales (TP1-TP5): contribuciones,
              prestaciones, viáticos, servicio de deuda, etc. No requiere proceso de contratación.
            </p>
          </div>
        )}

        {/* Botones de acción */}
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={onCancel} className="transition-colors">
            Cancelar
          </Button>
          <Button
            type="submit"
            disabled={!isValid || loading}
            className="bg-green-600 hover:bg-green-700 dark:bg-green-700 dark:hover:bg-green-600 text-white transition-colors"
          >
            {loading ? 'Creando...' : 'Crear Registro Presupuestal'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default CrearRPForm
