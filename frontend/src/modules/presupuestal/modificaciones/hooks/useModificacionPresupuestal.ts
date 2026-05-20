/**
 * Hook para manejo de estado y lógica de modificaciones presupuestales
 * Extraído de FormularioModificacionPresupuestal.tsx para cumplir reglas CLAUDE.md
 */

import React, { useState, useEffect } from 'react'
import { useForm, useFieldArray, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import {
  TipoModificacion,
  AmbitoAfectacion
} from '../types/modificaciones.types'
import type { FormularioModificacion, RubroFormulario, ModificacionPresupuestal, CrearSolicitudDTO, DetalleModificacion, RubroAfectado } from '../types/modificaciones.types'
import { modificacionSchema } from '../utils/modificacionesValidation'
import ModificacionesPresupuestalesService from '../services/modificacionesService'
import { rubrosService } from '../../presupuesto/services/rubrosService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import type { RubroPresupuestal } from '../../shared/types/presupuestal.types'

// Corrección: Tipos específicos para los arrays de campos del formulario
import { UseFieldArrayReturn } from 'react-hook-form'
import { logger } from '@/utils/logger'

type RubroFieldArray = UseFieldArrayReturn<FormularioModificacion>

interface UseModificacionPresupuestalReturn {
  form: ReturnType<typeof useForm<FormularioModificacion>>
  cargando: boolean
  modificacionActual: ModificacionPresupuestal | null
  rubrosIngresos: RubroPresupuestal[]
  rubrosGastos: RubroPresupuestal[]
  equilibrio: { equilibrado: boolean; diferencia: number; mensaje?: string } | null
  totalIngresos: number
  totalGastos: number
  totalContracreditos: number
  totalCreditos: number
  totalAplazado: number
  archivoSeleccionado: File | null
  setArchivoSeleccionado: React.Dispatch<React.SetStateAction<File | null>>
  documentoExistente: { url: string; nombre?: string } | null
  tipoModificacion: TipoModificacion
  tiposModificacion: TipoModificacion[] | undefined
  esModificacionCompuesta: boolean | undefined
  ambitoAfectacion: AmbitoAfectacion
  camposIngresos: RubroFieldArray['fields']
  agregarIngreso: RubroFieldArray['append']
  eliminarIngreso: RubroFieldArray['remove']
  camposGastos: RubroFieldArray['fields']
  agregarGasto: RubroFieldArray['append']
  eliminarGasto: RubroFieldArray['remove']
  camposContracredito: RubroFieldArray['fields']
  agregarContracredito: RubroFieldArray['append']
  eliminarContracredito: RubroFieldArray['remove']
  camposCredito: RubroFieldArray['fields']
  agregarCredito: RubroFieldArray['append']
  eliminarCredito: RubroFieldArray['remove']
  camposAplazamiento: RubroFieldArray['fields']
  agregarAplazamiento: RubroFieldArray['append']
  eliminarAplazamiento: RubroFieldArray['remove']
  guardarModificacion: (data: FormularioModificacion, onSuccess: (guardado?: boolean) => void) => Promise<void>
}

export const useModificacionPresupuestal = (
  vigenciaActual: number | null,
  modificacionId?: number
): UseModificacionPresupuestalReturn => {
  const [cargando, setCargando] = useState(false)
  const [modificacionActual, setModificacionActual] = useState<ModificacionPresupuestal | null>(null) // Corrección: Tipo específico
  const [rubrosIngresos, setRubrosIngresos] = useState<RubroPresupuestal[]>([]) // Rubros disponibles para INGRESOS
  const [rubrosGastos, setRubrosGastos] = useState<RubroPresupuestal[]>([]) // Rubros disponibles para GASTOS
  const [equilibrio, setEquilibrio] = useState<{
    equilibrado: boolean
    diferencia: number
    mensaje?: string
  } | null>(null)
  const [archivoSeleccionado, setArchivoSeleccionado] = useState<File | null>(null)
  const [documentoExistente, setDocumentoExistente] = useState<{
    url: string,
    nombre?: string
  } | null>(null)
  const [datosModificacionCargados, setDatosModificacionCargados] = useState(false) // Mantenida: Usada en useEffect

  // Corrección: Configurar useForm con tipos compatibles
  const form = useForm<FormularioModificacion>({
    // @ts-expect-error zodResolver compatibility with Zod v4 schema
    resolver: zodResolver(modificacionSchema),
    mode: 'onChange',
    defaultValues: {
      tipos_modificacion: [], // Array vacío por defecto - el usuario debe seleccionar
      tipo_modificacion: undefined, // Backward compatibility
      es_modificacion_compuesta: false,
      vigencia_fiscal: vigenciaActual || 0, // Sin fallback a fecha del sistema
      numero_acto_administrativo: '',
      tipo_acto: 'RESOLUCION',
      fecha_expedicion: '',
      objeto: '',
      rubros_ingresos: [],
      rubros_gastos: [],
      rubros_contracredito: [], // Rubros origen (disminuyen)
      rubros_credito: [], // Rubros destino (aumentan)
      rubros_aplazamiento: [] // Rubros a congelar/descongelar
    }
  })

  const { fields: camposIngresos, append: agregarIngreso, remove: eliminarIngreso } = useFieldArray({
    control: form.control,
    name: 'rubros_ingresos'
  })

  const { fields: camposGastos, append: agregarGasto, remove: eliminarGasto } = useFieldArray({
    control: form.control,
    name: 'rubros_gastos'
  })

  // Field arrays para traslados (CONTRACREDITO/CREDITO)
  const { fields: camposContracredito, append: agregarContracredito, remove: eliminarContracredito } = useFieldArray({
    control: form.control,
    name: 'rubros_contracredito'
  })

  const { fields: camposCredito, append: agregarCredito, remove: eliminarCredito } = useFieldArray({
    control: form.control,
    name: 'rubros_credito'
  })

  // Field array para aplazamientos/desaplazamientos
  const { fields: camposAplazamiento, append: agregarAplazamiento, remove: eliminarAplazamiento } = useFieldArray({
    control: form.control,
    name: 'rubros_aplazamiento'
  })

  const tiposModificacion = form.watch('tipos_modificacion')
  const tipoModificacion = tiposModificacion?.[0] || TipoModificacion.ADICION // Primer tipo para backward compatibility
  const esModificacionCompuesta = form.watch('es_modificacion_compuesta')

  // Usar useWatch para observar cambios en los arrays de rubros
  const rubrosIngresosWatch = useWatch({
    control: form.control,
    name: 'rubros_ingresos',
    defaultValue: []
  })

  const rubrosGastosWatch = useWatch({
    control: form.control,
    name: 'rubros_gastos',
    defaultValue: []
  })

  // Observar arrays de traslados
  const rubrosContracreditoWatch = useWatch({
    control: form.control,
    name: 'rubros_contracredito',
    defaultValue: []
  })

  const rubrosCreditoWatch = useWatch({
    control: form.control,
    name: 'rubros_credito',
    defaultValue: []
  })

  // Observar array de aplazamientos
  const rubrosAplazamientoWatch = useWatch({
    control: form.control,
    name: 'rubros_aplazamiento',
    defaultValue: []
  })

  // Calcular totales - se recalcula automáticamente cuando cambian los arrays
  // Corrección: Tipos específicos para los elementos de los arrays
  const totalIngresos = React.useMemo(() => {
    const total = (rubrosIngresosWatch || []).reduce((sum: number, r: RubroFormulario) => {
      return sum + (Number(r.valor_modificacion) || 0)
    }, 0)
    return total
  }, [rubrosIngresosWatch])

  const totalGastos = React.useMemo(() => {
    const total = (rubrosGastosWatch || []).reduce((sum: number, r: RubroFormulario) => {
      return sum + (Number(r.valor_modificacion) || 0)
    }, 0)
    return total
  }, [rubrosGastosWatch])

  // Totales para traslados
  const totalContracreditos = React.useMemo(() => {
    const total = (rubrosContracreditoWatch || []).reduce((sum: number, r: RubroFormulario) => {
      return sum + (Number(r.valor_modificacion) || 0)
    }, 0)
    return total
  }, [rubrosContracreditoWatch])

  const totalCreditos = React.useMemo(() => {
    const total = (rubrosCreditoWatch || []).reduce((sum: number, r: RubroFormulario) => {
      return sum + (Number(r.valor_modificacion) || 0)
    }, 0)
    return total
  }, [rubrosCreditoWatch])

  // Total para aplazamientos
  const totalAplazado = React.useMemo(() => {
    const total = (rubrosAplazamientoWatch || []).reduce((sum: number, r: RubroFormulario) => {
      return sum + (Number(r.valor_modificacion) || 0)
    }, 0)
    return total
  }, [rubrosAplazamientoWatch])

  // Determinar ámbito de afectación (si alguno de los tipos afecta ingresos, se considera INGRESOS_Y_GASTOS)
  const ambitoAfectacion = React.useMemo(() => {
    // Corrección: Tipos compatibles para validación con casting explícito
    const tiposQueAfectanIngresos: TipoModificacion[] = [TipoModificacion.ADICION, TipoModificacion.REDUCCION]
    const hayTipoQueAfectaIngresos = tiposModificacion?.some((tipo) =>
      tiposQueAfectanIngresos.includes(tipo as TipoModificacion)
    )

    if (hayTipoQueAfectaIngresos) {
      return AmbitoAfectacion.INGRESOS_Y_GASTOS
    }
    return AmbitoAfectacion.SOLO_GASTOS
  }, [tiposModificacion])

  // Cargar rubros disponibles
  useEffect(() => {
    const cargarRubros = async () => {
      if (!vigenciaActual) return

      try {
        setCargando(true)

        // Siempre cargar rubros de gastos (necesario para todos los tipos)
        const gastosData = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO, vigenciaActual)
        // Solo permitir rubros tipo C (cuentas finales) para modificaciones
        const gastosFinales = gastosData.filter(r => r.tipo === 'C')
        setRubrosGastos(gastosFinales)

        // Cargar rubros de ingresos solo si es necesario
        let ingresosFinales = []
        if (ambitoAfectacion === AmbitoAfectacion.INGRESOS_Y_GASTOS) {
          const ingresosData = await rubrosService.obtenerRubros(TipoPresupuesto.INGRESO, vigenciaActual)
          // Solo permitir rubros tipo C (cuentas finales) para modificaciones
          ingresosFinales = ingresosData.filter(r => r.tipo === 'C')
          setRubrosIngresos(ingresosFinales)
        } else {
          setRubrosIngresos([]) // Limpiar si no se necesitan ingresos
        }

      } catch (error) {
        logger.error('Error cargando rubros:', error)
      } finally {
        setCargando(false)
      }
    }

    cargarRubros()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [vigenciaActual]) // Solo recargar cuando cambia la vigencia, no el ámbito

  // Cargar rubros de ingresos cuando cambie el ámbito de afectación
  useEffect(() => {
    const cargarRubrosIngresos = async () => {
      if (!vigenciaActual) return

      // Solo cargar si cambió a INGRESOS_Y_GASTOS y no tenemos rubros de ingresos
      if (ambitoAfectacion === AmbitoAfectacion.INGRESOS_Y_GASTOS && rubrosIngresos.length === 0) {
        try {
          const ingresosData = await rubrosService.obtenerRubros(TipoPresupuesto.INGRESO, vigenciaActual)
          const ingresosFinales = ingresosData.filter(r => r.tipo === 'C')
          setRubrosIngresos(ingresosFinales)
        } catch (error) {
          logger.error('Error cargando rubros de ingresos:', error)
        }
      } else if (ambitoAfectacion === AmbitoAfectacion.SOLO_GASTOS && rubrosIngresos.length > 0) {
        // Limpiar rubros de ingresos si ya no se necesitan
        setRubrosIngresos([])
      }
    }

    cargarRubrosIngresos()
  }, [ambitoAfectacion, vigenciaActual, rubrosIngresos.length])

  // Cargar datos de modificación existente para edición
  useEffect(() => {
    const cargarModificacionExistente = async () => {
      if (!modificacionId || datosModificacionCargados) return

      try {
        setCargando(true)

        const modificacion = await ModificacionesPresupuestalesService.getSolicitud(modificacionId)

        // Guardar datos de la modificación en el estado
        setModificacionActual(modificacion)

        // Manejar documento existente
        if (modificacion.documento_acto_url) {
          setDocumentoExistente({
            url: modificacion.documento_acto_url,
            nombre: typeof modificacion.documento_acto === 'string' ? modificacion.documento_acto : 'Documento adjunto'
          })
        } else {
          setDocumentoExistente(null)
        }

        // Mapear rubros del backend al formato del formulario
        const rubrosIngresosFormato = (modificacion.rubros_ingresos_afectados || []).map((rubro: RubroAfectado) => ({
          rubro_id: rubro.rubro_id,
          codigo_completo: rubro.codigo_completo,
          nombre_cuenta: rubro.nombre_cuenta,
          presupuesto_actual: rubro.presupuesto_actual || 0,
          valor_modificacion: rubro.valor_modificacion || 0,
          presupuesto_nuevo: rubro.presupuesto_nuevo || 0,
          justificacion: rubro.justificacion || ''
        }))

        // Separar rubros de gastos según tipo_movimiento de los detalles
        const todosLosDetallesGastos = (modificacion.detalles || []).filter((d: DetalleModificacion) => d.presupuesto_afectado === 'GASTOS')

        // Rubros de gastos normales (AUMENTO/DISMINUCION)
        const rubrosGastosFormato = todosLosDetallesGastos
          .filter((d: DetalleModificacion) => d.tipo_movimiento === 'AUMENTO' || d.tipo_movimiento === 'DISMINUCION')
          .map((detalle: DetalleModificacion) => ({
            rubro_id: detalle.rubro_id,
            codigo_completo: detalle.rubro_codigo,
            nombre_cuenta: detalle.rubro_nombre,
            presupuesto_actual: detalle.saldo_anterior || 0,
            valor_modificacion: detalle.monto || 0,
            presupuesto_nuevo: detalle.saldo_posterior || 0,
            justificacion: detalle.justificacion || ''
          }))

        // Rubros de contracrédito (origen del traslado - disminuyen)
        const rubrosContracreditoFormato = todosLosDetallesGastos
          .filter((d: DetalleModificacion) => d.tipo_movimiento === 'CONTRACREDITO')
          .map((detalle: DetalleModificacion) => ({
            rubro_id: detalle.rubro_id,
            codigo_completo: detalle.rubro_codigo,
            nombre_cuenta: detalle.rubro_nombre,
            presupuesto_actual: detalle.saldo_anterior || 0,
            valor_modificacion: detalle.monto || 0,
            presupuesto_nuevo: detalle.saldo_posterior || 0,
            justificacion: detalle.justificacion || ''
          }))

        // Rubros de crédito (destino del traslado - aumentan)
        const rubrosCreditoFormato = todosLosDetallesGastos
          .filter((d: DetalleModificacion) => d.tipo_movimiento === 'CREDITO')
          .map((detalle: DetalleModificacion) => ({
            rubro_id: detalle.rubro_id,
            codigo_completo: detalle.rubro_codigo,
            nombre_cuenta: detalle.rubro_nombre,
            presupuesto_actual: detalle.saldo_anterior || 0,
            valor_modificacion: detalle.monto || 0,
            presupuesto_nuevo: detalle.saldo_posterior || 0,
            justificacion: detalle.justificacion || ''
          }))

        // Determinar tipos de modificación (asegurar que sea un array)
        let tiposModificacionArray: TipoModificacion[] = []
        if (modificacion.tipos_modificacion && Array.isArray(modificacion.tipos_modificacion) && modificacion.tipos_modificacion.length > 0) {
          tiposModificacionArray = modificacion.tipos_modificacion
        } else if (modificacion.tipo_modificacion) {
          // Fallback: si solo existe tipo_modificacion (legacy), convertir a array
          tiposModificacionArray = [modificacion.tipo_modificacion]
        }

        // Poblar formulario completo de una vez (sin setTimeout)
        form.reset({
          tipo_modificacion: modificacion.tipo_modificacion,
          tipos_modificacion: tiposModificacionArray,
          es_modificacion_compuesta: Boolean(modificacion.es_modificacion_compuesta) || tiposModificacionArray.length > 1,
          vigencia_fiscal: modificacion.vigencia_fiscal || vigenciaActual || 0,
          objeto: modificacion.objeto,
          numero_acto_administrativo: modificacion.numero_acto_administrativo || '',
          tipo_acto: modificacion.tipo_acto || 'RESOLUCION',
          fecha_expedicion: modificacion.fecha_expedicion || '',
          rubros_ingresos: rubrosIngresosFormato,
          rubros_gastos: rubrosGastosFormato,
          rubros_contracredito: rubrosContracreditoFormato,
          rubros_credito: rubrosCreditoFormato
        })

        setDatosModificacionCargados(true)

      } catch (error) {
        logger.error('❌ Error cargando modificación existente:', error)
      } finally {
        setCargando(false)
      }
    }

    cargarModificacionExistente()
  }, [modificacionId, form, agregarIngreso, agregarGasto, datosModificacionCargados])

  // Validar equilibrio para todos los tipos de modificación
  useEffect(() => {
    // Validar que los arrays existen antes de hacer map
    if (!rubrosIngresosWatch || !rubrosGastosWatch) {
      return
    }

    // Corrección: Tipos específicos para los elementos y validación de propiedades
    const detallesIngresos = rubrosIngresosWatch.map((r: RubroFormulario) => ({
      rubro: r.rubro_id,
      tipo_movimiento: 'AUMENTO' as const,
      presupuesto_afectado: 'INGRESO' as const,
      monto: r.valor_modificacion || 0,
      justificacion: r.justificacion || ''
    }))

    const detallesGastos = rubrosGastosWatch.map((r: RubroFormulario) => ({
      rubro: r.rubro_id,
      tipo_movimiento: r.valor_modificacion >= 0 ? 'AUMENTO' as const : 'DISMINUCION' as const,
      presupuesto_afectado: 'GASTO' as const,
      monto: Math.abs(r.valor_modificacion || 0),
      justificacion: r.justificacion || ''
    }))

    const todosDetalles = [...detallesIngresos, ...detallesGastos]

    if (todosDetalles.length > 0) {
      const resultado = ModificacionesPresupuestalesService.validarEquilibrio(
        tipoModificacion,
        todosDetalles
      )

      setEquilibrio({
        equilibrado: resultado.valido,
        diferencia: 0, // No usamos diferencia aquí, el mensaje viene en resultado.mensaje
        mensaje: resultado.mensaje
      })
    } else {
      setEquilibrio(null)
    }
  }, [tipoModificacion, rubrosGastosWatch, rubrosIngresosWatch])

  const guardarModificacion = async (data: FormularioModificacion, onSuccess: (guardado?: boolean) => void) => {
    try {
      setCargando(true)

      // VALIDACIÓN DE EQUILIBRIO ANTES DE GUARDAR
      const formatCurrency = (value: number) => new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      }).format(value)

      // Validación para ADICIÓN/REDUCCIÓN (ingresos = gastos)
      const tiposQueRequierenEquilibrio: TipoModificacion[] = [TipoModificacion.ADICION, TipoModificacion.REDUCCION]
      const requiereEquilibrio = data.tipos_modificacion?.some((tipo: TipoModificacion) => tiposQueRequierenEquilibrio.includes(tipo))

      if (requiereEquilibrio) {
        const totalIngresos = (data.rubros_ingresos || []).reduce((sum, r) => sum + (r.valor_modificacion || 0), 0)
        const totalGastos = (data.rubros_gastos || []).reduce((sum, r) => sum + (r.valor_modificacion || 0), 0)
        const diferencia = Math.abs(totalIngresos - totalGastos)

        if (diferencia > 0) {
          setCargando(false)
          alert(
            `⚠️ ERROR DE EQUILIBRIO PRESUPUESTAL\n\n` +
            `La modificación no está equilibrada. Los montos de ingresos y gastos deben ser iguales.\n\n` +
            `📊 DETALLE:\n` +
            `• Total Ingresos: ${formatCurrency(totalIngresos)}\n` +
            `• Total Gastos: ${formatCurrency(totalGastos)}\n` +
            `• Diferencia: ${formatCurrency(diferencia)}\n\n` +
            `Por favor, revise y corrija los montos antes de continuar.`
          )
          return
        }
      }

      // Validación para CONTRACREDITO (traslados: contracréditos = créditos)
      const tieneTraslados = data.tipos_modificacion?.includes(TipoModificacion.CONTRACREDITO)
      if (tieneTraslados) {
        const totalContracreditos = (data.rubros_contracredito || []).reduce((sum, r) => sum + (r.valor_modificacion || 0), 0)
        const totalCreditos = (data.rubros_credito || []).reduce((sum, r) => sum + (r.valor_modificacion || 0), 0)
        const diferenciaTraslados = Math.abs(totalContracreditos - totalCreditos)

        if (diferenciaTraslados > 0) {
          setCargando(false)
          alert(
            `⚠️ ERROR DE EQUILIBRIO EN TRASLADOS\n\n` +
            `Los montos de contracréditos y créditos deben ser iguales.\n\n` +
            `📊 DETALLE:\n` +
            `• Total Contracréditos: ${formatCurrency(totalContracreditos)}\n` +
            `• Total Créditos: ${formatCurrency(totalCreditos)}\n` +
            `• Diferencia: ${formatCurrency(diferenciaTraslados)}\n\n` +
            `Por favor, revise y corrija los montos antes de continuar.`
          )
          return
        }
      }

      // Determinar tipo de movimiento según tipo de modificación
      const tipoModif = data.tipos_modificacion?.[0] || data.tipo_modificacion
      const tipoMovimiento = tipoModif === 'REDUCCION' ? 'DISMINUCION' : 'AUMENTO'

      // Cargar saldos reales de los rubros antes de construir los detalles
      const saldosRubros: Record<number, { presupuesto_actual: number }> = {}

      // Obtener IDs únicos de todos los rubros
      const idsRubrosIngresos = (data.rubros_ingresos || []).map(r => r.rubro_id).filter(Boolean) as number[]
      const idsRubrosGastos = (data.rubros_gastos || []).map(r => r.rubro_id).filter(Boolean) as number[]
      const idsRubrosContracredito = (data.rubros_contracredito || []).map(r => r.rubro_id).filter(Boolean) as number[]
      const idsRubrosCredito = (data.rubros_credito || []).map(r => r.rubro_id).filter(Boolean) as number[]
      const idsRubrosAplazamiento = (data.rubros_aplazamiento || []).map(r => r.rubro_id).filter(Boolean) as number[]
      const todosLosIds = [...new Set([...idsRubrosIngresos, ...idsRubrosGastos, ...idsRubrosContracredito, ...idsRubrosCredito, ...idsRubrosAplazamiento])]

      // Cargar saldos de todos los rubros en paralelo
      await Promise.all(
        todosLosIds.map(async (rubroId) => {
          try {
            const saldo = await rubrosService.obtenerSaldoRubro(rubroId, vigenciaActual!)
            saldosRubros[rubroId] = {
              presupuesto_actual: saldo.presupuesto_actual
            }
          } catch (error) {
            logger.error(`Error cargando saldo del rubro ${rubroId}:`, error)
            saldosRubros[rubroId] = { presupuesto_actual: 0 }
          }
        })
      )

      // Corrección: Convertir rubros a formato de detalles con tipos específicos
      const detallesIngresos = (data.rubros_ingresos || []).map((r: RubroFormulario) => {
        const presupuestoActual = saldosRubros[r.rubro_id!]?.presupuesto_actual || 0
        const valorModificacion = r.valor_modificacion || 0
        const saldoPosterior = tipoMovimiento === 'AUMENTO'
          ? presupuestoActual + valorModificacion
          : presupuestoActual - valorModificacion

        return {
          rubro: r.rubro_id,
          tipo_movimiento: tipoMovimiento,
          presupuesto_afectado: 'INGRESOS',
          monto: valorModificacion,
          saldo_anterior: presupuestoActual,
          saldo_posterior: saldoPosterior,
          justificacion: r.justificacion || '',
          // Si es rubro nuevo - Corrección: Validar propiedades opcionales
          ...(r.es_rubro_nuevo && r.datos_rubro_nuevo ? {
            codigo_rubro_nuevo: r.datos_rubro_nuevo.codigo_rubro_nuevo,
            nombre_rubro_nuevo: r.datos_rubro_nuevo.nombre_rubro_nuevo,
            nivel_rubro_nuevo: r.datos_rubro_nuevo.nivel_rubro_nuevo,
            tipo_cuenta_nuevo: r.datos_rubro_nuevo.tipo_cuenta_nuevo
          } : {})
        }
      })

      const detallesGastos = (data.rubros_gastos || []).map((r: RubroFormulario) => {
        const presupuestoActual = saldosRubros[r.rubro_id!]?.presupuesto_actual || 0
        const valorModificacion = r.valor_modificacion || 0
        const saldoPosterior = tipoMovimiento === 'AUMENTO'
          ? presupuestoActual + valorModificacion
          : presupuestoActual - valorModificacion

        return {
          rubro: r.rubro_id,
          tipo_movimiento: tipoMovimiento,
          presupuesto_afectado: 'GASTOS',
          monto: valorModificacion,
          saldo_anterior: presupuestoActual,
          saldo_posterior: saldoPosterior,
          justificacion: r.justificacion || '',
          // Si es rubro nuevo - Corrección: Validar propiedades opcionales
          ...(r.es_rubro_nuevo && r.datos_rubro_nuevo ? {
            codigo_rubro_nuevo: r.datos_rubro_nuevo.codigo_rubro_nuevo,
            nombre_rubro_nuevo: r.datos_rubro_nuevo.nombre_rubro_nuevo,
            nivel_rubro_nuevo: r.datos_rubro_nuevo.nivel_rubro_nuevo,
            tipo_cuenta_nuevo: r.datos_rubro_nuevo.tipo_cuenta_nuevo
          } : {})
        }
      })

      // Corrección: Detalles para CONTRACRÉDITOS con tipos específicos
      const detallesContracredito = (data.rubros_contracredito || []).map((r: RubroFormulario) => {
        const presupuestoActual = saldosRubros[r.rubro_id!]?.presupuesto_actual || 0
        const valorModificacion = r.valor_modificacion || 0
        const saldoPosterior = presupuestoActual - valorModificacion // RESTA

        return {
          rubro: r.rubro_id,
          tipo_movimiento: 'CONTRACREDITO',
          presupuesto_afectado: 'GASTOS',
          monto: valorModificacion,
          saldo_anterior: presupuestoActual,
          saldo_posterior: saldoPosterior,
          justificacion: r.justificacion || '',
          // Corrección: Validar propiedades opcionales
          ...(r.es_rubro_nuevo && r.datos_rubro_nuevo ? {
            codigo_rubro_nuevo: r.datos_rubro_nuevo.codigo_rubro_nuevo,
            nombre_rubro_nuevo: r.datos_rubro_nuevo.nombre_rubro_nuevo,
            nivel_rubro_nuevo: r.datos_rubro_nuevo.nivel_rubro_nuevo,
            tipo_cuenta_nuevo: r.datos_rubro_nuevo.tipo_cuenta_nuevo
          } : {})
        }
      })

      // Corrección: Detalles para CRÉDITOS con tipos específicos
      const detallesCredito = (data.rubros_credito || []).map((r: RubroFormulario) => {
        const presupuestoActual = saldosRubros[r.rubro_id!]?.presupuesto_actual || 0
        const valorModificacion = r.valor_modificacion || 0
        const saldoPosterior = presupuestoActual + valorModificacion // SUMA

        return {
          rubro: r.rubro_id,
          tipo_movimiento: 'CREDITO',
          presupuesto_afectado: 'GASTOS',
          monto: valorModificacion,
          saldo_anterior: presupuestoActual,
          saldo_posterior: saldoPosterior,
          justificacion: r.justificacion || '',
          // Corrección: Validar propiedades opcionales
          ...(r.es_rubro_nuevo && r.datos_rubro_nuevo ? {
            codigo_rubro_nuevo: r.datos_rubro_nuevo.codigo_rubro_nuevo,
            nombre_rubro_nuevo: r.datos_rubro_nuevo.nombre_rubro_nuevo,
            nivel_rubro_nuevo: r.datos_rubro_nuevo.nivel_rubro_nuevo,
            tipo_cuenta_nuevo: r.datos_rubro_nuevo.tipo_cuenta_nuevo
          } : {})
        }
      })

      // Detalles para APLAZAMIENTOS/DESAPLAZAMIENTOS (Art. 76-77, Decreto 111/1996)
      const tipoMovimientoAplazamiento = data.tipos_modificacion?.includes(TipoModificacion.APLAZAMIENTO)
        ? 'APLAZAMIENTO'
        : 'DESAPLAZAMIENTO'
      const detallesAplazamiento = (data.rubros_aplazamiento || []).map((r: RubroFormulario) => {
        const presupuestoActual = saldosRubros[r.rubro_id!]?.presupuesto_actual || 0
        const valorModificacion = r.valor_modificacion || 0
        // Aplazamientos NO modifican presupuesto_actual, solo conglen disponibilidad
        return {
          rubro: r.rubro_id,
          tipo_movimiento: tipoMovimientoAplazamiento,
          presupuesto_afectado: 'GASTOS',
          monto: valorModificacion,
          saldo_anterior: presupuestoActual,
          saldo_posterior: presupuestoActual, // No cambia el presupuesto actual
          justificacion: r.justificacion || ''
        }
      })

      // Detectar si hay acto administrativo completo
      const tieneActoCompleto = (
        data.numero_acto_administrativo?.trim() &&
        data.fecha_expedicion?.trim() &&
        data.objeto?.trim() &&
        (archivoSeleccionado || documentoExistente) // Documento PDF adjunto
      )

      // Preparar DTO para el backend
      const dto: CrearSolicitudDTO & Record<string, unknown> = {
        // ✅ CORRECCIÓN: Backend espera 'tipo_modificacion' (singular) no 'tipos_modificacion'
        tipo_modificacion: data.tipos_modificacion?.[0] || data.tipo_modificacion,
        // Solo enviar vigencia_fiscal al crear, no al editar
        ...(modificacionId ? {} : { vigencia_fiscal: data.vigencia_fiscal || vigenciaActual || 0 }),
        justificacion: data.objeto || '', // El backend espera 'justificacion'

        // ✅ CORRECCIÓN: Mapear campos del acto administrativo
        numero_acto: data.numero_acto_administrativo || '',
        tipo_acto: data.tipo_acto || 'RESOLUCION',
        fecha_expedicion: data.fecha_expedicion || '',

        // Combinar todos los detalles en un solo array
        detalles: [...detallesIngresos, ...detallesGastos, ...detallesContracredito, ...detallesCredito, ...detallesAplazamiento]
      }

      // VALIDACIÓN: Debe tener archivo adjunto para guardar
      if (!archivoSeleccionado && !documentoExistente) {
        alert('❌ Error: Debe adjuntar el documento PDF del acto administrativo para guardar la modificación')
        setCargando(false)
        return
      }

      // Si hay documento soporte, crear FormData
      if (archivoSeleccionado) {
        const formData = new FormData()

        // ✅ CORRECCIÓN: Backend espera 'detalles_data' cuando se envía como FormData
        formData.append('detalles_data', JSON.stringify(dto.detalles))

        // Agregar el resto de campos como strings simples (no JSON)
        Object.keys(dto).forEach(key => {
          if (key === 'detalles') {
            // Ya agregado arriba como JSON string
            return
          }

          const value = dto[key as keyof CrearSolicitudDTO]
          if (value !== undefined && value !== null) {
            formData.append(key, String(value))
          }
        })

        // IMPORTANTE: El backend espera 'documento_acto'
        formData.append('documento_acto', archivoSeleccionado, archivoSeleccionado.name)

        if (modificacionId) {
          await ModificacionesPresupuestalesService.actualizarSolicitud(modificacionId, formData as unknown as CrearSolicitudDTO)
        } else {
          await ModificacionesPresupuestalesService.crearSolicitud(formData as unknown as CrearSolicitudDTO)
        }
      } else {
        // Sin archivo nuevo pero con documento existente, enviar JSON normal
        if (modificacionId) {
          await ModificacionesPresupuestalesService.actualizarSolicitud(modificacionId, dto)
        } else {
          await ModificacionesPresupuestalesService.crearSolicitud(dto)
        }
      }

      onSuccess(true)
    } catch (error: unknown) {
      logger.error('[useModificacionPresupuestal] Error guardando modificación:', error)

      // Mostrar error más específico
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 404) {
          alert('Error 404: El endpoint /api/presupuestal/modificaciones/ no está disponible.\n\n' +
            'Verifica que el servidor backend esté corriendo y que las rutas estén configuradas correctamente.')
        } else if (error.response?.data) {
          logger.error('Detalles del error del servidor:', error.response.data)
        }
      }

      throw error
    } finally {
      setCargando(false)
    }
  }

  return {
    form,
    cargando,
    modificacionActual,
    rubrosIngresos,
    rubrosGastos,
    equilibrio,
    totalIngresos,
    totalGastos,
    totalContracreditos,
    totalCreditos,
    totalAplazado,
    archivoSeleccionado,
    setArchivoSeleccionado,
    documentoExistente,
    tipoModificacion,
    tiposModificacion,
    esModificacionCompuesta,
    ambitoAfectacion,
    camposIngresos,
    agregarIngreso,
    eliminarIngreso,
    camposGastos,
    agregarGasto,
    eliminarGasto,
    camposContracredito,
    agregarContracredito,
    eliminarContracredito,
    camposCredito,
    agregarCredito,
    eliminarCredito,
    camposAplazamiento,
    agregarAplazamiento,
    eliminarAplazamiento,
    guardarModificacion
  }
}