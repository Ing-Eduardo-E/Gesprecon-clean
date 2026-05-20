/**
 * Utilidades de optimización para el módulo de nómina
 */

import { useCallback, useRef, useEffect, useMemo, useState } from 'react'
import { logger } from '@/utils/logger'

/**
 * Hook para debounce de funciones
 */
export const useDebounce = (callback: Function, delay: number) => {
  const timeoutRef = useRef<NodeJS.Timeout | null>(null)
  
  return useCallback((...args: unknown[]) => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current)
    }
    
    timeoutRef.current = setTimeout(() => {
      callback(...args)
    }, delay)
  }, [callback, delay])
}

/**
 * Hook para throttle de funciones
 */
export const useThrottle = (callback: Function, delay: number) => {
  const lastRun = useRef(Date.now())
  
  return useCallback((...args: unknown[]) => {
    if (Date.now() - lastRun.current >= delay) {
      callback(...args)
      lastRun.current = Date.now()
    }
  }, [callback, delay])
}

/**
 * Hook para manejar cancelación de peticiones
 */
export const useCancelableRequest = () => {
  const abortControllerRef = useRef<AbortController | null>(null)
  
  const makeRequest = useCallback(async (requestFn: Function) => {
    // Cancelar petición anterior si existe
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
    
    // Crear nuevo AbortController
    abortControllerRef.current = new AbortController()
    
    try {
      const result = await requestFn(abortControllerRef.current.signal)
      return result
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') {
        throw new Error('Petición cancelada')
      }
      throw error
    } finally {
      abortControllerRef.current = null
    }
  }, [])
  
  const cancelRequest = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
  }, [])
  
  useEffect(() => {
    return cancelRequest
  }, [cancelRequest])
  
  return { makeRequest, cancelRequest }
}

/**
 * Hook para manejar carga diferida de imágenes
 */
export const useLazyImage = (src: string) => {
  const [imageSrc, setImageSrc] = useState<string>('')
  const [isLoading, setIsLoading] = useState<boolean>(false)
  const [error, setError] = useState<string>('')
  
  useEffect(() => {
    if (!src) return
    
    setIsLoading(true)
    setError('')
    
    const img = new Image()
    
    img.onload = () => {
      setImageSrc(src)
      setIsLoading(false)
    }
    
    img.onerror = () => {
      setError('Error al cargar la imagen')
      setIsLoading(false)
    }
    
    img.src = src
  }, [src])
  
  return {
    src: imageSrc,
    isLoading,
    error
  }
}

/**
 * Hook para paginación optimizada
 */
export const usePagination = (data: unknown[], pageSize: number = 50) => {
  const [currentPage, setCurrentPage] = useState<number>(1)
  
  const paginatedData = useMemo(() => {
    const startIndex = (currentPage - 1) * pageSize
    const endIndex = startIndex + pageSize
    return data.slice(startIndex, endIndex)
  }, [data, currentPage, pageSize])
  
  const totalPages = Math.ceil(data.length / pageSize)
  
  const nextPage = useCallback(() => {
    if (currentPage < totalPages) {
      setCurrentPage(prev => prev + 1)
    }
  }, [currentPage, totalPages])
  
  const prevPage = useCallback(() => {
    if (currentPage > 1) {
      setCurrentPage(prev => prev - 1)
    }
  }, [currentPage])
  
  const goToPage = useCallback((page: number) => {
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page)
    }
  }, [totalPages])
  
  return {
    data: paginatedData,
    currentPage,
    totalPages,
    nextPage,
    prevPage,
    goToPage
  }
}

/**
 * Hook para manejar caché de datos
 */
export const useDataCache = (ttl: number = 5 * 60 * 1000) => {
  const cacheRef = useRef<Map<string, { data: unknown; timestamp: number }>>(new Map())
  
  const get = useCallback((key: string): unknown | null => {
    const item = cacheRef.current.get(key)
    if (!item) return null
    
    const now = Date.now()
    if (now - item.timestamp > ttl) {
      cacheRef.current.delete(key)
      return null
    }
    
    return item.data
  }, [ttl])
  
  const set = useCallback((key: string, data: unknown): void => {
    cacheRef.current.set(key, {
      data,
      timestamp: Date.now()
    })
  }, [])
  
  const clear = useCallback((): void => {
    cacheRef.current.clear()
  }, [])
  
  const deleteKey = useCallback((key: string): void => {
    cacheRef.current.delete(key)
  }, [])
  
  return { get, set, clear, delete: deleteKey }
}

/**
 * Hook para medir rendimiento de componentes
 */
export const usePerformanceMonitor = (componentName: string) => {
  const renderStartTime = useRef<number>(0)
  
  useEffect(() => {
    renderStartTime.current = performance.now()
    
    return () => {
      const renderTime = performance.now() - renderStartTime.current
      if (process.env.NODE_ENV === 'development') {
        logger.debug(`${componentName} render time: ${renderTime.toFixed(2)}ms`)
      }
    }
  })
}

/**
 * Hook para manejar estado de carga con múltiples peticiones
 */
export const useLoadingState = () => {
  const [loadingStates, setLoadingStates] = useState<Record<string, boolean>>({})
  const [globalLoading, setGlobalLoading] = useState<boolean>(false)
  
  const setLoading = useCallback((key: string, loading: boolean) => {
    setLoadingStates(prev => ({
      ...prev,
      [key]: loading
    }))
  }, [])
  
  const isLoading = useCallback((key: string) => {
    return loadingStates[key] || false
  }, [loadingStates])
  
  useEffect(() => {
    const anyLoading = Object.values(loadingStates).some(Boolean)
    setGlobalLoading(anyLoading)
  }, [loadingStates])
  
  return {
    setLoading,
    isLoading,
    globalLoading,
    loadingStates
  }
}

/**
 * Hook para manejar errores de forma centralizada
 */
export const useErrorHandler = () => {
  const [errors, setErrors] = useState<Record<string, string>>({})
  
  const setError = useCallback((key: string, error: string) => {
    setErrors(prev => ({
      ...prev,
      [key]: error
    }))
  }, [])
  
  const clearError = useCallback((key: string) => {
    setErrors(prev => {
      const newErrors = { ...prev }
      delete newErrors[key]
      return newErrors
    })
  }, [])
  
  const clearAllErrors = useCallback(() => {
    setErrors({})
  }, [])
  
  const hasError = useCallback((key: string) => {
    return Boolean(errors[key])
  }, [errors])
  
  const getError = useCallback((key: string) => {
    return errors[key] || ''
  }, [errors])
  
  return {
    setError,
    clearError,
    clearAllErrors,
    hasError,
    getError,
    errors
  }
}

/**
 * Hook para manejar notificaciones toast
 */
export const useToast = () => {
  const [toasts, setToasts] = useState<Array<{
    id: string
    message: string
    type: 'success' | 'error' | 'warning' | 'info'
    duration?: number
  }>>([])
  
  const addToast = useCallback((
    message: string,
    type: 'success' | 'error' | 'warning' | 'info' = 'info',
    duration: number = 3000
  ) => {
    const id = Date.now().toString()
    const newToast = { id, message, type, duration }
    
    setToasts(prev => [...prev, newToast])
    
    if (duration > 0) {
      setTimeout(() => {
        removeToast(id)
      }, duration)
    }
    
    return id
  }, [])
  
  const removeToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(toast => toast.id !== id))
  }, [])
  
  const clearAllToasts = useCallback(() => {
    setToasts([])
  }, [])
  
  return {
    toasts,
    addToast,
    removeToast,
    clearAllToasts
  }
}

/**
 * Utilidad para optimizar renderizado de tablas grandes
 */
export const optimizeTableData = <T>(
  data: T[],
  filters: Record<string, unknown> = {},
  sortBy: string = '',
  sortOrder: 'asc' | 'desc' = 'asc'
) => {
  // Aplicar filtros
  let filteredData = data.filter(item => {
    return Object.entries(filters).every(([key, value]) => {
      if (!value) return true
      const itemValue = (item as Record<string, unknown>)[key]
      return String(itemValue).toLowerCase().includes(String(value).toLowerCase())
    })
  })
  
  // Aplicar ordenamiento
  if (sortBy) {
    filteredData.sort((a, b) => {
      const aValue = (a as Record<string, unknown>)[sortBy]
      const bValue = (b as Record<string, unknown>)[sortBy]
      
      if (aValue === undefined || aValue === null) return 1
      if (bValue === undefined || bValue === null) return -1
      
      const comparison = String(aValue).localeCompare(String(bValue))
      return sortOrder === 'asc' ? comparison : -comparison
    })
  }
  
  return filteredData
}

/**
 * Utilidad para formatear números grandes
 */
export const formatLargeNumber = (num: number, decimals: number = 2): string => {
  if (num >= 1e9) {
    return `${(num / 1e9).toFixed(decimals)}B`
  } else if (num >= 1e6) {
    return `${(num / 1e6).toFixed(decimals)}M`
  } else if (num >= 1e3) {
    return `${(num / 1e3).toFixed(decimals)}K`
  }
  return num.toFixed(decimals)
}

/**
 * Utilidad para formatear moneda
 */
export const formatCurrency = (
  amount: number,
  currency: string = 'COP',
  locale: string = 'es-CO'
): string => {
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(amount)
}