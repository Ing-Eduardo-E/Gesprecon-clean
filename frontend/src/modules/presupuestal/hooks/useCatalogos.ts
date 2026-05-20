/**
 * Hook personalizado para manejo de catálogos presupuestales
 * Integra con React Query para cache y estado
 */

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { catalogosService } from '../services/catalogosService'
import { 
  TipoEmpresa, 
  TipoPresupuesto
} from '../shared/types/presupuestal.types'
import type { EstadoCarga } from '../shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

/**
 * Hook principal para obtener catálogos
 */
export function useCatalogos(tipoPresupuesto: TipoPresupuesto) {
  const { user } = useAuth()
  const [estado, setEstado] = useState<EstadoCarga>({
    cargando: true,
    error: null,
    datos: [],
    total: 0
  })
  
  // Determinar tipo de empresa del usuario
  const tipoEmpresa = user?.empresa?.tipo as TipoEmpresa || TipoEmpresa.ENTIDAD_PUBLICA
  
  // Obtener token de manera más confiable
  const getToken = () => {
    return localStorage.getItem('access_token') || 
           localStorage.getItem('accessToken') || 
           localStorage.getItem('token') ||
           sessionStorage.getItem('access_token') ||
           sessionStorage.getItem('accessToken') ||
           sessionStorage.getItem('token')
  }
  
  const hasValidToken = !!getToken()
  
  // Solo log en desarrollo
  if (process.env.NODE_ENV === 'development') {
    logger.debug('📈 Hook useCatalogos inicializado:', {
      tipoPresupuesto,
      tipoEmpresa,
      userEmail: user?.email,
      userCompany: user?.empresa?.nombre,
      hasToken: hasValidToken,
      enabled: !!user && !!user.empresa && hasValidToken
    })
  }
  
  // Query para obtener catálogos
  const {
    data: catalogosData,
    isLoading,
    error,
    refetch
  } = useQuery({
    queryKey: ['catalogos', tipoEmpresa, tipoPresupuesto],
    queryFn: async () => {
      if (process.env.NODE_ENV === 'development') {
        logger.debug('🔄 Ejecutando queryFn para catálogos:', {
          tipoEmpresa,
          tipoPresupuesto,
          timestamp: new Date().toISOString(),
          hasToken: hasValidToken
        })
      }
      
      const result = await catalogosService.obtenerCatalogos(tipoEmpresa, tipoPresupuesto)
      
      if (process.env.NODE_ENV === 'development') {
        logger.debug('✅ QueryFn completada exitosamente:', {
          totalResults: result.results?.length || 0,
          totalRegistros: result.meta?.total_registros || 0,
          tipoEmpresa,
          tipoPresupuesto
        })
      }
      
      return result
    },
    enabled: !!user && !!user.empresa && hasValidToken, // Solo ejecutar si hay usuario autenticado y token
    staleTime: 5 * 60 * 1000, // 5 minutos
    retry: 2
  })

  // Log de errores (reemplaza onError)
  useEffect(() => {
    if (error) {
      logger.error('❌ Error en useCatalogos:', {
        error: error instanceof Error ? error.message : 'Error desconocido',
        tipoEmpresa,
        tipoPresupuesto,
        hasToken: hasValidToken,
        userEmail: user?.email
      })
    }
  }, [error, tipoEmpresa, tipoPresupuesto, hasValidToken, user?.email])

  // Log de éxito (reemplaza onSuccess)
  useEffect(() => {
    if (catalogosData && process.env.NODE_ENV === 'development') {
      logger.debug('🎉 useCatalogos exitoso:', {
        totalResults: catalogosData.results?.length || 0,
        totalRegistros: catalogosData.meta?.total_registros || 0,
        tipoEmpresa,
        tipoPresupuesto
      })
    }
  }, [catalogosData, tipoEmpresa, tipoPresupuesto])

  // Actualizar estado cuando cambien los datos
  useEffect(() => {
    setEstado({
      cargando: isLoading,
      error: error ? 'Error al cargar catálogos' : null,
      datos: catalogosData?.results || [],
      total: catalogosData?.meta?.total_registros || 0
    })
  }, [isLoading, error, catalogosData])

  return {
    ...estado,
    tipoEmpresa,
    metadatos: catalogosData?.meta,
    refetch,
    // Funciones de utilidad
    esEmpresaPublica: tipoEmpresa === TipoEmpresa.ENTIDAD_PUBLICA,
    esEmpresaEICE: tipoEmpresa === TipoEmpresa.EICE
  }
}

/**
 * Hook para obtener información general de catálogos
 */
export function useEstadoCatalogos() {
  const { user } = useAuth()
  
  return useQuery({
    queryKey: ['catalogos-estado'],
    queryFn: () => catalogosService.obtenerEstadoCatalogos(),
    enabled: !!user,
    staleTime: 10 * 60 * 1000, // 10 minutos
    retry: 1
  })
}

/**
 * Hook para obtener tipos disponibles
 */
export function useTiposDisponibles() {
  const { user } = useAuth()
  
  return useQuery({
    queryKey: ['catalogos-tipos'],
    queryFn: () => catalogosService.obtenerTiposDisponibles(),
    enabled: !!user,
    staleTime: 30 * 60 * 1000, // 30 minutos
    retry: 1
  })
}