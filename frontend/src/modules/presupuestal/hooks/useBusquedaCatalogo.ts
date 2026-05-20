/**
 * Hook personalizado para manejar la búsqueda automática en catálogos presupuestales
 * Incluye debounce, manejo de estados y auto-llenado de campos
 */

import { useState, useEffect, useRef } from 'react'
import { TipoPresupuesto } from '../shared/types/presupuestal.types'
import { rubrosService } from '../presupuesto/services/rubrosService'
import { logger } from '@/utils/logger'

interface UseBusquedaCatalogoProps {
  codigo: string
  tipoPresupuesto: TipoPresupuesto
  rubroParaEditar?: unknown
  setValue: (name: string, value: unknown) => void
  empresaInfo: {
    tipo: string
    tipoEntidad: string
  }
}

export function useBusquedaCatalogo({
  codigo,
  tipoPresupuesto,
  rubroParaEditar,
  setValue
}: UseBusquedaCatalogoProps) {
  const [buscandoCatalogo, setBuscandoCatalogo] = useState(false)
  const [catalogoEncontrado, setCatalogoEncontrado] = useState<unknown>(null)
  
  // Usar ref para mantener la función setValue sin causar re-renders
  const setValueRef = useRef(setValue)
  
  // Actualizar ref cuando setValue cambie
  useEffect(() => {
    setValueRef.current = setValue
  }, [setValue])

  // Buscar catálogo automáticamente con debounce
  useEffect(() => {
    const timeoutId = setTimeout(async () => {
      if (codigo && codigo.trim() && !rubroParaEditar) {
        const codigoLimpio = codigo.trim().replace(/\.$/, '')
        
        if (!codigoLimpio || codigo.trim().endsWith('.')) {
          setCatalogoEncontrado(null)
          return
        }
        
        setBuscandoCatalogo(true)
        try {
          const response = await rubrosService.buscarCatalogoPorCodigo(codigoLimpio, tipoPresupuesto)
          setCatalogoEncontrado(response)
          
          logger.debug('🔍 RESPUESTA CATÁLOGO INLINE:', response)
          
          if (response.success && response.encontrado && response.catalogo) {
            const catalogo = response.catalogo
            
            // Auto-llenar campos básicos usando la ref
            setValueRef.current('nombre', catalogo.nombre_cuenta || '')
            
            // Usar el TIPO REAL del catálogo (NO calcular automáticamente)
            if (catalogo.tipo && (catalogo.tipo === 'A' || catalogo.tipo === 'C')) {
              setValueRef.current('tipo', catalogo.tipo as 'A' | 'C')
            }
            
            // Usar el NIVEL REAL del catálogo (NO calcular por puntos)
            if (catalogo.nivel && catalogo.nivel > 0) {
              setValueRef.current('nivel', catalogo.nivel)
            } else {
              // Solo si el catálogo no tiene nivel, calcular por puntos como fallback
              const nivelCalculado = codigoLimpio.split('.').length
              setValueRef.current('nivel', nivelCalculado)
            }
            
            logger.debug('✅ AUTO-LLENADO INLINE ACTIVADO:', {
              codigo: codigoLimpio,
              nombre: catalogo.nombre_cuenta,
              tipo_real_catalogo: catalogo.tipo,
              nivel_real_catalogo: catalogo.nivel,
              nota: 'Usando datos REALES del catálogo, NO calculados'
            })
          }
        } catch (error: unknown) {
          logger.error('Error al buscar catálogo:', error)
          setCatalogoEncontrado(null)
          
          // Manejo mejorado de errores
          const err = error as { response?: { status?: number } }
          if (err?.response?.status === 401) {
            logger.warn('Error de autenticación en búsqueda de catálogo')
          } else if (err?.response?.status && err.response.status >= 500) {
            logger.warn('Error del servidor en búsqueda de catálogo')
          }
        } finally {
          setBuscandoCatalogo(false)
        }
      } else {
        setCatalogoEncontrado(null)
      }
    }, 500) // Debounce de 500ms

    return () => clearTimeout(timeoutId)
  }, [codigo, tipoPresupuesto, rubroParaEditar]) // Removido setValue de las dependencias

  // Limpiar indicadores al cambiar de modo
  useEffect(() => {
    setCatalogoEncontrado(null)
    setBuscandoCatalogo(false)
  }, [rubroParaEditar])

  return {
    buscandoCatalogo,
    catalogoEncontrado,
    setBuscandoCatalogo,
    setCatalogoEncontrado
  }
}