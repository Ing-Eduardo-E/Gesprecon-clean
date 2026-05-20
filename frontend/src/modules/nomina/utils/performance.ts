/**
 * Utilidades de rendimiento para el módulo de nómina
 */

import { useCallback, useRef, useEffect, useMemo } from 'react'
import { logger } from '@/utils/logger'

/**
 * Hook para memoizar callbacks con dependencias personalizadas
 */
export const useOptimizedCallback = <T extends (...args: unknown[]) => unknown>(
  callback: T,
  deps: React.DependencyList
): T => {
  const callbackRef = useRef(callback)
  
  useEffect(() => {
    callbackRef.current = callback
  })
  
  return useCallback(((...args) => callbackRef.current(...args)) as T, deps)
}

/**
 * Hook para debounce de funciones
 */
export const useDebounce = <T extends (...args: unknown[]) => unknown>(
  callback: T,
  delay: number
): T => {
  const timeoutRef = useRef<NodeJS.Timeout>()
  
  return useCallback(((...args) => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current)
    }
    
    timeoutRef.current = setTimeout(() => {
      callback(...args)
    }, delay)
  }) as T, [callback, delay])
}

/**
 * Hook para throttle de funciones
 */
export const useThrottle = <T extends (...args: unknown[]) => unknown>(
  callback: T,
  delay: number
): T => {
  const lastRun = useRef(Date.now())
  
  return useCallback(((...args) => {
    if (Date.now() - lastRun.current >= delay) {
      callback(...args)
      lastRun.current = Date.now()
    }
  }) as T, [callback, delay])
}

/**
 * Hook para manejar memoria en componentes con listas grandes
 */
export const useVirtualization = <T>(
  items: T[],
  itemHeight: number,
  containerHeight: number
) => {
  const [scrollTop, setScrollTop] = useRef(0)
  
  const visibleItems = useMemo(() => {
    const startIndex = Math.floor(scrollTop.current / itemHeight)
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight) + 1,
      items.length
    )
    
    return {
      items: items.slice(startIndex, endIndex),
      startIndex,
      endIndex,
      offsetY: startIndex * itemHeight
    }
  }, [items, itemHeight, containerHeight, scrollTop.current])
  
  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    setScrollTop.current = e.currentTarget.scrollTop
  }, [])
  
  return {
    ...visibleItems,
    handleScroll
  }
}

/**
 * Hook para manejar cancelación de peticiones
 */
export const useCancelableRequest = () => {
  const abortControllerRef = useRef<AbortController | null>(null)
  
  const makeRequest = useCallback(async <T>(
    requestFn: (signal: AbortSignal) => Promise<T>
  ): Promise<T> => {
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
  const [imageSrc, setImageSrc] = useRef<string>('')
  const [isLoading, setIsLoading] = useRef(false)
  const [error, setError] = useRef<string>('')
  
  useEffect(() => {
    if (!src) return
    
    setIsLoading.current = true
    setError.current = ''
    
    const img = new Image()
    
    img.onload = () => {
      setImageSrc.current = src
      setIsLoading.current = false
    }
    
    img.onerror = () => {
      setError.current = 'Error al cargar la imagen'
      setIsLoading.current = false
    }
    
    img.src = src
  }, [src])
  
  return {
    src: imageSrc.current,
    isLoading: isLoading.current,
    error: error.current
  }
}

/**
 * Utilidad para optimizar renderizado de tablas grandes
 */
export const optimizeTableRender = <T>(
  data: T[],
  pageSize: number = 50
) => {
  const [currentPage, setCurrentPage] = useRef(1)
  
  const paginatedData = useMemo(() => {
    const startIndex = (currentPage.current - 1) * pageSize
    const endIndex = startIndex + pageSize
    return data.slice(startIndex, endIndex)
  }, [data, currentPage.current, pageSize])
  
  const totalPages = Math.ceil(data.length / pageSize)
  
  const nextPage = useCallback(() => {
    if (currentPage.current < totalPages) {
      currentPage.current += 1
    }
  }, [totalPages])
  
  const prevPage = useCallback(() => {
    if (currentPage.current > 1) {
      currentPage.current -= 1
    }
  }, [])
  
  const goToPage = useCallback((page: number) => {
    if (page >= 1 && page <= totalPages) {
      currentPage.current = page
    }
  }, [totalPages])
  
  return {
    data: paginatedData,
    currentPage: currentPage.current,
    totalPages,
    nextPage,
    prevPage,
    goToPage
  }
}

/**
 * Utilidad para medir rendimiento de componentes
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
  
  const measureFunction = useCallback(<T extends (...args: unknown[]) => unknown>(
    fn: T,
    functionName: string
  ): T => {
    return ((...args) => {
      const startTime = performance.now()
      const result = fn(...args)
      const endTime = performance.now()
      
      if (process.env.NODE_ENV === 'development') {
        logger.debug(`${componentName}.${functionName} execution time: ${(endTime - startTime).toFixed(2)}ms`)
      }
      
      return result
    }) as T
  }, [componentName])
  
  return { measureFunction }
}

/**
 * Utilidad para manejar memoria en componentes con gráficos
 */
export const useChartOptimization = () => {
  interface ChartInstance {
    destroy?: () => void
    dispose?: () => void
  }
  const chartRef = useRef<ChartInstance | null>(null)

  useEffect(() => {
    return () => {
      // Limpiar recursos del gráfico al desmontar
      if (chartRef.current) {
        if (typeof chartRef.current.destroy === 'function') {
          chartRef.current.destroy()
        } else if (typeof chartRef.current.dispose === 'function') {
          chartRef.current.dispose()
        }
        chartRef.current = null
      }
    }
  }, [])

  const initChart = useCallback((chartInstance: ChartInstance) => {
    chartRef.current = chartInstance
  }, [])
  
  return { chartRef: chartRef.current, initChart }
}

/**
 * Utilidad para optimizar carga de datos con caché
 */
export const useDataCache = <T>(ttl: number = 5 * 60 * 1000) => {
  const cache = useRef<Map<string, { data: T; timestamp: number }>>(new Map())
  
  const get = useCallback((key: string): T | null => {
    const item = cache.current.get(key)
    if (!item) return null
    
    const now = Date.now()
    if (now - item.timestamp > ttl) {
      cache.current.delete(key)
      return null
    }
    
    return item.data
  }, [ttl])
  
  const set = useCallback((key: string, data: T): void => {
    cache.current.set(key, {
      data,
      timestamp: Date.now()
    })
  }, [])
  
  const clear = useCallback((): void => {
    cache.current.clear()
  }, [])
  
  const deleteKey = useCallback((key: string): void => {
    cache.current.delete(key)
  }, [])
  
  return { get, set, clear, delete: deleteKey }
}