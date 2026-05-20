import { useState, useEffect, useCallback, useMemo } from 'react'
import { DisponibilidadService, type VerificacionDisponibilidad } from '../services/disponibilidadService'
import type { FuenteFinanciacionCDP } from '../types/cdp.types'

export interface CDPLinea {
  rubro_id: number
  valor: number
  fuente_financiacion?: FuenteFinanciacionCDP
  centro_costos?: string
}

export interface VerificacionLinea {
  disponible: boolean
  mensaje: string
}

interface UseCDPLineasProps {
  lineas: CDPLinea[]
  valorCertificado: number
  onLineasChange: (lineas: CDPLinea[]) => void
  onValorCertificadoChange?: (valor: number) => void
}

export const useCDPLineas = ({ 
  lineas, 
  valorCertificado, 
  onLineasChange,
  onValorCertificadoChange 
}: UseCDPLineasProps) => {
  const [verificaciones, setVerificaciones] = useState<Record<number, VerificacionLinea>>({})
  const [verificando, setVerificando] = useState<Record<number, boolean>>({})

  // Cálculos derivados
  const totalLineas = useMemo(() => 
    lineas.reduce((acc, l) => acc + (Number(l.valor) || 0), 0), 
    [lineas]
  )

  const diferencia = useMemo(() => 
    totalLineas - valorCertificado, 
    [totalLineas, valorCertificado]
  )

  const balanceado = useMemo(() => 
    Math.abs(diferencia) < 0.01, 
    [diferencia]
  )

  const lineasConProblemas = useMemo(() =>
    Object.values(verificaciones).filter(v => !v.disponible).length,
    [verificaciones]
  )

  // Crear una clave estable para las dependencias del useEffect
  const lineasKey = useMemo(() => 
    lineas.map(l => `${l.rubro_id}-${l.valor}`).join('|'),
    [lineas]
  )

  // Agregar línea
  const agregarLinea = useCallback(() => {
    const nuevaLinea: CDPLinea = { 
      rubro_id: 0, 
      valor: 0 
    }
    onLineasChange([...lineas, nuevaLinea])
  }, [lineas, onLineasChange])

  // Eliminar línea
  const eliminarLinea = useCallback((index: number) => {
    const nuevasLineas = lineas.filter((_, i) => i !== index)
    onLineasChange(nuevasLineas)
    
    // Limpiar verificaciones de índices posteriores
    const nuevasVerificaciones = { ...verificaciones }
    delete nuevasVerificaciones[index]
    
    // Reindexar verificaciones
    const verificacionesReindexadas: Record<number, VerificacionLinea> = {}
    Object.entries(nuevasVerificaciones).forEach(([idx, verif]) => {
      const oldIndex = parseInt(idx)
      if (oldIndex < index) {
        verificacionesReindexadas[oldIndex] = verif
      } else if (oldIndex > index) {
        verificacionesReindexadas[oldIndex - 1] = verif
      }
    })
    
    setVerificaciones(verificacionesReindexadas)
  }, [lineas, verificaciones, onLineasChange])

  // Actualizar línea
  const actualizarLinea = useCallback((index: number, cambio: Partial<CDPLinea>) => {
    const nuevasLineas = lineas.map((l, i) => 
      i === index ? { ...l, ...cambio } : l
    )
    onLineasChange(nuevasLineas)
  }, [lineas, onLineasChange])

  // Auto-sincronizar valor certificado cuando hay líneas y está vacío
  useEffect(() => {
    if (lineas.length > 0 && (!valorCertificado || valorCertificado === 0) && onValorCertificadoChange) {
      onValorCertificadoChange(Number(totalLineas.toFixed(2)))
    }
  }, [totalLineas, valorCertificado, lineas.length, onValorCertificadoChange])

  // Verificación de disponibilidad por línea
  useEffect(() => {
    let cancelado = false

    const verificarDisponibilidad = async () => {
      const resultados: Record<number, VerificacionLinea> = {}
      const verificandoState: Record<number, boolean> = {}

      // Inicializar estado de verificando
      for (let i = 0; i < lineas.length; i++) {
        const linea = lineas[i]
        if (linea.rubro_id && linea.valor && linea.valor > 0) {
          verificandoState[i] = true
        }
      }
      
      setVerificando(verificandoState)

      // Verificar cada línea
      for (let i = 0; i < lineas.length; i++) {
        if (cancelado) break

        const linea = lineas[i]
        if (linea.rubro_id && linea.valor && linea.valor > 0) {
          try {
            const verificacion: VerificacionDisponibilidad = await DisponibilidadService.verificarDisponibilidadCDP(
              linea.rubro_id, 
              linea.valor
            )
            
            if (!cancelado) {
              resultados[i] = {
                disponible: verificacion.verificacion.disponible,
                mensaje: verificacion.verificacion.mensaje
              }
            }
          } catch {
            if (!cancelado) {
              resultados[i] = {
                disponible: false,
                mensaje: 'Error al verificar disponibilidad'
              }
            }
          }
        }
        
        // Actualizar estado de verificando para esta línea
        if (!cancelado) {
          setVerificando(prev => ({
            ...prev,
            [i]: false
          }))
        }
      }

      if (!cancelado) {
        setVerificaciones(resultados)
      }
    }

    verificarDisponibilidad()

    return () => {
      cancelado = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lineasKey])

  return {
    // Estado
    verificaciones,
    verificando,
    
    // Cálculos
    totalLineas,
    diferencia,
    balanceado,
    lineasConProblemas,
    
    // Acciones
    agregarLinea,
    eliminarLinea,
    actualizarLinea
  }
}