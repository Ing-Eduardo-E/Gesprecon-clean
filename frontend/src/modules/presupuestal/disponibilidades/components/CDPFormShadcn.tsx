import React, { useMemo, useState, useCallback } from 'react'
import type { CDPFormData } from '../types/cdp.types'
import { useAuth } from '@/modules/autenticacion'
import { TipoEmpresa } from '../../shared/types/presupuestal.types'
import { obtenerDependenciasPorTipo, TipoEntidadDependencias } from '../constants/dependencias'
import { seleccionarPreset } from '../constants/presets'
import { cdpService } from '../services/cdpService'
import { CDPFormHeader } from './CDPFormHeader'
import CDPFormDatos from './CDPFormDatos' // default import
import { CDPFormValidacion } from './CDPFormValidacion'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import { logger } from '@/utils/logger'

interface CDPFormShadcnProps {
  onSubmit: (data: CDPFormData) => void
  onCancel: () => void
  rubros?: never[] // Deprecated - rubros se cargan internamente ahora
  loading?: boolean
  initialData?: Partial<CDPFormData>
  esEdicion?: boolean
}

const CDPFormShadcn: React.FC<CDPFormShadcnProps> = ({
  onSubmit,
  onCancel,
  loading = false,
  initialData = {},
  esEdicion = false
}) => {
  // ========== HOOKS BÁSICOS DE ESTADO ==========

  const { user } = useAuth()
  const { vigenciaActual } = useVigencia()

  // Determinar si es edición basado en initialData si no se pasa explícitamente
  const modoEdicion = esEdicion || (initialData && Object.keys(initialData).length > 0)

  const [formData, setFormData] = useState<Partial<CDPFormData>>(() => ({
    vigencia_fiscal: vigenciaActual?.anio || 0, // Usar vigencia del contexto, no del sistema
    rubro_presupuestal: 0,
    valor_solicitado: 0,
    detalles: [],
    tipo_operacion: undefined,
    objeto_gasto: '',
    responsable_presupuesto: '',
    cargo_responsable: '',
    elaborado_por: '',
    usuario_elaborador_rol: '',
    dependencia_solicitante: '',
    observaciones: '',
    dias_vigencia_cdp: 30,
    situacion_fondos: 'APROPIACION',
    responsable: '',
    created_by: '',
    empresa: '',
    codigo_bpin: '',
    nombre_bpin: '',
    ...initialData
  }))

  const [errors, setErrors] = useState<Record<string, string>>({})
  const [loadingNumero, setLoadingNumero] = useState(false)
  const [disponibilidadValida, setDisponibilidadValida] = useState(true)
  const [mensajeDisponibilidad, setMensajeDisponibilidad] = useState('')

  // ========== PASO 3A: USEMEMO (SIN USEEFFECT TODAVÍA) ==========
  const dependenciasOpciones = useMemo(() => {
    const tipo = user?.empresa?.tipo === TipoEmpresa.EICE
      ? TipoEntidadDependencias.EICE
      : TipoEntidadDependencias.ENTIDAD_PUBLICA
    const dependencias = obtenerDependenciasPorTipo(user?.empresa?.nombre, tipo)

    return dependencias.map(dependencia => ({
      value: dependencia,
      label: dependencia
    }))
  }, [user?.empresa?.tipo, user?.empresa?.nombre])

  const tipoEntidadPreset = useMemo(() => {
    if (user?.empresa?.nombre?.toLowerCase().includes('personer')) return 'PERSONERIA' as const
    return user?.empresa?.tipo === TipoEmpresa.EICE ? 'EICE' : 'PUBLICA'
  }, [user?.empresa?.tipo, user?.empresa?.nombre])

  const preset = useMemo(() => seleccionarPreset(tipoEntidadPreset), [tipoEntidadPreset])

  // ========== USEEFFECT PARA APLICAR DEFAULTS ==========

  // Actualizar formData cuando initialData cambie (modo edición)
  React.useEffect(() => {
    if (initialData && Object.keys(initialData).length > 0) {
      setFormData(prev => ({
        ...prev,
        ...initialData
      }))
    }
  }, [initialData])

  // Aplicar defaults del preset solo al montar y solo si no hay initialData
  React.useEffect(() => {
    // Solo aplicar defaults si no hay datos iniciales significativos
    const hasInitialData = initialData && Object.keys(initialData).length > 0

    if (!hasInitialData) {
      setFormData(prev => {
        const updatedData = { ...prev }
        if (!prev.situacion_fondos) {
          updatedData.situacion_fondos = preset.defaults.situacion_fondos || 'APROPIACION'
        }
        if (!prev.dias_vigencia_cdp || prev.dias_vigencia_cdp === 0) {
          updatedData.dias_vigencia_cdp = preset.defaults.dias_vigencia_cdp || 30
        }
        if (!prev.dependencia_solicitante && preset.defaults.dependencia_solicitante) {
          updatedData.dependencia_solicitante = preset.defaults.dependencia_solicitante
        }
        if (!prev.cargo_responsable && preset.defaults.cargo_responsable) {
          updatedData.cargo_responsable = preset.defaults.cargo_responsable
        }
        return updatedData
      })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []) // Solo ejecutar al montar

  // Cargar número CDP automático
  React.useEffect(() => {
    const cargarNumeroCDP = async () => {
      if (initialData.numero_cdp) return
      try {
        setLoadingNumero(true)
        const response = await cdpService.obtenerProximoNumeroCDP()
        setFormData(prev => ({
          ...prev,
          numero_cdp: response.numero_cdp
        }))
      } catch (error) {
        logger.error('Error al obtener número CDP:', error)
        const year = vigenciaActual?.anio || 0
        setFormData(prev => ({
          ...prev,
          numero_cdp: year > 0 ? `CDP-${year}-001` : 'CDP-XXX-001'
        }))
      } finally {
        setLoadingNumero(false)
      }
    }
    cargarNumeroCDP()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []) // Solo ejecutar al montar

  // ========== FUNCIONES DE VALIDACIÓN Y MANEJO ==========
  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {}

    // Campos técnicos obligatorios según normativa
    if (!formData.vigencia_fiscal || formData.vigencia_fiscal < 2020 || formData.vigencia_fiscal > 2035) {
      newErrors.vigencia_fiscal = 'Debe especificar una vigencia fiscal válida'
    }

    // Validación rubro único vs multirrubro
    const todasLasLineas = Array.isArray(formData.detalles) ? formData.detalles : []
    const lineasValidas = todasLasLineas.filter(d => d.rubro_id > 0 && d.valor > 0)
    const hayLineasValidas = lineasValidas.length > 0

    if (!hayLineasValidas) {
      if (!formData.rubro_presupuestal || formData.rubro_presupuestal === 0) {
        newErrors.rubro_presupuestal = 'Debe seleccionar un rubro o agregar líneas válidas'
      }
    } else {
      // Si hay líneas válidas, no requerir rubro_presupuestal individual
      // Validar que la suma de líneas coincida con valor_solicitado
      // IMPORTANTE: Number(linea.valor) convierte strings del backend a números antes de sumar
      const sumaLineas = Number(
        lineasValidas.reduce((acc, linea) => acc + (Number(linea.valor) || 0), 0).toFixed(2)
      )
      const valorSolicitado = Number((Number(formData.valor_solicitado) || 0).toFixed(2))

      if (Math.abs(sumaLineas - valorSolicitado) > 0.005) {
        newErrors.detalles = 'La suma de las líneas debe coincidir con el valor certificado'
      }
    }

    if (!formData.valor_solicitado || formData.valor_solicitado <= 0) {
      newErrors.valor_solicitado = 'El valor solicitado debe ser mayor a cero'
    }

    if (!formData.objeto_gasto || formData.objeto_gasto.trim().length < 10) {
      newErrors.objeto_gasto = 'El objeto del gasto debe tener al menos 10 caracteres'
    }

    if (!formData.responsable_presupuesto || formData.responsable_presupuesto.trim().length < 3) {
      newErrors.responsable_presupuesto = 'Debe indicar el responsable de presupuesto'
    }

    if (!formData.cargo_responsable || formData.cargo_responsable.trim().length < 3) {
      newErrors.cargo_responsable = 'Debe especificar el cargo del responsable'
    }

    if (!formData.dependencia_solicitante || formData.dependencia_solicitante.trim().length < 3) {
      newErrors.dependencia_solicitante = 'La dependencia solicitante es requerida'
    }

    if (!formData.situacion_fondos || formData.situacion_fondos.trim().length < 3) {
      newErrors.situacion_fondos = 'La situación de fondos es requerida'
    }

    // Validar tipo de operación - OBLIGATORIO
    if (!formData.tipo_operacion) {
      newErrors.tipo_operacion = 'El tipo de operación es obligatorio'
    }

    // Validar campos BPIN según normativa Colombia Compra Eficiente
    // OBLIGATORIO para proyectos de inversión con fuentes: SGP, Regalías, Recursos Propios (inversión)
    const fuentesRequierenBPIN = ['FF2', 'FF3', 'FF4', 'FF5', 'FF6', 'FF11'] // SGP + Regalías
    const tiposInversion = ['C4', 'C10'] // C4_OBRA_PUBLICA, C10_CONVENIOS

    const usaFuenteBPIN = lineasValidas.some(linea =>
      fuentesRequierenBPIN.includes(linea.fuente_financiacion || '')
    )

    const esInversionRecursosPropios = lineasValidas.some(linea =>
      linea.fuente_financiacion === 'FF1'
    ) && formData.tipo_operacion && tiposInversion.includes(formData.tipo_operacion)

    const requiereBPIN = usaFuenteBPIN || esInversionRecursosPropios

    if (requiereBPIN) {
      if (!formData.codigo_bpin || formData.codigo_bpin.trim().length === 0) {
        newErrors.codigo_bpin = 'El código BPIN es obligatorio para proyectos de inversión con recursos SGP, Regalías o Recursos Propios'
      }
      if (!formData.nombre_bpin || formData.nombre_bpin.trim().length < 5) {
        newErrors.nombre_bpin = 'El nombre del proyecto BPIN debe tener al menos 5 caracteres'
      }
    }

    // Validar fecha de expedición - OBLIGATORIO
    if (!formData.fecha_expedicion) {
      newErrors.fecha_expedicion = 'La fecha de expedición es obligatoria'
    }

    // Validar días de vigencia - OBLIGATORIO
    if (!formData.dias_vigencia_cdp || formData.dias_vigencia_cdp <= 0) {
      newErrors.dias_vigencia_cdp = 'Los días de vigencia deben ser mayores a cero'
    }

    // Validar que cada línea tenga fuente_financiacion y centro_costos
    lineasValidas.forEach((linea, index) => {
      if (!linea.fuente_financiacion || linea.fuente_financiacion === '__no_selection__') {
        newErrors[`detalle_${index}_fuente`] = `La fuente de financiación es obligatoria en la línea ${index + 1}`
      }
      if (!linea.centro_costos || linea.centro_costos === '__no_selection__' || linea.centro_costos === '') {
        newErrors[`detalle_${index}_centro`] = `El centro de costos es obligatorio en la línea ${index + 1}`
      }
    })

    if (!disponibilidadValida) {
      newErrors.disponibilidad = mensajeDisponibilidad || 'Disponibilidad presupuestal insuficiente'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const updateField = useCallback((field: keyof CDPFormData, value: unknown) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }))

    // Limpiar error del campo cuando se modifica (sin dependencia de errors)
    setErrors(prev => {
      if (prev[field]) {
        const newErrors = { ...prev }
        delete newErrors[field]
        return newErrors
      }
      return prev
    })
  }, [])

  const handleSubmit = () => {
    if (validateForm()) {
      onSubmit(formData as CDPFormData)
    }
  }

  // Handler para disponibilidad presupuestal
  const handleDisponibilidadChange = useCallback((valida: boolean, mensaje: string) => {
    setDisponibilidadValida(valida)
    setMensajeDisponibilidad(mensaje)

    // Limpiar error de disponibilidad si se vuelve válida
    if (valida && errors.disponibilidad) {
      setErrors(prev => {
        const newErrors = { ...prev }
        delete newErrors.disponibilidad
        return newErrors
      })
    }
  }, [errors.disponibilidad])

  // ========== PASO 3B: RETURN CON CDPFORMDATOS ==========
  return (
    <div className="w-full bg-pres-bg-card p-6">
      {/* Contenido del formulario */}
      <div className="space-y-2 px-1">
        {/* Header con botones de acción */}
        <CDPFormHeader
          onSave={handleSubmit}
          onCancel={onCancel}
          loading={loading}
        />

        {/* Datos técnicos del CDP */}
        <CDPFormDatos
          formData={formData}
          updateField={updateField}
          errors={errors}
          loadingNumero={loadingNumero}
          dependenciasOpciones={dependenciasOpciones}
          onDisponibilidadChange={handleDisponibilidadChange}
          esEdicion={modoEdicion}
        />

        {/* Validación e información adicional */}
        <CDPFormValidacion
          formData={formData}
          updateField={updateField}
          errors={errors}
        />
      </div>

      {/* Mensaje de disponibilidad presupuestal en footer */}
      {mensajeDisponibilidad && (
        <div className={`px-3 py-1.5 text-[11px] border rounded-sm mt-2 shadow-sm transition-all ${disponibilidadValida
            ? 'bg-green-50 dark:bg-green-900/20 text-green-800 dark:text-green-300 border-green-300 dark:border-green-800'
            : 'bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-300 border-red-300 dark:border-red-800'
          }`}>
          {mensajeDisponibilidad}
        </div>
      )}
    </div>
  )
}

export default CDPFormShadcn