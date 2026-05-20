/**
 * Hook para gestión de rubros presupuestales
 */

import { useState, useCallback } from 'react'
import { toast } from 'sonner'
import rubrosService from '../presupuesto/services/rubrosService'
import { logger } from '@/utils/logger'
import type { 
  BusquedaCatalogoResponse, 
  CrearRubroData, 
  RubroPresupuestal,
  TipoPresupuesto 
} from '../shared/types/presupuestal.types'

export interface UseRubrosReturn {
  // Estado de búsqueda
  buscandoCatalogo: boolean
  catalogoEncontrado: BusquedaCatalogoResponse | null
  
  // Estado de creación
  creandoRubro: boolean
  rubroCreado: RubroPresupuestal | null
  
  // Funciones
  buscarCatalogo: (codigo: string, tipoPresupuesto: TipoPresupuesto) => Promise<void>
  crearRubro: (data: CrearRubroData) => Promise<boolean>
  crearRubroConPadres: (data: CrearRubroData) => Promise<boolean>
  limpiarBusqueda: () => void
  limpiarCreacion: () => void
}

export function useRubros(): UseRubrosReturn {
  // Estados de búsqueda
  const [buscandoCatalogo, setBuscandoCatalogo] = useState(false)
  const [catalogoEncontrado, setCatalogoEncontrado] = useState<BusquedaCatalogoResponse | null>(null)
  
  // Estados de creación
  const [creandoRubro, setCreandoRubro] = useState(false)
  const [rubroCreado, setRubroCreado] = useState<RubroPresupuestal | null>(null)

  /**
   * Busca información de un catálogo por código
   */
  const buscarCatalogo = useCallback(async (codigo: string, tipoPresupuesto: TipoPresupuesto) => {
    if (!codigo.trim()) {
      setCatalogoEncontrado(null)
      return
    }

    setBuscandoCatalogo(true)
    
    try {
      const resultado = await rubrosService.buscarCatalogoPorCodigo(codigo, tipoPresupuesto)
      setCatalogoEncontrado(resultado)
      
      if (!resultado.success) {
        toast.warning(resultado.error || 'Catálogo no encontrado', {
          description: `No se encontró el código ${codigo} en ${resultado.tipo_entidad} - ${resultado.tipo_presupuesto}`
        })
      }
    } catch (error: unknown) {
      logger.error('Error al buscar catálogo:', error)
      
      const err = error as { response?: { data?: { error?: string } } }
      const mensaje = err.response?.data?.error || 'Error al buscar catálogo'
      toast.error('Error de búsqueda', {
        description: mensaje
      })
      
      setCatalogoEncontrado({
        success: false,
        error: mensaje
      })
    } finally {
      setBuscandoCatalogo(false)
    }
  }, [])

  /**
   * Crea un rubro basado en catálogo oficial
   */
  const crearRubro = useCallback(async (data: CrearRubroData): Promise<boolean> => {
    setCreandoRubro(true)
    
    try {
      const resultado = await rubrosService.crearRubroIndividual(data)
      setRubroCreado(resultado.rubro)
      
      toast.success('Rubro creado exitosamente', {
        description: `${resultado.rubro.codigo_completo} - ${resultado.rubro.nombre_cuenta}`
      })
      
      return true
    } catch (error: unknown) {
      logger.error('Error al crear rubro:', error)
      
      const err = error as { response?: { data?: { error?: string } } }
      const mensaje = err.response?.data?.error || 'Error al crear rubro'
      toast.error('Error al crear rubro', {
        description: mensaje
      })
      
      return false
    } finally {
      setCreandoRubro(false)
    }
  }, [])

  /**
   * Limpia el estado de búsqueda
   */
  const limpiarBusqueda = useCallback(() => {
    setCatalogoEncontrado(null)
  }, [])

  /**
   * Limpia el estado de creación
   */
  const limpiarCreacion = useCallback(() => {
    setRubroCreado(null)
  }, [])

  /**
   * Crea un rubro con padres automáticos
   */
  const crearRubroConPadres = useCallback(async (data: CrearRubroData): Promise<boolean> => {
    setCreandoRubro(true)
    
    try {
      const response = await rubrosService.crearRubroConPadres(data)
      
      if (response.rubros_creados && response.rubros_creados.length > 0) {
        // Usar el último rubro creado (el más específico) como resultado
        setRubroCreado(response.rubros_creados[response.rubros_creados.length - 1])
        
        toast.success(`${response.message} (${response.rubros_creados.length} rubros creados)`)
        return true
      }
      
      return false
    } catch (error: unknown) {
      logger.error('Error al crear rubro con padres:', error)
      
      const err = error as { response?: { data?: { error?: string } } }
      toast.error(err.response?.data?.error || 'Error al crear el rubro')
      
      return false
    } finally {
      setCreandoRubro(false)
    }
  }, [])

  return {
    buscandoCatalogo,
    catalogoEncontrado,
    creandoRubro,
    rubroCreado,
    buscarCatalogo,
    crearRubro,
    crearRubroConPadres,
    limpiarBusqueda,
    limpiarCreacion
  }
}

export default useRubros