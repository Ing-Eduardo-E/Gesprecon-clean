/**
 * Hook para la lógica del formulario de crear RP
 * Extraído de CrearRPForm.tsx para cumplir reglas CLAUDE.md
 */

import { useState, useMemo, useEffect, useCallback } from 'react'
import { useForm } from 'react-hook-form'
import type {
  CrearRPData
} from '../types/rp.types'
import { getTodayISO } from '@/utils/dateUtils'
import {
  TipoCompromiso,
  TipoPagoContraloria,
  FuenteFinanciacion,
  ModalidadPago
} from '../types/rp.types'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { SeleccionMultipleCDP } from '../components/forms/MultiCDPSelection'
import { useEmpresa } from '@/modules/gestion-empresas'
import { logger } from '@/utils/logger'
import {
  generarCronogramaInteligente,
  type ConfigDiasLaborales,
  type ConfigAjusteFechas,
  type CuotaCronograma
} from '@/utils/diasLaborales.utils'

interface UseCrearRPFormProps {
  cdp?: unknown
  beneficiario?: Beneficiario
  vigenciaFiscal?: number // Vigencia fiscal del contexto del usuario
}

export const useCrearRPForm = ({ beneficiario, vigenciaFiscal }: UseCrearRPFormProps) => {
  const [seleccionCDPs, setSeleccionCDPs] = useState<SeleccionMultipleCDP | null>(null)
  const [cronogramaGenerado, setCronogramaGenerado] = useState<Array<{
    numero_cuota: number
    fecha_pago: string
    valor_cuota: number
    concepto: string
    descripcion: string // Added to match ElementoCronograma interface
    porcentaje: number
  }>>([])
  const [loadingNumeroRP, setLoadingNumeroRP] = useState(false)

  // Obtener configuración de días laborales de la empresa
  const { empresa } = useEmpresa()

  // Construir configuración de días laborales
  const configDiasLaborales = useMemo<ConfigAjusteFechas | null>(() => {
    if (!empresa) return null

    // Obtener config o usar default Lunes-Viernes
    const diasLaboralesRaw = (empresa.dias_laborales_config || empresa.dias_laborales)

    // Validar que sea un objeto con las propiedades correctas
    const diasObj = diasLaboralesRaw as Record<string, unknown> | undefined
    const diasLaboralesValidos: ConfigDiasLaborales = diasObj && typeof diasObj === 'object' ? {
      lunes: (diasObj.lunes as boolean) ?? true,
      martes: (diasObj.martes as boolean) ?? true,
      miercoles: (diasObj.miercoles as boolean) ?? true,
      jueves: (diasObj.jueves as boolean) ?? true,
      viernes: (diasObj.viernes as boolean) ?? true,
      sabado: (diasObj.sabado as boolean) ?? false,
      domingo: (diasObj.domingo as boolean) ?? false
    } : {
      lunes: true,
      martes: true,
      miercoles: true,
      jueves: true,
      viernes: true,
      sabado: false,
      domingo: false
    }

    return {
      diasLaborales: diasLaboralesValidos,
      ajustarPagosPrimerosDias: empresa.ajustar_pagos_primeros_dias ?? true,
      diaLimitePagoMes: empresa.dia_limite_pago_mes || 28,
      // Nuevo: rango de días de pago (25-30 del mes por defecto)
      diaInicioRangoPago: empresa.dia_inicio_rango_pago ?? 25,
      diaFinRangoPago: empresa.dia_fin_rango_pago ?? 30
    }
  }, [empresa])

  const form = useForm<CrearRPData>({
    mode: 'onChange',
    defaultValues: {
      numero_rp: '',
      vigencia_fiscal: vigenciaFiscal || 0, // Usar vigencia del contexto, no del sistema
      fecha_expedicion: getTodayISO(),
      // TODO: Fix type - cdp properties don't exist on unknown type
      valor_total_cdps: 0, // cdp?.valor_solicitado || 0,
      valor_contrato: 0, // cdp?.valor_solicitado || 0,
      liberar_diferencias: true,
      tipo_compromiso: TipoCompromiso.CONTRACTUAL,
      tipo_pago_contraloria: TipoPagoContraloria.C1,
      fuente_financiacion: FuenteFinanciacion.FF1,
      modalidad_pago: ModalidadPago.MENSUAL,
      tiene_anticipo: false,
      es_nomina: false,
      plazo_ejecucion: 30,
      duracion_meses: 1,
      objeto_contractual: '', // cdp?.objeto_gasto || '',
      beneficiario_id: beneficiario?.id ? Number(beneficiario.id) : undefined,
      valor_anticipo: 0,
      porcentaje_anticipo: 0,
    }
  })

  // Variables observadas del formulario
  const valorContrato = form.watch('valor_contrato')
  const modalidadPago = form.watch('modalidad_pago')
  const duracionMeses = form.watch('duracion_meses')
  const tieneAnticipo = form.watch('tiene_anticipo')
  const porcentajeAnticipo = form.watch('porcentaje_anticipo')
  const tipoCompromiso = form.watch('tipo_compromiso')
  const fechaContrato = form.watch('fecha_contrato')
  const esNomina = form.watch('es_nomina')
  const tipoPagoContraloria = form.watch('tipo_pago_contraloria')

  // Determinar si es compromiso contractual
  const esCompromisoContractual = tipoCompromiso === TipoCompromiso.CONTRACTUAL &&
    !esNomina &&
    tipoPagoContraloria &&
    !tipoPagoContraloria.startsWith('TP')

  // Determinar si debe mostrar información básica de contrato
  const mostrarInfoContrato = !esNomina

  // Cálculo de diferencia entre CDPs y valor del contrato
  const diferenciaCDP = useMemo(() => {
    if (!seleccionCDPs || !valorContrato) return null
    // TODO: Fix type - seleccionCDPs.valor_total_utilizado property doesn't exist
    // return calcularDiferenciaCDP(seleccionCDPs.valor_total_utilizado, valorContrato)
    return null
  }, [seleccionCDPs, valorContrato])

  // Cálculo automático del valor de anticipo
  const valorAnticipo = useMemo(() => {
    if (tieneAnticipo && porcentajeAnticipo && valorContrato) {
      return (valorContrato * porcentajeAnticipo) / 100
    }
    return 0
  }, [tieneAnticipo, porcentajeAnticipo, valorContrato])

  // Actualizar valor de anticipo en el formulario
  useEffect(() => {
    form.setValue('valor_anticipo', valorAnticipo)
  }, [valorAnticipo, form])

  // Actualizar valor total CDPs cuando cambia la selección
  useEffect(() => {
    if (seleccionCDPs && seleccionCDPs.valor_total_utilizado > 0) {
      form.setValue('valor_total_cdps', seleccionCDPs.valor_total_utilizado)
      // También actualizar el valor del contrato por defecto si está en 0
      if (form.getValues('valor_contrato') === 0) {
        form.setValue('valor_contrato', seleccionCDPs.valor_total_utilizado)
      }
    }
  }, [seleccionCDPs, form])

  // 🆕 AUTO-CONFIGURACIÓN: Detectar CDP seleccionado y auto-configurar el RP
  useEffect(() => {
    if (!seleccionCDPs || !seleccionCDPs.cdps_seleccionados || seleccionCDPs.cdps_seleccionados.length === 0) {
      return // No hacer nada si no hay CDPs seleccionados
    }

    // Obtener el primer CDP seleccionado (para auto-configuración)
    const primerCDP = seleccionCDPs.cdps_seleccionados[0]?.cdp

    if (!primerCDP) return

    // 1. Auto-configurar tipo_compromiso
    if (primerCDP.tipo_compromiso) {
      form.setValue('tipo_compromiso', primerCDP.tipo_compromiso as typeof TipoCompromiso[keyof typeof TipoCompromiso])
    }

    // 2. Auto-configurar tipo_contrato (si es contractual)
    if (primerCDP.tipo_contrato_sugerido && primerCDP.es_contractual) {
      const tipoContratoEnum = primerCDP.tipo_contrato_sugerido as keyof typeof import('../types/rp.types').TipoContrato

      import('../types/rp.types').then(({ TipoContrato }) => {
        if (TipoContrato[tipoContratoEnum]) {
          form.setValue('tipo_contrato', TipoContrato[tipoContratoEnum])
        }
      })
    }

    // 3. Auto-configurar objeto_contractual desde objeto_gasto del CDP
    if (primerCDP.objeto_gasto && !form.getValues('objeto_contractual')) {
      form.setValue('objeto_contractual', primerCDP.objeto_gasto)
    }

    // 4. Heredar fecha de expedición del CDP (si aplica)
    if (primerCDP.puede_heredar_fecha && primerCDP.fecha_expedicion) {
      const fechaActual = form.getValues('fecha_expedicion')
      const hoy = getTodayISO()

      if (!fechaActual || fechaActual === hoy) {
        const puedeHeredarFecha = !primerCDP.es_contractual ||
          form.getValues('modalidad_seleccion') === 'CONTRATACION_DIRECTA'

        if (puedeHeredarFecha) {
          form.setValue('fecha_expedicion', primerCDP.fecha_expedicion)
        }
      }
    }

    // 5. Auto-configurar tipo_pago_contraloria desde tipo_operacion del CDP
    if (primerCDP.tipo_operacion) {
      const tipoPagoEnum = primerCDP.tipo_operacion as keyof typeof TipoPagoContraloria

      if (TipoPagoContraloria[tipoPagoEnum]) {
        form.setValue('tipo_pago_contraloria', TipoPagoContraloria[tipoPagoEnum])
      }
    }

    // 6. Auto-configurar fuente_financiacion del CDP
    if (primerCDP.fuente_financiacion) {
      const fuenteEnum = primerCDP.fuente_financiacion as keyof typeof FuenteFinanciacion

      if (FuenteFinanciacion[fuenteEnum]) {
        form.setValue('fuente_financiacion', FuenteFinanciacion[fuenteEnum])
      }
    }

  }, [seleccionCDPs, form])

  // Generar número de RP automáticamente
  const generarNumeroRP = async () => {
    setLoadingNumeroRP(true)
    try {
      // TODO: rpService.generarNumeroRP() method doesn't exist
      // const numeroGenerado = await rpService.generarNumeroRP()
      // form.setValue('numero_rp', numeroGenerado)
    } catch (error) {
      logger.error('Error generando número RP:', error)
    } finally {
      setLoadingNumeroRP(false)
    }
  }

  // Función para calcular la fecha de pago según el intervalo
  // Obtener vigencia fiscal actual del formulario
  const vigenciaFiscalForm = form.watch('vigencia_fiscal')

  /**
   * Genera cronograma de pagos inteligente usando la nueva lógica que:
   * 1. NO se sale de la vigencia fiscal
   * 2. Aplica regla de primeros 5 días (mes completo si contrato del 1-5)
   * 3. Calcula pago proporcional si contrato después del día 5
   * 4. Programa pagos entre el 25-30 de cada mes
   */
  const generarCronograma = useCallback(({
    valorTotal,
    duracionMeses,
    modalidadPago,
    fechaInicio,
    tieneAnticipo,
    valorAnticipo
  }: {
    valorTotal: number
    duracionMeses: number
    modalidadPago: typeof ModalidadPago[keyof typeof ModalidadPago]
    fechaInicio: string
    tieneAnticipo: boolean
    valorAnticipo: number
  }) => {
    // Si no hay configuración de días laborales, usar default
    if (!configDiasLaborales) {
      logger.warn('⚠️ No hay configuración de días laborales, usando valores por defecto')
      return []
    }

    // Usar la vigencia fiscal del formulario
    const vigencia = vigenciaFiscalForm || vigenciaFiscal || 0

    // Generar cronograma usando la nueva función inteligente
    const cuotasGeneradas = generarCronogramaInteligente({
      fechaContrato: fechaInicio,
      duracionMeses,
      valorTotal,
      vigenciaFiscal: vigencia,
      modalidadPago,
      tieneAnticipo,
      valorAnticipo,
      configDiasLaborales
    })

    // Convertir al formato esperado por el formulario
    return cuotasGeneradas.map(cuota => ({
      numero_cuota: cuota.numero_cuota,
      fecha_pago: cuota.fecha_pago,
      valor_cuota: cuota.valor_cuota,
      concepto: cuota.concepto,
      descripcion: cuota.descripcion,
      porcentaje: cuota.porcentaje
    }))
  }, [configDiasLaborales, vigenciaFiscalForm, vigenciaFiscal])

  // Generar cronograma automáticamente cuando cambien los valores relevantes
  useEffect(() => {
    if (valorContrato > 0 && duracionMeses > 0 && modalidadPago && fechaContrato) {
      try {
        const cuotas = generarCronograma({
          valorTotal: valorContrato,
          duracionMeses,
          modalidadPago,
          fechaInicio: fechaContrato,
          tieneAnticipo,
          valorAnticipo
        })
        setCronogramaGenerado(cuotas)
      } catch (error) {
        logger.error('Error generando cronograma:', error)
        setCronogramaGenerado([])
      }
    }
  }, [valorContrato, duracionMeses, modalidadPago, fechaContrato, tieneAnticipo, valorAnticipo, generarCronograma])

  return {
    form,
    seleccionCDPs,
    setSeleccionCDPs,
    cronogramaGenerado,
    setCronogramaGenerado,
    loadingNumeroRP,
    valorContrato,
    modalidadPago,
    duracionMeses,
    tieneAnticipo,
    porcentajeAnticipo,
    tipoCompromiso,
    fechaContrato,
    esNomina,
    tipoPagoContraloria,
    esCompromisoContractual,
    mostrarInfoContrato,
    diferenciaCDP,
    valorAnticipo,
    generarNumeroRP
  }
}