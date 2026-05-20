/**
 * Hook de lista de CDPs - refactorizado para delegar a useCDP (TanStack Query)
 */
import { useState, useEffect, useMemo } from 'react'
import { EstadoCDP } from '../types/cdp.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { toast } from 'sonner'
import { useListarCDPs, useEstadisticasCDP, useAnularCDP, cdpQueryKeys } from './useCDP'
import { useQueryClient } from '@tanstack/react-query'
import { logger } from '@/utils/logger'

const ESTADO_TODOS = 'ALL'
const PAGE_SIZE_STORAGE_KEY = 'cdp-list-page-size'

export const useListaCDP = () => {
  const { vigenciaActual } = useVigenciaContext()
  const queryClient = useQueryClient()

  // Filtros locales
  const [filtroTexto, setFiltroTextoInternal] = useState('')
  const [filtroTextoDebounciado, setFiltroTextoDebounciado] = useState('')
  const [filtroEstado, setFiltroEstado] = useState<EstadoCDP | typeof ESTADO_TODOS>(ESTADO_TODOS)
  const [page, setPage] = useState(1)

  // Debounce para el filtro de texto (300ms)
  useEffect(() => {
    const timer = setTimeout(() => {
      setFiltroTextoDebounciado(filtroTexto)
    }, 300)
    return () => clearTimeout(timer)
  }, [filtroTexto])

  // Wrapper para setFiltroTexto que también resetea la página
  const setFiltroTexto = (value: string) => {
    setFiltroTextoInternal(value)
    if (value !== filtroTexto) {
      setPage(1)
    }
  }

  // Persistir pageSize en sessionStorage
  const [pageSize, setPageSizeInternal] = useState(() => {
    const stored = sessionStorage.getItem(PAGE_SIZE_STORAGE_KEY)
    return stored ? parseInt(stored, 10) : 20
  })

  const setPageSize = (value: number | ((prev: number) => number)) => {
    setPageSizeInternal(prev => {
      const newValue = typeof value === 'function' ? value(prev) : value
      sessionStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(newValue))
      return newValue
    })
  }

  const [prevPageSize, setPrevPageSize] = useState(pageSize)

  // Resetear a página 1 cuando cambie el tamaño de página
  useEffect(() => {
    if (pageSize !== prevPageSize) {
      setPrevPageSize(pageSize)
      setPage(1)
    }
  }, [pageSize, prevPageSize])

  // Resetear a página 1 cuando cambie el filtro de estado
  useEffect(() => {
    setPage(1)
  }, [filtroEstado])

  // Extraer número de vigencia
  const vigenciaNumber = useMemo(() => {
    if (!vigenciaActual) return undefined
    return typeof vigenciaActual === 'object' ? vigenciaActual.anio : vigenciaActual
  }, [vigenciaActual])

  // Delegar a useListarCDPs (TanStack Query)
  const filtrosQuery = useMemo(() => ({
    page,
    page_size: pageSize,
    search: filtroTextoDebounciado || undefined,
    estado: filtroEstado === ESTADO_TODOS ? undefined : filtroEstado,
    vigencia: vigenciaNumber ?? undefined,
  }), [page, pageSize, filtroTextoDebounciado, filtroEstado, vigenciaNumber])

  const cdpsQuery = useListarCDPs(filtrosQuery)

  const cdps = cdpsQuery.data?.results ?? []
  const cdpsFiltrados = cdps // Backend already filters
  const total = cdpsQuery.data?.count ?? 0

  // Delegar a useEstadisticasCDP (TanStack Query)
  const estadisticasFiltros = useMemo(() => ({
    vigencia: vigenciaNumber
  }), [vigenciaNumber])

  const estadisticasQuery = useEstadisticasCDP(estadisticasFiltros)

  const estadisticasCorregidas = estadisticasQuery.data ?? null

  const estadisticas = useMemo(() => {
    if (!estadisticasCorregidas) {
      return {
        totalCDPs: 0, anulados: 0, sinComprometer: 0,
        comprometidos: 0, valorTotalActivos: 0, usandoLogicaRobusta: true
      }
    }
    const valorElaborados = Number(estadisticasCorregidas.por_estado?.ELABORADO?.valor || 0) || 0
    const valorCertificados = Number(estadisticasCorregidas.por_estado?.CERTIFICADO?.valor || 0) || 0
    return {
      totalCDPs: estadisticasCorregidas.total_cdps || 0,
      anulados: estadisticasCorregidas.por_estado?.ANULADO?.cantidad || 0,
      sinComprometer: estadisticasCorregidas.por_estado?.ELABORADO?.cantidad || 0,
      comprometidos: estadisticasCorregidas.por_estado?.CERTIFICADO?.cantidad || 0,
      valorTotalActivos: valorElaborados + valorCertificados,
      usandoLogicaRobusta: true
    }
  }, [estadisticasCorregidas])

  // Mutation para anular CDP
  const anularMutation = useAnularCDP()

  const handleAnularCDP = async (id: number) => {
    const cdp = cdps.find(c => c.id === id)
    if (!cdp) return

    const motivo = prompt(
      `ANULACION DE CDP ${cdp.numero_cdp}\n\n` +
      `Se realizara una ANULACION LOGICA (no eliminacion fisica) para preservar la trazabilidad.\n\n` +
      `Estado actual: ${cdp.estado}\n` +
      `Valor: $${cdp.valor_solicitado.toLocaleString()}\n\n` +
      `Por favor ingrese el MOTIVO de anulacion:`,
      'Anulado desde interfaz de usuario'
    )

    if (!motivo || motivo.trim() === '') return

    try {
      await anularMutation.mutateAsync({ id, motivo: motivo.trim() })
      // useCDP's useAnularCDP already invalidates queries and shows toast
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Error desconocido al anular CDP'
      logger.error('Error anulando CDP:', e)
      toast.error(errorMessage)
    }
  }

  return {
    // Estados
    cdps,
    cdpsFiltrados,
    filtroTexto,
    setFiltroTexto,
    filtroEstado,
    setFiltroEstado,
    loading: cdpsQuery.isLoading,
    error: cdpsQuery.error ? (cdpsQuery.error instanceof Error ? cdpsQuery.error.message : 'Error cargando CDPs') : null,
    page,
    setPage,
    pageSize,
    setPageSize,
    total,
    vigenciaActual,
    estadisticas,
    estadisticasCorregidas,
    loadingEstadisticas: estadisticasQuery.isLoading,
    // Acciones
    handleAnularCDP,
    // Constantes
    ESTADO_TODOS
  }
}
