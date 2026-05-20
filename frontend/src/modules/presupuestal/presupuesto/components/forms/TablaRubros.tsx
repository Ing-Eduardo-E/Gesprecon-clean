/**
 * Componente TablaRubros - REFACTORIZADO
 * Tabla para mostrar rubros con funcionalidad de agregar/editar/eliminar
 * REFACTORIZADO: Ahora usando hooks extraídos siguiendo reglas CLAUDE.md
 * IMPORTANTE: Preserva lógica crítica según README_TABLAS_CRITICAS.md
 */

import React from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Settings, Plus, FileText, Upload, ChevronDown, ChevronRight } from 'lucide-react'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import { formatearValorColombiano, obtenerValorMostrar, tieneHijos, esValorEditable } from '../../../shared/utils/calculosJerarquicos'
import type { RubroCalculable, RubroConTotales } from '../../../shared/utils/calculosJerarquicos'
import { useTablaRubros } from '../../hooks/useTablaRubros'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { rubrosService } from '../../services/rubrosService'
import FormularioRubroInline from './FormularioRubroInline'
import ImportacionRubros from './ImportacionRubros'
import type { RubroParaEditar } from '../../../hooks/useFormularioRubroInline'
import { logger } from '@/utils/logger'

interface Props {
  tipoPresupuesto: TipoPresupuesto
  terminoBusqueda?: string
  estaAprobado?: (tipo: TipoPresupuesto, vigencia: number) => boolean
  estaModoPostAprobacion?: (tipo: TipoPresupuesto, vigencia: number) => boolean
}

export default function TablaRubros({ tipoPresupuesto, terminoBusqueda = '', estaAprobado, estaModoPostAprobacion }: Props) {
  const { vigenciaActual } = useVigenciaContext()

  const {
    rubros,
    cargandoRubros,
    modoVista,
    rubroParaEditar,
    codigoPadre,
    mostrarFormulario,
    insertarDespuesDe,
    empresaInfo,
    setModoVista,
    setInsertarDespuesDe,
    iniciarEdicion,
    iniciarCreacion,
    cancelarFormulario,
    actualizarDespuesDeOperacion
  } = useTablaRubros(tipoPresupuesto)

  // Estado para controlar nodos expandidos/colapsados
  const [nodosExpandidos, setNodosExpandidos] = React.useState<Set<string>>(new Set())

  // Verificar si el presupuesto está aprobado
  const presupuestoAprobado = vigenciaActual && estaAprobado ? estaAprobado(tipoPresupuesto, vigenciaActual.anio) : false

  // Verificar si está en modo post-aprobación (fue aprobado, ahora desaprobado para agregar rubros)
  const modoPostAprobacion = vigenciaActual && estaModoPostAprobacion ? estaModoPostAprobacion(tipoPresupuesto, vigenciaActual.anio) : false

  // Obtener todos los rubros que tienen hijos
  const obtenerRubrosConHijos = React.useCallback(() => {
    return rubros
      .filter(r => {
        const codigo = r.codigo_completo || r.codigo
        return rubros.some(hijo => {
          const codigoHijo = hijo.codigo_completo || hijo.codigo
          return codigoHijo.startsWith(codigo + '.') &&
            codigoHijo.split('.').length === codigo.split('.').length + 1
        })
      })
      .map(r => r.codigo_completo || r.codigo)
  }, [rubros])

  // Expandir todo por defecto cuando se cargan los rubros
  React.useEffect(() => {
    if (rubros.length > 0) {
      const rubrosConHijosCalculados = obtenerRubrosConHijos()
      setNodosExpandidos(new Set(rubrosConHijosCalculados))
    }
  }, [rubros.length, obtenerRubrosConHijos])

  // Funciones para expandir/colapsar todo
  const expandirTodo = () => {
    setNodosExpandidos(new Set(obtenerRubrosConHijos()))
  }

  const colapsarTodo = () => {
    setNodosExpandidos(new Set())
  }

  // Función para alternar expansión de un nodo individual
  const toggleExpansion = (codigoCompleto: string) => {
    setNodosExpandidos(prev => {
      const newSet = new Set(prev)
      if (newSet.has(codigoCompleto)) {
        newSet.delete(codigoCompleto)
      } else {
        newSet.add(codigoCompleto)
      }
      return newSet
    })
  }

  // Función para verificar si un rubro tiene hijos
  const tieneHijosDirectos = (codigoCompleto: string): boolean => {
    return rubros.some(r => {
      const codigo = r.codigo_completo || r.codigo
      return codigo.startsWith(codigoCompleto + '.') &&
        codigo.split('.').length === codigoCompleto.split('.').length + 1
    })
  }

  // Función para construir estructura jerárquica visible
  const construirRubrosVisibles = (): RubroCalculable[] => {
    const resultado: RubroCalculable[] = []

    // Primero, obtener todos los rubros raíz (nivel 1)
    const rubrosRaiz = rubros.filter(r => {
      const codigo = r.codigo_completo || r.codigo
      return codigo.split('.').length === 1
    })

    // Función recursiva para agregar rubros y sus hijos si están expandidos
    const agregarRubroYHijos = (rubro: RubroCalculable) => {
      resultado.push(rubro)

      const codigoCompleto = rubro.codigo_completo || rubro.codigo
      if (nodosExpandidos.has(codigoCompleto)) {
        // Si el nodo está expandido, agregar sus hijos directos
        const hijos = rubros.filter(r => {
          const codigo = r.codigo_completo || r.codigo
          return codigo.startsWith(codigoCompleto + '.') &&
            codigo.split('.').length === codigoCompleto.split('.').length + 1
        })

        hijos.forEach(hijo => agregarRubroYHijos(hijo))
      }
    }

    rubrosRaiz.forEach(rubro => agregarRubroYHijos(rubro))

    return resultado
  }

  // Función para normalizar texto (quitar acentos, convertir a minúsculas)
  const normalizarTexto = (texto: string): string => {
    return texto
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
  }

  // Función para filtrar rubros según término de búsqueda
  const filtrarRubros = (rubros: RubroCalculable[]): RubroCalculable[] => {
    if (!terminoBusqueda || terminoBusqueda.trim() === '') {
      return rubros
    }

    const terminoNormalizado = normalizarTexto(terminoBusqueda.trim())

    return rubros.filter(rubro => {
      const codigo = (rubro.codigo_completo || rubro.codigo || '').toString()
      const nombre = normalizarTexto(rubro.nombre_cuenta || rubro.descripcion || '')
      const codigoNormalizado = normalizarTexto(codigo)

      // Buscar en código o nombre
      return codigoNormalizado.includes(terminoNormalizado) ||
        nombre.includes(terminoNormalizado)
    })
  }

  // Obtener rubros visibles según estado de expansión y búsqueda
  const rubrosVisibles = filtrarRubros(construirRubrosVisibles())

  // Handlers simplificados usando el hook
  const handleAgregarRubro = React.useCallback((codigoPadreParam: string = '', despuesDeIndice: number = -1) => {
    iniciarCreacion(codigoPadreParam, despuesDeIndice)
  }, [iniciarCreacion])

  const handleEditarRubro = React.useCallback((rubro: RubroCalculable, index: number) => {
    iniciarEdicion(rubro as unknown as RubroConTotales)
    setInsertarDespuesDe(index)
  }, [iniciarEdicion, setInsertarDespuesDe])

  const handleRubroCreado = React.useCallback(() => {
    actualizarDespuesDeOperacion()
  }, [actualizarDespuesDeOperacion])

  const handleCancelarFormulario = React.useCallback(() => {
    cancelarFormulario()
  }, [cancelarFormulario])

  const handleImportacionExitosa = React.useCallback(() => {
    actualizarDespuesDeOperacion()
    setModoVista('tabla')
  }, [actualizarDespuesDeOperacion, setModoVista])

  const totalPresupuesto = React.useMemo(() => {
    const rubrosRaiz = rubros.filter(rubro =>
      (rubro.codigo_completo || rubro.codigo).split('.').length === 1
    )
    return rubrosRaiz.reduce((sum, rubro) =>
      sum + obtenerValorMostrar(rubro), 0
    )
  }, [rubros])

  // Función local para verificar si un rubro tiene hijos en la lista actual
  const tieneHijosLocal = React.useCallback((codigoPadre: string): boolean => {
    return tieneHijos(codigoPadre, rubros)
  }, [rubros])

  // Función para verificar si un rubro puede ser editado según reglas de aprobación
  const puedeEditarRubro = React.useCallback((rubro: RubroCalculable): boolean => {
    if (modoPostAprobacion) return rubro.creado_post_aprobacion === true
    if (presupuestoAprobado) return rubro.creado_post_aprobacion === true
    return true
  }, [modoPostAprobacion, presupuestoAprobado])

  // Función para verificar si un rubro puede ser eliminado según reglas de aprobación
  const puedeEliminarRubro = React.useCallback((rubro: RubroCalculable): boolean => {
    if (modoPostAprobacion) return rubro.creado_post_aprobacion === true
    if (presupuestoAprobado) return rubro.creado_post_aprobacion === true
    return true
  }, [modoPostAprobacion, presupuestoAprobado])

  // Función para verificar si se puede modificar el presupuesto inicial de un rubro
  const puedeModificarPresupuestoInicial = React.useCallback((rubro: RubroCalculable): boolean => {
    if (modoPostAprobacion) return rubro.creado_post_aprobacion === true
    if (presupuestoAprobado) return rubro.creado_post_aprobacion === true
    return true
  }, [modoPostAprobacion, presupuestoAprobado])

  // Función para obtener el estilo visual según el tipo de valor y reglas de aprobación
  const obtenerEstiloValor = React.useCallback((rubro: RubroCalculable): string => {
    const baseStyle = "px-1 py-0.5 text-xs text-right"

    if (rubro.tipo === 'A') {
      return `${baseStyle} bg-pres-bg-inset text-pres-text-secondary font-bold`
    } else if (rubro.tipo === 'C') {
      const puedeEditar = puedeModificarPresupuestoInicial(rubro) && esValorEditable(rubro)

      if (puedeEditar) {
        return `${baseStyle} cursor-pointer hover:bg-yellow-100 dark:hover:bg-yellow-900/30 rounded border border-dashed border-blue-300 dark:border-blue-600`
      } else if ((presupuestoAprobado || modoPostAprobacion) && !rubro.creado_post_aprobacion) {
        return `${baseStyle} bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-400 font-medium border border-red-200 dark:border-red-700 rounded`
      } else {
        return `${baseStyle} text-blue-800 dark:text-blue-300 font-medium`
      }
    }

    return baseStyle
  }, [puedeModificarPresupuestoInicial, presupuestoAprobado, modoPostAprobacion])

  // Función para obtener tooltip explicativo según estado
  const obtenerTooltipValor = React.useCallback((rubro: RubroCalculable): string => {
    if (rubro.tipo === 'A') {
      return `Valor calculado automáticamente: suma de hijos (${formatearValorColombiano(obtenerValorMostrar(rubro))})`
    }

    if (presupuestoAprobado || modoPostAprobacion) {
      if (rubro.creado_post_aprobacion) {
        return 'Rubro creado después de la aprobación - Clic para editar valor'
      } else {
        return 'Rubro original del presupuesto aprobado - No se puede modificar'
      }
    }

    return esValorEditable(rubro) ? 'Clic para editar valor' : `Valor directo: ${formatearValorColombiano(obtenerValorMostrar(rubro))}`
  }, [presupuestoAprobado, modoPostAprobacion])

  // Vista de importación
  if (modoVista === 'importar') {
    return (
      <ImportacionRubros
        tipoPresupuesto={tipoPresupuesto}
        onVolver={() => setModoVista('tabla')}
        onImportacionExitosa={handleImportacionExitosa}
      />
    )
  }

  // Vista principal de tabla
  return (
    <div className="space-y-1.5">
      {/* Header interno eliminado - El header principal está en RubrosPresupuestalesPage */}

      {/* Pestañas y controles */}
      <Card>
        <CardHeader className="pb-1.5 pt-2.5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1">
                <Settings className="h-3 w-3 text-blue-600" />
                <span className="font-medium text-blue-600 text-sm">
                  {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'Ingresos' : 'Gastos'}
                </span>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleAgregarRubro()}
                className="gap-1 h-6 px-2"
              >
                <Plus className="h-3 w-3" />
              </Button>

              {/* Pestañas */}
              <div className="flex border border-pres-border rounded-md overflow-hidden">
                <button className="px-1.5 py-0.5 text-[11px] bg-blue-500 text-white flex items-center gap-1">
                  <FileText className="h-3 w-3" />
                  Manual
                </button>
                <button
                  onClick={() => setModoVista('importar')}
                  className="px-1.5 py-0.5 text-[11px] bg-pres-bg-inset text-gray-600 dark:text-gray-300 hover:bg-pres-bg-inset flex items-center gap-1"
                >
                  <Upload className="h-3 w-3" />
                  CSV
                </button>
              </div>

              {/* Botones de Expandir/Colapsar Todo */}
              {rubros.length > 0 && (
                <div className="flex gap-1 ml-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={expandirTodo}
                    className="gap-1 h-6 px-2 text-[11px]"
                    title="Expandir todos los rubros"
                  >
                    <ChevronDown className="h-3 w-3" />
                    Expandir
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={colapsarTodo}
                    className="gap-1 h-6 px-2 text-[11px]"
                    title="Colapsar todos los rubros"
                  >
                    <ChevronRight className="h-3 w-3" />
                    Colapsar
                  </Button>
                </div>
              )}
            </div>
          </div>
        </CardHeader>

        <CardContent className="pt-2 pb-3">
          {/* Alerta de presupuesto aprobado */}
          {presupuestoAprobado && (
            <div className="mb-2 p-2 bg-amber-50 dark:bg-amber-900/30 rounded-lg border border-amber-200 dark:border-amber-700">
              <div className="flex items-start gap-2">
                <div className="p-1 bg-amber-100 dark:bg-amber-800/50 rounded">
                  <Settings className="h-3 w-3 text-amber-600 dark:text-amber-400" />
                </div>
                <div>
                  <p className="text-xs font-medium text-amber-800 dark:text-amber-300 mb-1">
                    ⚠️ Presupuesto Aprobado - Edición Limitada
                  </p>
                  <p className="text-[11px] text-amber-700 dark:text-amber-400">
                    • Solo se pueden crear nuevos rubros con valor $0 • Los rubros originales no pueden modificarse ni eliminarse
                    • Los rubros marcados con ✨ son editables (creados post-aprobación)
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Resumen total */}
          <div className="mb-1.5 p-1.5 bg-green-50 dark:bg-green-900/30 rounded-lg border border-green-200 dark:border-green-800">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1">
                <div className="w-1.5 h-1.5 bg-green-500 rounded-full"></div>
                <span className="text-xs font-medium text-green-800 dark:text-green-300">
                  Total {tipoPresupuesto === TipoPresupuesto.INGRESO ? 'Ingresos' : 'Gastos'}
                </span>
              </div>
              <div className="text-right">
                <div className="text-[13px] font-bold text-green-800 dark:text-green-300">
                  {formatearValorColombiano(totalPresupuesto)}
                </div>
                <div className="text-[11px] text-green-600 dark:text-green-400">
                  {rubros.filter(r => r.tipo === 'C').length} ctas
                </div>
              </div>
            </div>
          </div>

          {/* Tabla de rubros */}
          {cargandoRubros ? (
            <div className="text-center py-4">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mx-auto"></div>
              <p className="text-xs text-pres-text-muted mt-1">Cargando rubros...</p>
            </div>
          ) : (
            <div className="border border-pres-border rounded-lg overflow-hidden" data-tutorial="tabla-rubros">
              <table className="w-full">
                <thead className="bg-gradient-to-r from-blue-50 to-blue-100 dark:from-pres-bg-inset dark:to-pres-bg-deep border-b-2 border-blue-300 border-pres-border">
                  <tr>
                    <th className="px-2 py-1.5 text-left text-xs font-semibold text-blue-900 dark:text-blue-200" title="Código del rubro presupuestal">
                      Código
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-12" title="Nivel jerárquico">
                      Nv
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-12" title="Tipo: A=Auxiliar, C=Cuenta Final">
                      T
                    </th>
                    {empresaInfo.tipoEntidad === 'EICE' && (
                      <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-16" title="Centro de costos">
                        Ctr
                      </th>
                    )}
                    <th className="px-2 py-1.5 text-left text-xs font-semibold text-blue-900 dark:text-blue-200" title="Nombre descriptivo del rubro">
                      Nombre
                    </th>
                    <th className="px-1.5 py-1.5 text-right text-xs font-semibold text-blue-900 dark:text-blue-200 w-20" title="Código CUIPO">
                      CUIPO
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-20" title="Contabilidad 1">
                      Cont1
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-20" title="Contabilidad 2">
                      Cont2
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-16" title="Contraloría">
                      Ctrl
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-8" title="Agregar subrubro">
                      +
                    </th>
                    <th className="px-2 py-1.5 text-right text-xs font-semibold text-blue-900 dark:text-blue-200 w-28" title="Valor presupuestal">
                      Valor
                    </th>
                    <th className="px-1.5 py-1.5 text-center text-xs font-semibold text-blue-900 dark:text-blue-200 w-16" title="Acciones">
                      Acc
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-pres-bg-card">
                  {rubrosVisibles.length === 0 ? (
                    // Estado inicial vacío - sin mensaje, solo tabla vacía como en 5_EstadoInicial.png
                    <tr>
                      <td colSpan={empresaInfo.tipoEntidad === 'EICE' ? 12 : 11} className="h-20">
                        {/* Tabla vacía sin contenido para mostrar el estado inicial limpio */}
                      </td>
                    </tr>
                  ) : (
                    rubrosVisibles.map((rubro, index) => {
                      const nivel = (rubro.codigo_completo || rubro.codigo).split('.').length
                      const codigoRubro = rubro.codigo_completo || rubro.codigo
                      const totalColumnas = empresaInfo.tipoEntidad === 'EICE' ? 12 : 11
                      const tieneHijos = tieneHijosDirectos(codigoRubro)
                      const estaExpandido = nodosExpandidos.has(codigoRubro)

                      return (
                        <React.Fragment key={`rubro-${rubro.id || codigoRubro}-${index}`}>
                          <tr className="border-b border-pres-border hover:bg-gray-50 hover:bg-pres-bg-inset">
                            <td className="px-1.5 py-0 text-left text-[11px] font-mono">
                              <div className="flex items-center">
                                {/* Botón de expansión/colapso para rubros con hijos - SIN indentación */}
                                {tieneHijos ? (
                                  <button
                                    onClick={() => toggleExpansion(codigoRubro)}
                                    className="mr-1 hover:bg-pres-bg-inset rounded p-0.5 flex-shrink-0 w-4 h-4 flex items-center justify-center"
                                    title={estaExpandido ? 'Colapsar' : 'Expandir'}
                                  >
                                    {estaExpandido ? (
                                      <ChevronDown className="h-3 w-3" />
                                    ) : (
                                      <ChevronRight className="h-3 w-3" />
                                    )}
                                  </button>
                                ) : (
                                  <span className="w-4 inline-block flex-shrink-0"></span>
                                )}
                                <span>{codigoRubro}</span>
                              </div>
                            </td>
                            <td className="px-1.5 py-0 text-center text-[11px]">{nivel}</td>
                            <td className="px-1.5 py-0 text-center">
                              <span className={`px-1 py-0.5 rounded text-[11px] font-medium ${rubro.tipo === 'A'
                                ? 'bg-orange-100 dark:bg-orange-900/50 text-orange-800 dark:text-orange-300'
                                : 'bg-blue-100 dark:bg-blue-900/50 text-blue-800 dark:text-blue-300'
                                }`}>
                                {rubro.tipo}
                              </span>
                            </td>
                            {empresaInfo.tipoEntidad === 'EICE' && (
                              <td className="px-1.5 py-0 text-center text-[11px]">
                                {rubro.centro_costos ? (
                                  <span className={`px-1 py-0.5 rounded text-[11px] ${rubro.centro_costos === 'ACU' ? 'bg-blue-100 dark:bg-blue-900/50 text-blue-800 dark:text-blue-300' :
                                    rubro.centro_costos === 'ALC' ? 'bg-green-100 dark:bg-green-900/50 text-green-800 dark:text-green-300' :
                                      rubro.centro_costos === 'ASE' ? 'bg-orange-100 dark:bg-orange-900/50 text-orange-800 dark:text-orange-300' :
                                        rubro.centro_costos === 'ADM' ? 'bg-purple-100 dark:bg-purple-900/50 text-purple-800 dark:text-purple-300' :
                                          'bg-pres-bg-inset text-pres-text'
                                    }`}>
                                    {rubro.centro_costos}
                                  </span>
                                ) : (
                                  <span className="text-pres-text-muted">-</span>
                                )}
                              </td>
                            )}
                            <td className="px-1.5 py-0 text-[11px]">
                              {rubro.nombre_cuenta || rubro.descripcion}
                            </td>

                            {/* Campos contables */}
                            <td className="px-1.5 py-0 text-right text-[10px] font-mono text-pres-text-secondary">
                              {rubro.cuipo || '-'}
                            </td>
                            <td className="px-1.5 py-0 text-center text-[10px] font-mono text-blue-600 dark:text-blue-400">
                              {rubro.contabilidad_1 || '-'}
                            </td>
                            <td className="px-1.5 py-0 text-center text-[10px] font-mono text-blue-600 dark:text-blue-400">
                              {rubro.contabilidad_2 || '-'}
                            </td>
                            <td className="px-1.5 py-0 text-center text-[10px] text-pres-text-muted">
                              {rubro.contraloria || '-'}
                            </td>

                            <td className="px-1.5 py-0 text-center">
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleAgregarRubro(codigoRubro, index)}
                                className="h-5 w-5 p-0 hover:bg-blue-100 dark:hover:bg-blue-900/30"
                              >
                                <Plus className="h-3 w-3" />
                              </Button>
                            </td>
                            <td className={obtenerEstiloValor(rubro)}>
                              <span
                                title={obtenerTooltipValor(rubro)}
                                onClick={
                                  (puedeModificarPresupuestoInicial(rubro) && esValorEditable(rubro))
                                    ? () => handleEditarRubro(rubro, index)
                                    : undefined
                                }
                              >
                                {formatearValorColombiano(obtenerValorMostrar(rubro))}
                              </span>

                              {/* Indicador visual para rubros post-aprobación */}
                              {presupuestoAprobado && rubro.creado_post_aprobacion && (
                                <span
                                  className="ml-1 text-green-600"
                                  title="Rubro creado después de la aprobación"
                                >
                                  ✨
                                </span>
                              )}
                            </td>
                            <td className="px-1.5 py-0 text-center">
                              <div className="flex items-center justify-center gap-0.5">
                                {/* Botón de editar con validaciones de aprobación */}
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => handleEditarRubro(rubro, index)}
                                  className={`h-4 w-4 p-0 text-[11px] ${puedeEditarRubro(rubro)
                                    ? 'hover:bg-blue-100 dark:hover:bg-blue-900/30 text-blue-600 dark:text-blue-400'
                                    : 'text-pres-text-muted cursor-not-allowed'
                                    }`}
                                  disabled={!puedeEditarRubro(rubro)}
                                  title={
                                    puedeEditarRubro(rubro)
                                      ? `Editar rubro ${codigoRubro}`
                                      : (presupuestoAprobado || modoPostAprobacion) && !rubro.creado_post_aprobacion
                                        ? `🔒 Rubro bloqueado - Solo puede crear nuevos rubros`
                                        : `Editar rubro ${codigoRubro}`
                                  }
                                >
                                  ✏️
                                </Button>

                                {/* Botón de eliminar con validaciones de aprobación */}
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className={`h-4 w-4 p-0 text-[11px] ${puedeEliminarRubro(rubro) && !tieneHijosLocal(codigoRubro)
                                    ? 'hover:bg-red-100 dark:hover:bg-red-900/30 text-red-600 dark:text-red-400'
                                    : 'text-pres-text-muted cursor-not-allowed'
                                    }`}
                                  title={
                                    !puedeEliminarRubro(rubro) && (presupuestoAprobado || modoPostAprobacion) && !rubro.creado_post_aprobacion
                                      ? `🔒 Rubro bloqueado - Solo puede crear nuevos rubros`
                                      : tieneHijosLocal(codigoRubro)
                                        ? `No se puede eliminar: tiene sub-rubros`
                                        : `Eliminar rubro ${codigoRubro}`
                                  }
                                  disabled={!puedeEliminarRubro(rubro) || tieneHijosLocal(codigoRubro)}
                                  onClick={async () => {
                                    if (puedeEliminarRubro(rubro) && !tieneHijosLocal(codigoRubro)) {
                                      try {
                                        await rubrosService.eliminarRubro(rubro.id, tipoPresupuesto)
                                        await actualizarDespuesDeOperacion() // Recargar la lista después de eliminar
                                      } catch (error) {
                                        logger.error('Error al eliminar rubro:', error)
                                      }
                                    }
                                  }}
                                >
                                  🗑️
                                </Button>
                              </div>
                            </td>
                          </tr>

                          {/* Formulario inline después de la fila seleccionada */}
                          {mostrarFormulario && insertarDespuesDe === index && (
                            <FormularioRubroInline
                              tipoPresupuesto={tipoPresupuesto}
                              codigoPadre={codigoPadre}
                              rubroParaEditar={rubroParaEditar as RubroParaEditar | undefined}
                              onGuardar={handleRubroCreado}
                              onCancelar={handleCancelarFormulario}
                              columnas={totalColumnas}
                              estaAprobado={estaAprobado}
                              estaModoPostAprobacion={estaModoPostAprobacion}
                            />
                          )}
                        </React.Fragment>
                      )
                    })
                  )}

                  {/* Formulario al final si no hay inserción específica */}
                  {mostrarFormulario && insertarDespuesDe === -1 && (
                    <FormularioRubroInline
                      tipoPresupuesto={tipoPresupuesto}
                      codigoPadre={codigoPadre}
                      rubroParaEditar={rubroParaEditar as RubroParaEditar | undefined}
                      onGuardar={handleRubroCreado}
                      onCancelar={handleCancelarFormulario}
                      columnas={empresaInfo.tipoEntidad === 'EICE' ? 12 : 11}
                      estaAprobado={estaAprobado}
                      estaModoPostAprobacion={estaModoPostAprobacion}
                    />
                  )}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}