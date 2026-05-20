/**
 * Hook personalizado para manejar la lógica del formulario inline de rubros
 * Separa la lógica de estado y validación del componente principal
 */

import { useState, useEffect, useCallback, useMemo } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { TipoPresupuesto } from '../shared/types/presupuestal.types'
import type { CentroCostos } from '@/types'
import { rubrosService } from '../presupuesto/services/rubrosService'
import { catalogosContablesService } from '../catalogos-contables/services/catalogosContablesService'
import type { OpcionAutocompletado } from '../catalogos-contables/types/catalogoContable.types'
import { logger } from '@/utils/logger'

// Función para crear esquema de validación dinámico
// permitirValorCero = true cuando: presupuesto aprobado O modo post-aprobación (desaprobado para crear nuevos rubros)
const createFormSchema = (permitirValorCero: boolean = false) => {
  return z.object({
    codigo: z.string().min(1, 'Código es requerido'),
    nivel: z.number().int().min(1, 'Nivel es requerido'),
    tipo: z.enum(['A', 'C']).default('A' as const).catch('A' as const),
    nombre: z.string().min(1, 'Nombre es requerido'),
    valor: z.number().min(0, 'El valor no puede ser negativo').default(0).catch(0),
    centro_costos: z.enum(['ACU', 'ALC', 'ASE', 'ADM', 'GEN'] satisfies readonly CentroCostos[]).optional(),
    // Campos contables (requeridos para cuentas tipo C)
    cuipo: z.string().optional(),
    contabilidad_1: z.string().optional(),
    contabilidad_2: z.string().optional(),
    contraloria: z.string().optional(),
    // Crear automáticamente rubros padres faltantes
    crear_padres: z.boolean().default(true)
  }).refine((data) => {
    // Si permitirValorCero es true (presupuesto aprobado o modo post-aprobación),
    // las cuentas C pueden tener valor 0
    // Si no, las cuentas C deben tener valor > 0
    if (data.tipo === 'C' && !permitirValorCero && data.valor <= 0) {
      return false;
    }
    return true;
  }, {
    message: permitirValorCero 
      ? "Valor válido para cuenta tipo C (valor 0 permitido para nuevos rubros)"
      : "Las cuentas tipo C deben tener un valor mayor a 0",
    path: ["valor"]
  }).refine((data) => {
    // Validación: Cuentas tipo C DEBEN tener contabilidad_1
    if (data.tipo === 'C' && (!data.contabilidad_1 || data.contabilidad_1.trim() === '')) {
      return false;
    }
    return true;
  }, {
    message: "Las cuentas tipo C requieren el campo Contabilidad 1",
    path: ["contabilidad_1"]
  }).refine((data) => {
    // Validación: Cuentas tipo C DEBEN tener contabilidad_2
    if (data.tipo === 'C' && (!data.contabilidad_2 || data.contabilidad_2.trim() === '')) {
      return false;
    }
    return true;
  }, {
    message: "Las cuentas tipo C requieren el campo Contabilidad 2",
    path: ["contabilidad_2"]
  }).refine((data) => {
    // Validación: Cuentas tipo C DEBEN tener contraloria
    if (data.tipo === 'C' && (!data.contraloria || data.contraloria.trim() === '')) {
      return false;
    }
    return true;
  }, {
    message: "Las cuentas tipo C requieren el campo Contraloría",
    path: ["contraloria"]
  })
}

// Tipos para el hook
interface CatalogoEncontrado {
  encontrado: boolean
  catalogo?: {
    definicion?: string
    soporte_legal?: string
  }
}

export interface RubroParaEditar {
  id: number
  codigo?: string
  codigo_completo?: string
  nombre_cuenta?: string
  descripcion?: string
  tipo?: 'A' | 'C'
  nivel?: number | string
  presupuesto_inicial?: string | number
  centro_costos?: CentroCostos
  cuipo?: string
  contabilidad_1?: string
  contabilidad_2?: string
  contraloria?: string
}

// Tipo base del formulario
export type FormData = z.infer<ReturnType<typeof createFormSchema>>

interface UseFormularioRubroInlineProps {
  tipoPresupuesto: TipoPresupuesto
  codigoPadre?: string
  rubroParaEditar?: RubroParaEditar
  onGuardar: () => void
  onCancelar: () => void
  estaAprobado?: (tipo: TipoPresupuesto, vigencia: number) => boolean
  estaModoPostAprobacion?: (tipo: TipoPresupuesto, vigencia: number) => boolean
}

export function useFormularioRubroInline({
  tipoPresupuesto,
  codigoPadre = '',
  rubroParaEditar,
  onGuardar,
  onCancelar,
  estaAprobado,
  estaModoPostAprobacion
}: UseFormularioRubroInlineProps) {
  const { user } = useAuth()
  const { vigenciaActual } = useVigenciaContext()
  // Extraer el número de vigencia si es un objeto, de lo contrario usar null
  const vigenciaNumber = vigenciaActual && typeof vigenciaActual === 'object' ? vigenciaActual.anio : null
  const [guardando, setGuardando] = useState(false)
  
  // Estado para autocompletado de campos contables
  const [sugerenciasContabilidad1, setSugerenciasContabilidad1] = useState<OpcionAutocompletado[]>([])
  const [sugerenciasContabilidad2, setSugerenciasContabilidad2] = useState<OpcionAutocompletado[]>([])
  const [prefijosContraloria, setPrefijosContraloria] = useState<OpcionAutocompletado[]>([])
  const [cargandoSugerencias, setCargandoSugerencias] = useState(false)

  // Memoizar empresaInfo para evitar ciclos infinitos de re-renders
  const empresaInfo = useMemo(() => ({
    // Acceder a user.empresa que es un objeto con propiedad tipo
    tipo: user?.empresa?.tipo === 'EICE' ? 'EICE' : 'CCPET',
    tipoEntidad: user?.empresa?.tipo === 'EICE' ? 'EICE' : 'PUBLICA'
  }), [user?.empresa?.tipo])

  // Verificar si el presupuesto está aprobado o en modo post-aprobación (usando props del padre)
  const presupuestoAprobado = vigenciaNumber && estaAprobado ? estaAprobado(tipoPresupuesto, vigenciaNumber) : false
  const modoPostAprobacion = vigenciaNumber && estaModoPostAprobacion ? estaModoPostAprobacion(tipoPresupuesto, vigenciaNumber) : false
  
  // Permitir valor 0 si el presupuesto está aprobado O está en modo post-aprobación
  const permitirValorCero = presupuestoAprobado || modoPostAprobacion

  // Crear esquema dinámico basado en el estado de aprobación
  const FormSchema = createFormSchema(permitirValorCero)

  const form = useForm<FormData>({
    // @ts-expect-error - Zod schema with .default() and .catch() produces optional types, but at runtime they provide defaults
    resolver: zodResolver(FormSchema),
    mode: 'onChange',
    defaultValues: {
      codigo: '',
      nivel: 1,
      tipo: 'A' as const,
      nombre: '',
      valor: 0,
      centro_costos: undefined,
      cuipo: '',
      contabilidad_1: '',
      contabilidad_2: '',
      contraloria: ''
    }
  })

  const { register, handleSubmit, watch, setValue, reset, control, formState: { errors } } = form

  // Watchers para campos específicos
  const codigo = watch('codigo')
  const tipo = watch('tipo')

  // Calcular codigo_cuipo automáticamente (código sin puntos)
  useEffect(() => {
    if (codigo) {
      const cuipo = codigo.replace(/\./g, '') // Quitar todos los puntos
      logger.debug(`🔢 CODIGO_CUIPO CALCULADO: "${codigo}" → "${cuipo}"`)
      // No usamos setValue aquí porque codigo_cuipo se calcula al guardar
    }
  }, [codigo])

  // Inicializar formulario basado en modo (crear/editar)
  useEffect(() => {
    if (rubroParaEditar) {
      // Modo edición - cargar datos del rubro
      const codigoFinal = rubroParaEditar.codigo_completo || rubroParaEditar.codigo || ''
      const nombreFinal = rubroParaEditar.nombre_cuenta || rubroParaEditar.descripcion || ''
      const tipoFinal = (rubroParaEditar.tipo === 'A' || rubroParaEditar.tipo === 'C') ? rubroParaEditar.tipo : 'C'
      const nivelFinal = rubroParaEditar.nivel ? parseInt(String(rubroParaEditar.nivel)) || (codigoFinal.split('.').length) : (codigoFinal.split('.').length)
      
      // Convertir valor a número correctamente
      let valorFinal = 0
      if (rubroParaEditar.presupuesto_inicial) {
        if (typeof rubroParaEditar.presupuesto_inicial === 'string') {
          valorFinal = parseFloat(rubroParaEditar.presupuesto_inicial) || 0
        } else {
          valorFinal = Number(rubroParaEditar.presupuesto_inicial) || 0
        }
      }
      
      const formValues: Partial<FormData> = {
        codigo: codigoFinal,
        nombre: nombreFinal,
        tipo: tipoFinal as 'A' | 'C',
        nivel: nivelFinal,
        valor: valorFinal,
        cuipo: rubroParaEditar.cuipo || '',
        contabilidad_1: rubroParaEditar.contabilidad_1 || '',
        contabilidad_2: rubroParaEditar.contabilidad_2 || '',
        contraloria: rubroParaEditar.contraloria || ''
      }
      
      // Centro de costos para EICE
      if (empresaInfo.tipoEntidad === 'EICE') {
        formValues.centro_costos = rubroParaEditar.centro_costos || undefined
      }
      
      // Resetear formulario con valores del rubro
      setTimeout(() => {
        reset(formValues)
        logger.debug('🔄 FORMULARIO RESETEADO CON VALORES:', formValues)
      }, 0)
      
    } else if (codigoPadre) {
      // Crear sub-rubro
      setValue('codigo', codigoPadre + '.')
      setValue('nivel', codigoPadre.split('.').length + 1)
      setValue('tipo', 'A')
      setValue('nombre', '')
      setValue('valor', 0)
      if (empresaInfo.tipoEntidad === 'EICE') {
        setValue('centro_costos', undefined)
      }
    } else {
      // Crear rubro nuevo (raíz)
      setValue('codigo', '')
      setValue('nivel', 1)
      setValue('tipo', 'A')
      setValue('nombre', '')
      setValue('valor', 0)
      if (empresaInfo.tipoEntidad === 'EICE') {
        setValue('centro_costos', undefined)
      }
    }
  }, [rubroParaEditar, codigoPadre, setValue, empresaInfo.tipoEntidad, reset])

  // Limpiar valor cuando tipo es Auxiliar (solo si no está editando)
  useEffect(() => {
    if (tipo === 'A' && !rubroParaEditar) {
      setValue('valor', 0)
    }
  }, [tipo, setValue, rubroParaEditar])

  // Función para manejar el guardado
  const handleGuardarRubro = async (data: FormData, catalogoEncontrado: CatalogoEncontrado) => {
    setGuardando(true)
    
    try {
      if (rubroParaEditar) {
        // Modo edición
        const datosActualizacion: {
          tipo: 'A' | 'C'
          presupuesto_inicial: number
          centro_costos?: string
          contabilidad_1?: string
          contabilidad_2?: string
          contraloria?: string
        } = {
          tipo: data.tipo,
          presupuesto_inicial: data.tipo === 'C' ? data.valor : 0,
        }
        
        // Solo agregar centro_costos si es EICE
        if (empresaInfo.tipoEntidad === 'EICE') {
          datosActualizacion.centro_costos = data.centro_costos || undefined
        }
        
        // SIEMPRE enviar campos contables (el backend convierte '' a null)
        datosActualizacion.contabilidad_1 = data.contabilidad_1 || ''
        datosActualizacion.contabilidad_2 = data.contabilidad_2 || ''
        datosActualizacion.contraloria = data.contraloria || ''
        
        logger.debug('🔧 DATOS DE ACTUALIZACIÓN ENVIADOS (EDICIÓN):', {
          rubro_id: rubroParaEditar.id,
          datos_actualizacion: datosActualizacion,
          tipo_entidad: empresaInfo.tipoEntidad,
          valores_formulario: {
            contabilidad_1: data.contabilidad_1,
            contabilidad_2: data.contabilidad_2,
            contraloria: data.contraloria
          }
        })
        
        await rubrosService.actualizarRubro(rubroParaEditar.id, datosActualizacion, tipoPresupuesto)
        toast.success('Rubro actualizado exitosamente')
      } else {
        // Modo creación - siempre usar el método simple
        const datosCompletos: Record<string, unknown> = {
          codigo_completo: data.codigo,  // ✅ CORREGIDO: usar codigo_completo en lugar de codigo
          tipo_presupuesto: tipoPresupuesto,
          nombre_cuenta: data.nombre,     // ✅ CORREGIDO: usar nombre_cuenta en lugar de descripcion
          tipo: data.tipo,
          presupuesto_inicial: data.tipo === 'C' ? data.valor : 0,
          centro_costos: empresaInfo.tipoEntidad === 'EICE' ? data.centro_costos : undefined,

          // ✅ CAMPOS REQUERIDOS POR EL BACKEND
          vigencia: vigenciaNumber,  // Backend requiere vigencia para crear rubro
          nivel: data.nivel,         // Backend requiere nivel del árbol presupuestal

          // ✅ CODIGO_CUIPO: Calculado automáticamente (código sin puntos)
          codigo_cuipo: data.codigo.replace(/\./g, ''),
          
          // ✅ CAMPOS CONTABLES (obligatorios para tipo C en aprobación)
          cuipo: data.codigo.replace(/\./g, ''),
          contabilidad_1: data.contabilidad_1 || '',
          contabilidad_2: data.contabilidad_2 || '',
          contraloria: data.contraloria || '',

          // ✅ CREAR PADRES AUTOMÁTICAMENTE
          crear_padres: data.crear_padres,

          // ✅ CAMPOS CRÍTICOS DE ESTADO DE APROBACIÓN
          // Usar permitirValorCero que considera tanto presupuestoAprobado como modoPostAprobacion
          presupuesto_aprobado: permitirValorCero,
          creado_post_aprobacion: permitirValorCero, // Si está aprobado O en modo post-aprobación
        }

        logger.debug('📤 DATOS ENVIADOS AL CREAR RUBRO:', {
          codigo_completo: datosCompletos.codigo_completo,
          nombre_cuenta: datosCompletos.nombre_cuenta,
          tipo: datosCompletos.tipo,
          valor: datosCompletos.presupuesto_inicial,
          presupuesto_aprobado: datosCompletos.presupuesto_aprobado,
          creado_post_aprobacion: datosCompletos.creado_post_aprobacion,
          campos_contables: {
            contabilidad_1: datosCompletos.contabilidad_1,
            contabilidad_2: datosCompletos.contabilidad_2,
            contraloria: datosCompletos.contraloria,
            cuipo: datosCompletos.cuipo
          },
          data_form_original: {
            contabilidad_1: data.contabilidad_1,
            contabilidad_2: data.contabilidad_2,
            contraloria: data.contraloria
          }
        })

        // Incluir datos del catálogo si existe
        if (catalogoEncontrado?.encontrado && catalogoEncontrado.catalogo) {
          const catalogo = catalogoEncontrado.catalogo
          Object.assign(datosCompletos, {
            definicion: catalogo.definicion || '',
            soporte_legal: catalogo.soporte_legal || ''
          })
        }
      
        const resultado = await rubrosService.crearRubroPersonalizado(datosCompletos)
        logger.debug('✅ RUBRO CREADO - RESPUESTA:', resultado)
        
        let mensaje = 'Rubro creado exitosamente'
        if (catalogoEncontrado?.encontrado) {
          mensaje += ` - Auto-llenado desde catálogo ${empresaInfo.tipo}`
        }
        
        toast.success(mensaje)
      }
      
      onGuardar()
      
    } catch (error) {
      // Intentar extraer el mensaje del backend (formato: { error: "..." } o { detail: "..." })
      const axiosData = (error as { response?: { data?: { error?: string; detail?: string } } } | null)?.response?.data
      const errorMessage = axiosData?.error || axiosData?.detail || (error instanceof Error ? error.message : 'Error desconocido')
      logger.error('Error al procesar rubro:', error)
      toast.error('Error al procesar rubro', {
        description: errorMessage
      })
    } finally {
      setGuardando(false)
    }
  }

  // Función de autocompletado para campos contables
  const buscarSugerencias = useCallback(async (campo: 'contabilidad_1' | 'contabilidad_2', busqueda: string) => {
    if (!busqueda || busqueda.length < 2) {
      if (campo === 'contabilidad_1') {
        setSugerenciasContabilidad1([])
      } else {
        setSugerenciasContabilidad2([])
      }
      return
    }

    try {
      setCargandoSugerencias(true)
      const sugerencias = await catalogosContablesService.obtenerAutocompletado({
        tipo_presupuesto: tipoPresupuesto,
        campo,
        busqueda
      })
      
      if (campo === 'contabilidad_1') {
        setSugerenciasContabilidad1(sugerencias)
      } else {
        setSugerenciasContabilidad2(sugerencias)
      }
    } catch (error) {
      logger.error('Error buscando sugerencias:', error)
      // Limpiar sugerencias en caso de error
      if (campo === 'contabilidad_1') {
        setSugerenciasContabilidad1([])
      } else {
        setSugerenciasContabilidad2([])
      }
    } finally {
      setCargandoSugerencias(false)
    }
  }, [tipoPresupuesto])

  // Cargar prefijos de contraloría al montar el componente
  useEffect(() => {
    const cargarPrefijosContraloria = async () => {
      try {
        const prefijos = await catalogosContablesService.obtenerPrefijosContraloria({
          tipo_presupuesto: tipoPresupuesto
        })
        setPrefijosContraloria(prefijos)
        logger.debug(`📋 Prefijos de contraloría cargados para ${tipoPresupuesto}:`, prefijos.length)
      } catch (error) {
        logger.error('Error cargando prefijos de contraloría:', error)
        setPrefijosContraloria([])
      }
    }

    cargarPrefijosContraloria()
  }, [tipoPresupuesto])

  // Manejar selección de prefijo de contraloría y construir código completo
  const handlePrefijoContraloriaSeleccionado = useCallback((prefijoSeleccionado: string) => {
    if (!prefijoSeleccionado || !codigo) return

    // Construir código completo: PREFIJO.CODIGO_RUBRO
    const codigoCompleto = `${prefijoSeleccionado}.${codigo.trim()}`
    setValue('contraloria', codigoCompleto)
    
    logger.debug(`🏛️ Código de contraloría construido: "${prefijoSeleccionado}" + "${codigo}" = "${codigoCompleto}"`)
  }, [codigo, setValue])

  return {
    // Form controls
    form,
    register,
    handleSubmit,
    watch,
    setValue,
    control,
    errors,
    
    // State
    guardando,
    // Exportar permitirValorCero como presupuestoAprobado para compatibilidad con UI
    // Esto hace que el mensaje "Valor 0 permitido" se muestre tanto cuando está
    // aprobado como cuando está en modo post-aprobación
    presupuestoAprobado: permitirValorCero,
    
    // Data
    empresaInfo,
    codigo,
    tipo,
    
    // Handlers
    handleGuardarRubro,
    onCancelar,
    
    // Autocompletado
    buscarSugerencias,
    sugerenciasContabilidad1,
    sugerenciasContabilidad2,
    cargandoSugerencias,
    
    // Contraloría
    prefijosContraloria,
    handlePrefijoContraloriaSeleccionado
  }
}