/**
 * Hook para gestión de estado de la página de Registros Presupuestales
 * Encapsula: paginación, búsqueda debounced, filtros y persistencia
 */

import { useState, useEffect, useCallback, useMemo } from 'react'
import type { EstadoRP } from '../types/rp.types'

const PAGE_SIZE_STORAGE_KEY = 'rp-list-page-size'
const PAGE_SIZE_OPTIONS = [10, 20, 50, 100] as const
const DEBOUNCE_MS = 300

interface UseRegistrosPageStateReturn {
  // Búsqueda
  searchTerm: string
  searchTermDebounced: string
  setSearchTerm: (value: string) => void

  // Paginación
  page: number
  pageSize: number
  pageSizeOptions: readonly number[]
  setPage: React.Dispatch<React.SetStateAction<number>>
  setPageSize: (size: number) => void

  // Filtros
  filtroEstado: EstadoRP | 'ALL'
  setFiltroEstado: (estado: EstadoRP | 'ALL') => void

  // Vista
  mostrandoFormulario: boolean
  setMostrandoFormulario: React.Dispatch<React.SetStateAction<boolean>>
  mostrandoImportModal: boolean
  setMostrandoImportModal: React.Dispatch<React.SetStateAction<boolean>>
}

export function useRegistrosPageState(): UseRegistrosPageStateReturn {
  // Búsqueda con debounce
  const [searchTerm, setSearchTermInternal] = useState('')
  const [searchTermDebounced, setSearchTermDebounced] = useState('')

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearchTermDebounced(searchTerm)
    }, DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [searchTerm])

  // Paginación con persistencia en sessionStorage
  const [page, setPage] = useState(1)
  const [pageSize, setPageSizeInternal] = useState(() => {
    const stored = sessionStorage.getItem(PAGE_SIZE_STORAGE_KEY)
    return stored ? parseInt(stored, 10) : 20
  })

  // Filtro de estado
  const [filtroEstado, setFiltroEstadoInternal] = useState<EstadoRP | 'ALL'>('ALL')

  // Vista
  const [mostrandoFormulario, setMostrandoFormulario] = useState(false)
  const [mostrandoImportModal, setMostrandoImportModal] = useState(false)

  // Wrappers que resetean paginación al cambiar filtros
  const setSearchTerm = useCallback((value: string) => {
    setSearchTermInternal(value)
    setPage(1)
  }, [])

  const setPageSize = useCallback((size: number) => {
    setPageSizeInternal(size)
    sessionStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(size))
    setPage(1)
  }, [])

  const setFiltroEstado = useCallback((estado: EstadoRP | 'ALL') => {
    setFiltroEstadoInternal(estado)
    setPage(1)
  }, [])

  return useMemo(() => ({
    searchTerm,
    searchTermDebounced,
    setSearchTerm,
    page,
    pageSize,
    pageSizeOptions: PAGE_SIZE_OPTIONS,
    setPage,
    setPageSize,
    filtroEstado,
    setFiltroEstado,
    mostrandoFormulario,
    setMostrandoFormulario,
    mostrandoImportModal,
    setMostrandoImportModal,
  }), [
    searchTerm, searchTermDebounced, setSearchTerm,
    page, pageSize, setPageSize,
    filtroEstado, setFiltroEstado,
    mostrandoFormulario, mostrandoImportModal,
  ])
}
