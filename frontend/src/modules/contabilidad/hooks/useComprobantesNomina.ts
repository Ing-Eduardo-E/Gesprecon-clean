/**
 * Hook para gestión de Comprobantes de Egreso de Nómina y Pagos PILA
 */

import { useState, useEffect, useCallback } from 'react'
import { toast } from 'sonner'

import ComprobantesNominaService from '../services/comprobantes-nomina.service'
import type {
  ComprobanteEgresoNomina,
  ComprobantePagoPILA,
  FiltrosEgresoNomina,
  FiltrosPILA,
} from '../types/comprobantes-nomina.types'

// ── Hook Egresos Nómina ──
export function useEgresosNomina(filtrosIniciales?: FiltrosEgresoNomina) {
  const [egresos, setEgresos] = useState<ComprobanteEgresoNomina[]>([])
  const [egresoSeleccionado, setEgresoSeleccionado] = useState<ComprobanteEgresoNomina | null>(null)
  const [loading, setLoading] = useState(false)
  const [filtros, setFiltros] = useState<FiltrosEgresoNomina>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )
  const [totalItems, setTotalItems] = useState(0)

  const obtenerEgresos = useCallback(async () => {
    setLoading(true)
    try {
      const data = await ComprobantesNominaService.getEgresosNomina(filtros)
      setEgresos(data.results ?? [])
      setTotalItems(data.count ?? 0)
    } catch {
      toast.error('Error al obtener comprobantes de egreso')
    } finally {
      setLoading(false)
    }
  }, [filtros])

  const obtenerEgreso = useCallback(async (id: number) => {
    setLoading(true)
    try {
      const data = await ComprobantesNominaService.getEgresoNomina(id)
      setEgresoSeleccionado(data)
    } catch {
      toast.error('Error al obtener detalle del comprobante')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    obtenerEgresos()
  }, [obtenerEgresos])

  return {
    egresos,
    egresoSeleccionado,
    loading,
    filtros,
    totalItems,
    obtenerEgresos,
    obtenerEgreso,
    seleccionarEgreso: setEgresoSeleccionado,
    actualizarFiltros: (nuevos: Partial<FiltrosEgresoNomina>) =>
      setFiltros(prev => ({ ...prev, ...nuevos })),
  }
}

// ── Hook Pagos PILA ──
export function usePagosPILA(filtrosIniciales?: FiltrosPILA) {
  const [pagos, setPagos] = useState<ComprobantePagoPILA[]>([])
  const [pagoSeleccionado, setPagoSeleccionado] = useState<ComprobantePagoPILA | null>(null)
  const [loading, setLoading] = useState(false)
  const [filtros, setFiltros] = useState<FiltrosPILA>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )
  const [totalItems, setTotalItems] = useState(0)

  const obtenerPagos = useCallback(async () => {
    setLoading(true)
    try {
      const data = await ComprobantesNominaService.getPagosPILA(filtros)
      setPagos(data.results ?? [])
      setTotalItems(data.count ?? 0)
    } catch {
      toast.error('Error al obtener comprobantes PILA')
    } finally {
      setLoading(false)
    }
  }, [filtros])

  const obtenerPago = useCallback(async (id: number) => {
    setLoading(true)
    try {
      const data = await ComprobantesNominaService.getPagoPILA(id)
      setPagoSeleccionado(data)
    } catch {
      toast.error('Error al obtener detalle PILA')
    } finally {
      setLoading(false)
    }
  }, [])

  const registrarPago = useCallback(async (
    id: number,
    fecha_pago: string,
    numero_planilla?: string,
  ) => {
    try {
      const actualizado = await ComprobantesNominaService.registrarPagoPILA(id, fecha_pago, numero_planilla)
      setPagoSeleccionado(actualizado)
      setPagos(prev => prev.map(p => (p.id === id ? actualizado : p)))
      toast.success('Pago PILA registrado correctamente')
    } catch {
      toast.error('Error al registrar el pago PILA')
    }
  }, [])

  useEffect(() => {
    obtenerPagos()
  }, [obtenerPagos])

  return {
    pagos,
    pagoSeleccionado,
    loading,
    filtros,
    totalItems,
    obtenerPagos,
    obtenerPago,
    registrarPago,
    seleccionarPago: setPagoSeleccionado,
    actualizarFiltros: (nuevos: Partial<FiltrosPILA>) =>
      setFiltros(prev => ({ ...prev, ...nuevos })),
  }
}
