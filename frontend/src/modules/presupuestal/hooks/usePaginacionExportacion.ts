/**
 * Hook para paginación y exportación de catálogos presupuestales
 * Maneja filtrado, paginación y exportación a Excel
 */

import { useState, useMemo } from 'react'
import * as XLSX from 'xlsx'
import { saveAs } from 'file-saver'
import type { CatalogoPresupuestal } from '../shared/types/presupuestal.types'
import { TipoCuenta } from '../shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

export interface FiltrosCatalogos {
  tipo?: TipoCuenta | 'TODOS'
  nivel?: number | 'TODOS'
  busqueda?: string
}

export interface OpcionesExportacion {
  incluirTodos: boolean
  soloAuxiliares: boolean
  soloFinales: boolean
  porNivel?: number
}

const ITEMS_POR_PAGINA = 25

export function usePaginacionExportacion(catalogos: CatalogoPresupuestal[]) {
  const [paginaActual, setPaginaActual] = useState(1)
  const [filtros, setFiltros] = useState<FiltrosCatalogos>({
    tipo: 'TODOS',
    nivel: 'TODOS',
    busqueda: ''
  })

  // Aplicar filtros a los catálogos
  const catalogosFiltrados = useMemo(() => {
    let resultado = catalogos

    // Filtro por tipo
    if (filtros.tipo && filtros.tipo !== 'TODOS') {
      resultado = resultado.filter(c => c.tipo === filtros.tipo)
    }

    // Filtro por nivel
    if (filtros.nivel && filtros.nivel !== 'TODOS') {
      resultado = resultado.filter(c => c.nivel === filtros.nivel)
    }

    // Filtro por búsqueda
    if (filtros.busqueda && filtros.busqueda.trim()) {
      const termino = filtros.busqueda.toLowerCase().trim()
      resultado = resultado.filter(c => {
        // Verificar que los campos existan antes de aplicar toLowerCase
        const codigo = (c.codigo_completo || '').toLowerCase()
        const nombre = (c.nombre_cuenta || '').toLowerCase()
        const definicion = (c.definicion || '').toLowerCase()
        
        return codigo.includes(termino) ||
               nombre.includes(termino) ||
               definicion.includes(termino)
      })
    }

    return resultado
  }, [catalogos, filtros])

  // Paginación
  const totalPaginas = Math.ceil(catalogosFiltrados.length / ITEMS_POR_PAGINA)
  const catalogosPaginados = useMemo(() => {
    const inicio = (paginaActual - 1) * ITEMS_POR_PAGINA
    const fin = inicio + ITEMS_POR_PAGINA
    return catalogosFiltrados.slice(inicio, fin)
  }, [catalogosFiltrados, paginaActual])

  // Funciones de paginación
  const irAPagina = (pagina: number) => {
    if (pagina >= 1 && pagina <= totalPaginas) {
      setPaginaActual(pagina)
    }
  }

  const paginaAnterior = () => {
    if (paginaActual > 1) {
      setPaginaActual(paginaActual - 1)
    }
  }

  const paginaSiguiente = () => {
    if (paginaActual < totalPaginas) {
      setPaginaActual(paginaActual + 1)
    }
  }

  // Resetear página cuando cambien los filtros
  const actualizarFiltros = (nuevosFiltros: Partial<FiltrosCatalogos>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros }))
    setPaginaActual(1)
  }

  // Funciones de exportación
  const prepararDatosExportacion = (datos: CatalogoPresupuestal[]) => {
    return datos.map(catalogo => ({
      'ID': catalogo.id || '',
      'Código Completo': catalogo.codigo_completo || '',
      'Nivel': catalogo.nivel || 0,
      'Tipo': catalogo.tipo === TipoCuenta.AUXILIAR ? 'Auxiliar (A)' : 'Cuenta Final (C)',
      'Nombre de la Cuenta': catalogo.nombre_cuenta || 'Sin nombre',
      'Definición': catalogo.definicion || 'Sin definición',
      'Soporte Legal': catalogo.soporte_legal || 'No especificado'
    }))
  }

  const exportarATodos = (nombreArchivo: string = 'catalogos_completos') => {
    const datosExportacion = prepararDatosExportacion(catalogos)
    exportarExcel(datosExportacion, `${nombreArchivo}.xlsx`)
  }

  const exportarAuxiliares = (nombreArchivo: string = 'catalogos_auxiliares') => {
    const auxiliares = catalogos.filter(c => c.tipo === TipoCuenta.AUXILIAR)
    const datosExportacion = prepararDatosExportacion(auxiliares)
    exportarExcel(datosExportacion, `${nombreArchivo}.xlsx`)
  }

  const exportarFinales = (nombreArchivo: string = 'catalogos_finales') => {
    const finales = catalogos.filter(c => c.tipo === TipoCuenta.CUENTA_FINAL)
    const datosExportacion = prepararDatosExportacion(finales)
    exportarExcel(datosExportacion, `${nombreArchivo}.xlsx`)
  }

  const exportarPorNivel = (nivel: number, nombreArchivo?: string) => {
    const porNivel = catalogos.filter(c => c.nivel === nivel)
    const archivo = nombreArchivo || `catalogos_nivel_${nivel}`
    const datosExportacion = prepararDatosExportacion(porNivel)
    exportarExcel(datosExportacion, `${archivo}.xlsx`)
  }

  const exportarFiltrados = (nombreArchivo: string = 'catalogos_filtrados') => {
    const datosExportacion = prepararDatosExportacion(catalogosFiltrados)
    exportarExcel(datosExportacion, `${nombreArchivo}.xlsx`)
  }

  // Función principal de exportación a Excel
  const exportarExcel = (datos: Record<string, unknown>[], nombreArchivo: string) => {
    try {
      // Crear libro de trabajo
      const ws = XLSX.utils.json_to_sheet(datos)
      const wb = XLSX.utils.book_new()
      
      // Agregar hoja al libro
      XLSX.utils.book_append_sheet(wb, ws, 'Catálogos')
      
      // Configurar anchos de columna
      const anchos = [
        { wch: 6 },   // ID
        { wch: 15 },  // Código
        { wch: 8 },   // Nivel
        { wch: 12 },  // Tipo
        { wch: 35 },  // Nombre
        { wch: 50 },  // Definición
        { wch: 25 }   // Soporte Legal
      ]
      ws['!cols'] = anchos
      
      // Generar archivo y descargar
      const buffer = XLSX.write(wb, { bookType: 'xlsx', type: 'array' })
      const blob = new Blob([buffer], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
      saveAs(blob, nombreArchivo)
      
      logger.debug(`✅ Archivo exportado: ${nombreArchivo}`, {
        totalRegistros: datos.length,
        timestamp: new Date().toISOString()
      })
      
    } catch (error) {
      logger.error('❌ Error exportando a Excel:', error)
      throw new Error('Error al exportar archivo Excel')
    }
  }

  // Obtener niveles únicos disponibles
  const nivelesDisponibles = useMemo(() => {
    const niveles = Array.from(new Set(catalogos.map(c => c.nivel))).sort((a, b) => a - b)
    return niveles
  }, [catalogos])

  // Estadísticas
  const estadisticas = useMemo(() => {
    const total = catalogos.length
    const auxiliares = catalogos.filter(c => c.tipo === TipoCuenta.AUXILIAR).length
    const finales = catalogos.filter(c => c.tipo === TipoCuenta.CUENTA_FINAL).length
    const porNivel = nivelesDisponibles.reduce((acc, nivel) => {
      acc[nivel] = catalogos.filter(c => c.nivel === nivel).length
      return acc
    }, {} as Record<number, number>)

    return {
      total,
      auxiliares,
      finales,
      porNivel,
      filtrados: catalogosFiltrados.length
    }
  }, [catalogos, catalogosFiltrados, nivelesDisponibles])

  return {
    // Estado de paginación
    paginaActual,
    totalPaginas,
    catalogosPaginados,
    catalogosFiltrados,
    
    // Controles de paginación
    irAPagina,
    paginaAnterior,
    paginaSiguiente,
    
    // Filtros
    filtros,
    actualizarFiltros,
    
    // Exportación
    exportarATodos,
    exportarAuxiliares,
    exportarFinales,
    exportarPorNivel,
    exportarFiltrados,
    
    // Datos útiles
    nivelesDisponibles,
    estadisticas,
    itemsPorPagina: ITEMS_POR_PAGINA
  }
}
