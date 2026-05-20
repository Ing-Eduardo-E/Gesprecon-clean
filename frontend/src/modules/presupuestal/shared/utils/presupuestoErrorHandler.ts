/**
 * Utilidad para manejar errores presupuestales comunes
 * Detecta errores específicos del backend y proporciona mensajes amigables
 */
import { logger } from '@/utils/logger'

export interface ErrorPresupuestalInfo {
  esErrorPresupuestal: boolean
  tipo: 'PRESUPUESTO_NO_APROBADO' | 'SALDO_INSUFICIENTE' | 'VIGENCIA_INVALIDA' | 'OTRO'
  mensajeOriginal: string
  mensajeAmigable: string
  solucion?: string
  accionRequerida?: string
}

/**
 * Analiza un error del backend y determina si es un error presupuestal conocido
 */
export function analizarErrorPresupuestal(error: unknown): ErrorPresupuestalInfo {
  logger.debug('🔍 [analizarErrorPresupuestal] Iniciando análisis de error:', error)
  
  const err = error as { 
    response?: { 
      data?: string | string[] | { [key: string]: unknown } 
    }
    message?: string 
  }

  let mensajeOriginal = ''
  
  // Extraer el mensaje de error
  if (err?.response?.data) {
    const errorData = err.response.data
    logger.debug('🔍 [analizarErrorPresupuestal] errorData encontrado:', errorData)
    
    if (Array.isArray(errorData)) {
      mensajeOriginal = errorData.join(', ')
      logger.debug('🔍 [analizarErrorPresupuestal] errorData es array, mensaje:', mensajeOriginal)
    } else if (typeof errorData === 'string') {
      mensajeOriginal = errorData
      logger.debug('🔍 [analizarErrorPresupuestal] errorData es string, mensaje:', mensajeOriginal)
    } else if (typeof errorData === 'object') {
      // Buscar el primer mensaje de error
      const firstError = Object.values(errorData).find(v => v)
      if (Array.isArray(firstError)) {
        mensajeOriginal = firstError.join(', ')
      } else if (typeof firstError === 'string') {
        mensajeOriginal = firstError
      } else {
        mensajeOriginal = JSON.stringify(errorData)
      }
      logger.debug('🔍 [analizarErrorPresupuestal] errorData es object, mensaje:', mensajeOriginal)
    }
  } else if (err?.message) {
    mensajeOriginal = err.message
    logger.debug('🔍 [analizarErrorPresupuestal] Usando err.message:', mensajeOriginal)
  }

  logger.debug('🔍 [analizarErrorPresupuestal] mensajeOriginal final:', mensajeOriginal)

  // Detectar tipo de error presupuestal
  const mensajeLower = mensajeOriginal.toLowerCase()
  logger.debug('🔍 [analizarErrorPresupuestal] mensajeLower:', mensajeLower)

  // 1. Error de presupuesto no aprobado
  if (
    mensajeLower.includes('presupuesto') && 
    (mensajeLower.includes('no está aprobado') || mensajeLower.includes('no esta aprobado'))
  ) {
    logger.debug('✅ [analizarErrorPresupuestal] Detectado error de PRESUPUESTO_NO_APROBADO')
    
    // Extraer año de vigencia si está en el mensaje
    const matchVigencia = mensajeOriginal.match(/vigencia\s+(\d{4})/i)
    const vigencia = matchVigencia ? matchVigencia[1] : 'actual'
    
    // Extraer tipo de presupuesto (GASTOS o INGRESOS)
    const matchTipo = mensajeOriginal.match(/(GASTOS|INGRESOS)/i)
    const tipoPresupuesto = matchTipo ? matchTipo[1] : 'presupuesto'

    return {
      esErrorPresupuestal: true,
      tipo: 'PRESUPUESTO_NO_APROBADO',
      mensajeOriginal,
      mensajeAmigable: `⚠️ Presupuesto de ${tipoPresupuesto} no aprobado`,
      solucion: `Para crear documentos presupuestales, primero debe aprobar el presupuesto de ${tipoPresupuesto} de la vigencia ${vigencia}.`,
      accionRequerida: `Vaya a: Presupuestal → Rubros Presupuestales → Aprobar Presupuesto`
    }
  }

  // 2. Error de saldo insuficiente
  if (
    mensajeLower.includes('saldo insuficiente') ||
    mensajeLower.includes('disponible') && mensajeLower.includes('solicitado')
  ) {
    return {
      esErrorPresupuestal: true,
      tipo: 'SALDO_INSUFICIENTE',
      mensajeOriginal,
      mensajeAmigable: '💰 Saldo presupuestal insuficiente',
      solucion: 'El rubro seleccionado no tiene saldo disponible suficiente para esta operación.',
      accionRequerida: 'Verifique el saldo disponible del rubro o solicite una modificación presupuestal.'
    }
  }

  // 3. Error de vigencia inválida
  if (mensajeLower.includes('vigencia') && (mensajeLower.includes('inválida') || mensajeLower.includes('invalida'))) {
    return {
      esErrorPresupuestal: true,
      tipo: 'VIGENCIA_INVALIDA',
      mensajeOriginal,
      mensajeAmigable: '📅 Vigencia fiscal inválida',
      solucion: 'La vigencia fiscal seleccionada no es válida o no está configurada.',
      accionRequerida: 'Verifique la vigencia fiscal activa en la configuración de la empresa.'
    }
  }

  // Error genérico - mejorar manejo de errores de validación por campo (DRF)
  logger.debug('⚠️ [analizarErrorPresupuestal] No se detectó error presupuestal específico, retornando OTRO')
  
  // Si es un objeto con múltiples campos de error (formato DRF validation errors)
  let mensajeFinal = mensajeOriginal
  if (err?.response?.data && typeof err.response.data === 'object' && !Array.isArray(err.response.data)) {
    const errorData = err.response.data as Record<string, unknown>
    const camposConError = Object.entries(errorData)
      .filter(([, v]) => v !== null && v !== undefined)
      .map(([campo, valor]) => {
        const msg = Array.isArray(valor) ? valor.join(', ') : String(valor)
        return `• ${campo}: ${msg}`
      })
    if (camposConError.length > 0) {
      mensajeFinal = camposConError.join('\n')
    }
  }
  
  return {
    esErrorPresupuestal: false,
    tipo: 'OTRO',
    mensajeOriginal: mensajeFinal,
    mensajeAmigable: mensajeFinal || 'Error desconocido'
  }
}

/**
 * Formatea el mensaje de error para mostrar al usuario
 */
export function formatearMensajeError(errorInfo: ErrorPresupuestalInfo): {
  titulo: string
  mensaje: string
  descripcion?: string
} {
  logger.debug('🔍 [formatearMensajeError] Formateando error:', errorInfo)
  
  if (!errorInfo.esErrorPresupuestal) {
    logger.debug('🔍 [formatearMensajeError] No es error presupuestal, usando formato genérico')
    return {
      titulo: 'Error',
      mensaje: errorInfo.mensajeAmigable
    }
  }

  logger.debug('🔍 [formatearMensajeError] Es error presupuestal, usando formato específico')
  return {
    titulo: errorInfo.mensajeAmigable,
    mensaje: errorInfo.solucion || errorInfo.mensajeOriginal,
    descripcion: errorInfo.accionRequerida
  }
}