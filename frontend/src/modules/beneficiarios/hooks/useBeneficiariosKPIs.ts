/**
 * useBeneficiariosKPIs
 * Hook especializado para calcular KPIs ejecutivos del módulo de Beneficiarios
 *
 * Proporciona métricas de alto nivel para el dashboard:
 * - Totales generales
 * - Nuevos registros
 * - Tendencias de crecimiento
 * - Estado de activación
 */

import { useMemo } from 'react'
import { useListarBeneficiarios } from './useBeneficiarios'
import type { Beneficiario } from '../types/beneficiarios.types'
import { TipoBeneficiario, EstadoBeneficiario } from '../types/beneficiarios.types'

export interface KPIPorTipo {
  total: number
  activos: number
  inactivos: number
  porcentajeDelTotal: number
  nuevosMes: number
}

export interface BeneficiarioKPIs {
  // Estado de carga
  isLoading: boolean

  // Totales generales
  total: number
  totalActivos: number
  totalInactivos: number
  porcentajeActivos: number

  // Nuevos registros
  nuevosHoy: number
  nuevosEstaSemana: number
  nuevosEsteMes: number
  nuevosUltimos3Meses: number

  // Crecimiento
  crecimientoHoy: number
  crecimientoSemana: number
  crecimientoMes: number
  crecimientoMesAnterior: number
  tendenciaCrecimiento: 'ascendente' | 'descendente' | 'estable'

  // Por tipo
  porTipo: {
    empleados: KPIPorTipo
    contratistas: KPIPorTipo
    proveedores: KPIPorTipo
    entidades: KPIPorTipo
    pensionados: KPIPorTipo
    otros: KPIPorTipo
  }

  // Estado de documentos
  sinDocumentacion: number
  documentacionCompleta: number

  // Actividad reciente
  actividadUltimaHora: number
  actividadUltimas24Horas: number
}

/**
 * Hook principal de KPIs
 */
export function useBeneficiariosKPIs(): BeneficiarioKPIs {
  const {
    data: beneficiarios = [],
    isLoading
  } = useListarBeneficiarios({})

  const kpis = useMemo<Omit<BeneficiarioKPIs, 'isLoading'>>(() => {
    if (isLoading || !beneficiarios) {
      return getKPIsVaciosSinLoading()
    }

    const beneficiariosFiltrados = beneficiarios

    // Totales generales
    const total = beneficiariosFiltrados.length
    const totalActivos = beneficiariosFiltrados.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length
    const totalInactivos = total - totalActivos
    const porcentajeActivos = total > 0 ? Math.round((totalActivos / total) * 100) : 0

    // Nuevos registros
    const nuevos = calcularNuevosRegistros(beneficiariosFiltrados)

    // Crecimiento
    const crecimiento = calcularCrecimiento(beneficiariosFiltrados)

    // Por tipo
    const porTipo = calcularPorTipo(beneficiariosFiltrados)

    // Estado de documentación (usando numero_identificacion)
    const sinDocumentacion = beneficiariosFiltrados.filter(
      b => !b.numero_identificacion || b.numero_identificacion.trim() === ''
    ).length
    const documentacionCompleta = total - sinDocumentacion

    // Actividad reciente (usando created_at / updated_at)
    const actividad = calcularActividadReciente(beneficiariosFiltrados)

    return {
      total,
      totalActivos,
      totalInactivos,
      porcentajeActivos,

      nuevosHoy: nuevos.hoy,
      nuevosEstaSemana: nuevos.semana,
      nuevosEsteMes: nuevos.mes,
      nuevosUltimos3Meses: nuevos.tresMeses,

      crecimientoHoy: crecimiento.hoy,
      crecimientoSemana: crecimiento.semana,
      crecimientoMes: crecimiento.mes,
      crecimientoMesAnterior: crecimiento.mesAnterior,
      tendenciaCrecimiento: crecimiento.tendencia,

      porTipo,

      sinDocumentacion,
      documentacionCompleta,

      actividadUltimaHora: actividad.ultimaHora,
      actividadUltimas24Horas: actividad.ultimas24Horas
    }
  }, [beneficiarios, isLoading])

  return { ...kpis, isLoading }
}

/**
 * Calcular nuevos registros por periodo (usando created_at)
 */
function calcularNuevosRegistros(beneficiarios: Beneficiario[]) {
  const ahora = new Date()
  const hoy = new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate())
  const inicioSemana = new Date(hoy)
  inicioSemana.setDate(hoy.getDate() - hoy.getDay()) // Domingo
  const inicioMes = new Date(ahora.getFullYear(), ahora.getMonth(), 1)
  const inicio3Meses = new Date(ahora.getFullYear(), ahora.getMonth() - 3, 1)

  return {
    hoy: beneficiarios.filter(b => b.created_at && estaEnMismoDia(new Date(b.created_at), hoy)).length,
    semana: beneficiarios.filter(b => b.created_at && new Date(b.created_at) >= inicioSemana).length,
    mes: beneficiarios.filter(b => b.created_at && new Date(b.created_at) >= inicioMes).length,
    tresMeses: beneficiarios.filter(b => b.created_at && new Date(b.created_at) >= inicio3Meses).length
  }
}

/**
 * Calcular crecimiento por periodo (usando created_at)
 */
function calcularCrecimiento(beneficiarios: Beneficiario[]) {
  const ahora = new Date()
  const hoy = new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate())

  const hoyBenef = beneficiarios.filter(b => b.created_at && estaEnMismoDia(new Date(b.created_at), hoy))
  const ayerBenef = beneficiarios.filter(b => {
    if (!b.created_at) return false
    const fecha = new Date(b.created_at)
    const ayer = new Date(hoy)
    ayer.setDate(ayer.getDate() - 1)
    return estaEnMismoDia(fecha, ayer)
  })

  const estaSemanaBenef = beneficiarios.filter(b => {
    if (!b.created_at) return false
    const fecha = new Date(b.created_at)
    const hace7Dias = new Date(hoy)
    hace7Dias.setDate(hace7Dias.getDate() - 7)
    return fecha > hace7Dias && fecha <= ahora
  })

  const semanaPasadaBenef = beneficiarios.filter(b => {
    if (!b.created_at) return false
    const fecha = new Date(b.created_at)
    const hace14Dias = new Date(hoy)
    hace14Dias.setDate(hace14Dias.getDate() - 14)
    const hace7Dias = new Date(hoy)
    hace7Dias.setDate(hace7Dias.getDate() - 7)
    return fecha > hace14Dias && fecha <= hace7Dias
  })

  const mesActual = ahora.getMonth()
  const anioActual = ahora.getFullYear()
  const mesAnterior = mesActual === 0 ? 11 : mesActual - 1
  const anioMesAnterior = mesActual === 0 ? anioActual - 1 : anioActual

  const mesActualBenef = beneficiarios.filter(b => {
    if (!b.created_at) return false
    const fecha = new Date(b.created_at)
    return fecha.getMonth() === mesActual && fecha.getFullYear() === anioActual
  })

  const mesAnteriorBenef = beneficiarios.filter(b => {
    if (!b.created_at) return false
    const fecha = new Date(b.created_at)
    return fecha.getMonth() === mesAnterior && fecha.getFullYear() === anioMesAnterior
  })

  const crecimientoHoy = hoyBenef.length - ayerBenef.length
  const crecimientoSemana = estaSemanaBenef.length - semanaPasadaBenef.length
  const crecimientoMes = mesActualBenef.length - mesAnteriorBenef.length

  let tendencia: 'ascendente' | 'descendente' | 'estable' = 'estable'
  if (crecimientoMes > 0) tendencia = 'ascendente'
  else if (crecimientoMes < 0) tendencia = 'descendente'

  return {
    hoy: crecimientoHoy,
    semana: crecimientoSemana,
    mes: crecimientoMes,
    mesAnterior: mesAnteriorBenef.length,
    tendencia
  }
}

/**
 * Calcular KPIs por tipo de beneficiario
 */
function calcularPorTipo(beneficiarios: Beneficiario[]) {
  const tipos = [
    { key: TipoBeneficiario.EMPLEADO, label: 'empleados' as const },
    { key: TipoBeneficiario.CONTRATISTA, label: 'contratistas' as const },
    { key: TipoBeneficiario.PROVEEDOR, label: 'proveedores' as const },
    { key: TipoBeneficiario.ENTIDAD_PUBLICA, label: 'entidades' as const },
    { key: TipoBeneficiario.PENSIONADO, label: 'pensionados' as const }
  ]

  const porTipo: BeneficiarioKPIs['porTipo'] = {
    empleados: getKPIPorTipoVacio(),
    contratistas: getKPIPorTipoVacio(),
    proveedores: getKPIPorTipoVacio(),
    entidades: getKPIPorTipoVacio(),
    pensionados: getKPIPorTipoVacio(),
    otros: getKPIPorTipoVacio()
  }

  const total = beneficiarios.length
  const ahora = new Date()

  for (const { key, label } of tipos) {
    const delTipo = beneficiarios.filter(b => b.tipo_beneficiario === key)
    const activos = delTipo.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length

    porTipo[label] = {
      total: delTipo.length,
      activos,
      inactivos: delTipo.length - activos,
      porcentajeDelTotal: total > 0 ? Math.round((delTipo.length / total) * 100) : 0,
      nuevosMes: delTipo.filter(b => {
        if (!b.created_at) return false
        const fecha = new Date(b.created_at)
        return fecha.getMonth() === ahora.getMonth() && fecha.getFullYear() === ahora.getFullYear()
      }).length
    }
  }

  // Otros tipos
  const otrosKeys = tipos.map(t => t.key as string)
  const otros = beneficiarios.filter(b => !otrosKeys.includes(b.tipo_beneficiario))
  const otrosActivos = otros.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length

  porTipo.otros = {
    total: otros.length,
    activos: otrosActivos,
    inactivos: otros.length - otrosActivos,
    porcentajeDelTotal: total > 0 ? Math.round((otros.length / total) * 100) : 0,
    nuevosMes: otros.filter(b => {
      if (!b.created_at) return false
      const fecha = new Date(b.created_at)
      return fecha.getMonth() === ahora.getMonth() && fecha.getFullYear() === ahora.getFullYear()
    }).length
  }

  return porTipo
}

/**
 * Calcular actividad reciente (usando updated_at / created_at)
 */
function calcularActividadReciente(beneficiarios: Beneficiario[]) {
  const ahora = new Date()

  const ultimaHora = beneficiarios.filter(b => {
    const fechaStr = b.updated_at || b.created_at
    if (!fechaStr) return false
    const fecha = new Date(fechaStr)
    const hace1Hora = new Date(ahora.getTime() - 60 * 60 * 1000)
    return fecha >= hace1Hora
  }).length

  const ultimas24Horas = beneficiarios.filter(b => {
    const fechaStr = b.updated_at || b.created_at
    if (!fechaStr) return false
    const fecha = new Date(fechaStr)
    const hace24Horas = new Date(ahora.getTime() - 24 * 60 * 60 * 1000)
    return fecha >= hace24Horas
  }).length

  return { ultimaHora, ultimas24Horas }
}

/**
 * Helpers
 */
function estaEnMismoDia(fecha1: Date, fecha2: Date): boolean {
  return fecha1.getFullYear() === fecha2.getFullYear() &&
    fecha1.getMonth() === fecha2.getMonth() &&
    fecha1.getDate() === fecha2.getDate()
}

function getKPIPorTipoVacio(): KPIPorTipo {
  return {
    total: 0,
    activos: 0,
    inactivos: 0,
    porcentajeDelTotal: 0,
    nuevosMes: 0
  }
}

function getKPIsVaciosSinLoading(): Omit<BeneficiarioKPIs, 'isLoading'> {
  return {
    total: 0,
    totalActivos: 0,
    totalInactivos: 0,
    porcentajeActivos: 0,
    nuevosHoy: 0,
    nuevosEstaSemana: 0,
    nuevosEsteMes: 0,
    nuevosUltimos3Meses: 0,
    crecimientoHoy: 0,
    crecimientoSemana: 0,
    crecimientoMes: 0,
    crecimientoMesAnterior: 0,
    tendenciaCrecimiento: 'estable',
    porTipo: {
      empleados: getKPIPorTipoVacio(),
      contratistas: getKPIPorTipoVacio(),
      proveedores: getKPIPorTipoVacio(),
      entidades: getKPIPorTipoVacio(),
      pensionados: getKPIPorTipoVacio(),
      otros: getKPIPorTipoVacio()
    },
    sinDocumentacion: 0,
    documentacionCompleta: 0,
    actividadUltimaHora: 0,
    actividadUltimas24Horas: 0
  }
}
