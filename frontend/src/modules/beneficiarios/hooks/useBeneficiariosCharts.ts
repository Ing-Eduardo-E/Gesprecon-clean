/**
 * useBeneficiariosCharts
 * Hook especializado para obtener datos formateados para gráficos
 * Compatibles con Recharts
 */

import { useMemo } from 'react'
import { useListarBeneficiarios } from './useBeneficiarios'
import type { Beneficiario } from '../types/beneficiarios.types'
import { TipoBeneficiario } from '../types/beneficiarios.types'

export interface DatosTendencia {
  mes: string
  year: string
  fecha: Date
  total: number
  empleados: number
  contratistas: number
  proveedores: number
  entidades: number
  pensionados: number
  otros: number
}

export interface DatosDistribucion {
  nombre: string
  valor: number
  porcentaje: number
  color: string
}

export interface DatosCharts {
  tendencia: DatosTendencia[]
  distribucion: DatosDistribucion[]
  isLoading: boolean
  estaCargando: boolean
  hayError: boolean
  refetch: () => void
}

/**
 * Hook para obtener datos de gráficos del dashboard
 * @param meses Número de meses a incluir en el gráfico de tendencia (default: 12)
 */
export function useBeneficiariosCharts(meses: number = 12): DatosCharts {
  const { data: beneficiarios = [], isLoading, isError, refetch } = useListarBeneficiarios()

  const tendencia = useMemo<DatosTendencia[]>(() => {
    if (isLoading || !beneficiarios || beneficiarios.length === 0) {
      return []
    }

    const mesesIncluir = meses > 0 ? meses : 12
    const ahora = new Date()
    const datosPorMes = new Map<string, DatosTendencia>()

    // Inicializar los últimos N meses
    for (let i = mesesIncluir - 1; i >= 0; i--) {
      const fecha = new Date(ahora.getFullYear(), ahora.getMonth() - i, 1)
      const key = `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, '0')}`
      datosPorMes.set(key, {
        mes: obtenerNombreMes(fecha.getMonth()),
        year: String(fecha.getFullYear()),
        fecha,
        total: 0,
        empleados: 0,
        contratistas: 0,
        proveedores: 0,
        entidades: 0,
        pensionados: 0,
        otros: 0
      })
    }

    // Distribuir beneficiarios en los meses correspondientes
    for (const b of beneficiarios) {
      if (!b.created_at) continue

      const fecha = new Date(b.created_at)
      const key = `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, '0')}`
      const mesData = datosPorMes.get(key)

      if (mesData) {
        mesData.total++
        switch (b.tipo_beneficiario) {
          case TipoBeneficiario.EMPLEADO:
            mesData.empleados++
            break
          case TipoBeneficiario.CONTRATISTA:
            mesData.contratistas++
            break
          case TipoBeneficiario.PROVEEDOR:
            mesData.proveedores++
            break
          case TipoBeneficiario.ENTIDAD_PUBLICA:
            mesData.entidades++
            break
          case TipoBeneficiario.PENSIONADO:
            mesData.pensionados++
            break
          default:
            mesData.otros++
        }
      }
    }

    // Convertir a array y ordenar por fecha
    return Array.from(datosPorMes.values()).sort((a, b) => a.fecha.getTime() - b.fecha.getTime())
  }, [beneficiarios, isLoading, meses])

  const distribucion = useMemo<DatosDistribucion[]>(() => {
    if (isLoading || !beneficiarios || beneficiarios.length === 0) {
      return []
    }

    const total = beneficiarios.length
    const conteoPorTipo: Record<string, number> = {}

    for (const b of beneficiarios) {
      const tipo = b.tipo_beneficiario
      conteoPorTipo[tipo] = (conteoPorTipo[tipo] || 0) + 1
    }

    const tipos: Array<{ key: string; label: string; color: string }> = [
      { key: TipoBeneficiario.EMPLEADO, label: 'Empleados', color: '#2563EB' },
      { key: TipoBeneficiario.CONTRATISTA, label: 'Contratistas', color: '#F59E0B' },
      { key: TipoBeneficiario.PROVEEDOR, label: 'Proveedores', color: '#10B981' },
      { key: TipoBeneficiario.ENTIDAD_PUBLICA, label: 'Entidades', color: '#8B5CF6' },
      { key: TipoBeneficiario.PENSIONADO, label: 'Pensionados', color: '#F43F5E' },
    ]

    // Agregar otros si existen
    const otrosTipos = beneficiarios.filter(b =>
      !tipos.some(t => t.key === b.tipo_beneficiario)
    )
    if (otrosTipos.length > 0) {
      tipos.push({ key: 'otros', label: 'Otros', color: '#64748B' })
      conteoPorTipo['otros'] = otrosTipos.length
    }

    return tipos.map(tipo => {
      const valor = conteoPorTipo[tipo.key] || 0
      return {
        nombre: tipo.label,
        valor,
        porcentaje: total > 0 ? Math.round((valor / total) * 100) : 0,
        color: tipo.color
      }
    }).filter(d => d.valor > 0) // Solo incluir tipos con datos
  }, [beneficiarios, isLoading])

  return {
    tendencia,
    distribucion,
    isLoading,
    estaCargando: isLoading,
    hayError: isError,
    refetch
  }
}

/**
 * Helper para obtener nombre del mes en español
 */
function obtenerNombreMes(mes: number): string {
  const nombres = [
    'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
    'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'
  ]
  return nombres[mes]
}

/**
 * Helper para obtener datos de actividad por mes (para el timeline)
 */
export interface DatosActividadMes {
  mes: string
  year: string
  actividades: number
}

export function useDatosActividadPorMes(beneficiarios: Beneficiario[]): DatosActividadMes[] {
  return useMemo(() => {
    if (!beneficiarios || beneficiarios.length === 0) return []

    const datosPorMes = new Map<string, DatosActividadMes>()
    const ahora = new Date()

    // Inicializar últimos 6 meses
    for (let i = 5; i >= 0; i--) {
      const fecha = new Date(ahora.getFullYear(), ahora.getMonth() - i, 1)
      const key = `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, '0')}`
      datosPorMes.set(key, {
        mes: obtenerNombreMes(fecha.getMonth()),
        year: String(fecha.getFullYear()),
        actividades: 0
      })
    }

    // Contar actividades por mes (basado en created_at)
    for (const b of beneficiarios) {
      if (!b.created_at) continue

      const fechaCreacion = new Date(b.created_at)
      const key = `${fechaCreacion.getFullYear()}-${String(fechaCreacion.getMonth() + 1).padStart(2, '0')}`

      if (datosPorMes.has(key)) {
        datosPorMes.get(key)!.actividades++
      }
    }

    return Array.from(datosPorMes.values())
  }, [beneficiarios])
}
