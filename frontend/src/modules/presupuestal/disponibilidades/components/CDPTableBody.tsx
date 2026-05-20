import React, { memo } from 'react'
import { formatISODate } from '@/utils/dateUtils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Download, Edit, Eye, XCircle, Building2 } from 'lucide-react'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { EstadoCDP } from '../types/cdp.types'

// Tipos de operación contractuales (C1-C12) que permiten iniciar proceso
const TIPOS_OPERACION_CONTRACTUALES = [
  'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12'
]

/** Formatea fecha ISO para visualización */
const formatearFecha = (fecha: string | undefined): string => {
  if (!fecha) return 'Fecha inválida'
  return formatISODate(fecha) || 'Fecha inválida'
}

/** Formatea valor como moneda COP */
const formatearValor = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2
  }).format(valor)
}

/** Devuelve variante de Badge según estado del CDP */
const getBadgeVariant = (estado: EstadoCDP) => {
  switch (estado) {
    case EstadoCDP.CERTIFICADO:
      return 'default'
    case EstadoCDP.ELABORADO:
      return 'secondary'
    case EstadoCDP.ANULADO:
      return 'destructive'
    case EstadoCDP.EXPIRADO:
      return 'outline'
    default:
      return 'default'
  }
}

interface CDPTableBodyProps {
  cdpsFiltrados: DisponibilidadPresupuestal[]
  vigenciaActual: number | null
  loading: boolean
  error: string | null
  onVerCDP: (cdp: DisponibilidadPresupuestal) => void
  onEditarCDP: (id: number) => void
  onEliminarCDP: (id: number) => void
  onVerDetalleCDP?: (id: number) => void
  onDescargarPDF?: (cdp: DisponibilidadPresupuestal) => void
  onIniciarProceso?: (cdp: DisponibilidadPresupuestal) => void // Nuevo: iniciar proceso de contratación
}

export const CDPTableBody: React.FC<CDPTableBodyProps> = ({
  cdpsFiltrados,
  vigenciaActual,
  loading,
  error,
  onVerCDP,
  onEditarCDP,
  onEliminarCDP,
  onVerDetalleCDP,
  onDescargarPDF,
  onIniciarProceso
}) => {

  const puedeEditarse = (cdp: DisponibilidadPresupuestal) => {
    return cdp.estado === EstadoCDP.ELABORADO && !cdp.tiene_rps_relacionados
  }

  const puedeAnularse = (cdp: DisponibilidadPresupuestal) => {
    return cdp.estado === EstadoCDP.ELABORADO && !cdp.tiene_rps_relacionados
  }

  const puedeIniciarProceso = (cdp: DisponibilidadPresupuestal) => {
    return (
      cdp.estado === EstadoCDP.CERTIFICADO &&
      cdp.activo !== false &&
      TIPOS_OPERACION_CONTRACTUALES.includes(cdp.tipo_operacion || '')
    )
  }

  return (
    <>
      {error && (
        <div className="text-xs text-red-600 mb-2">{error}</div>
      )}

      <Table>
        <TableHeader className="bg-pres-bg-inset border-b-2 border-pres-border">
          <TableRow className="text-xs hover:bg-transparent">
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Número CDP</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Fecha Expedición</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Rubro</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Valor</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Estado</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Elaborado por</TableHead>
            <TableHead className="h-8 text-pres-text-secondary font-semibold">Objeto del Gasto</TableHead>
            <TableHead className="w-20 h-8 text-pres-text-secondary font-semibold">Acciones</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {!loading && cdpsFiltrados.map((cdp) => (
            <TableRow key={cdp.id} className="text-xs border-b border-pres-border hover:bg-pres-bg-inset transition-colors">
              <TableCell className="py-1">
                <div className="font-medium text-pres-text text-xs">
                  {cdp.numero_cdp}
                </div>
              </TableCell>
              <TableCell className="py-1">
                <div className="text-xs text-pres-text">
                  {cdp.fecha_expedicion || cdp.fecha_elaboracion
                    ? formatearFecha(cdp.fecha_expedicion || cdp.fecha_elaboracion)
                    : 'Sin fecha'
                  }
                </div>
              </TableCell>
              <TableCell className="py-1">
                {/* Información de rubros - con soporte multirrubro */}
                {cdp.detalles && cdp.detalles.length > 1 ? (
                  <div>
                    <div className="text-xs text-pres-text-secondary mb-1">Multirrubro ({cdp.detalles.length} líneas)</div>
                    {cdp.detalles.map((detalle, index) => (
                      <div key={index} className="text-[10px] mb-0.5">
                        <span className="font-mono text-pres-text">
                          {detalle.rubro_info?.codigo_completo || `Línea ${index + 1}`}
                        </span>
                        <span className="text-pres-text-secondary ml-1">
                          {formatearValor(detalle.valor)}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div>
                    <div className="text-xs font-mono text-pres-text">
                      {cdp.rubro_presupuestal_codigo || `Rubro ${cdp.rubro_presupuestal}`}
                    </div>
                    {cdp.rubro_presupuestal_nombre && (
                      <div className="text-[10px] text-pres-text-secondary">
                        {cdp.rubro_presupuestal_nombre}
                      </div>
                    )}
                  </div>
                )}
              </TableCell>
              <TableCell className="py-1">
                <div className="text-xs font-semibold text-green-700 dark:text-green-400">
                  {formatearValor(cdp.valor_solicitado)}
                </div>
              </TableCell>
              <TableCell className="py-1">
                <Badge
                  variant={getBadgeVariant(cdp.estado || EstadoCDP.ELABORADO)}
                  className="text-[10px] px-1 py-0"
                >
                  {cdp.estado || 'ELABORADO'}
                </Badge>
              </TableCell>
              <TableCell className="py-1">
                <div className="text-xs text-pres-text">
                  {cdp.elaborado_por_nombre || cdp.elaborado_por || 'Sin especificar'}
                </div>
              </TableCell>
              <TableCell className="py-1">
                <div className="text-xs max-w-48 truncate text-pres-text" title={cdp.objeto_gasto}>
                  {cdp.objeto_gasto || 'Sin especificar'}
                </div>
              </TableCell>
              <TableCell className="py-1">
                <div className="flex gap-1">
                  {/* Botón Ver Detalle */}
                  <div title="Ver detalle completo del CDP">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => cdp.id && onVerDetalleCDP ? onVerDetalleCDP(cdp.id) : onVerCDP(cdp)}
                      className="h-6 w-6 p-0 hover:bg-blue-100 dark:hover:bg-blue-900/20"
                    >
                      <Eye className="h-3 w-3" />
                    </Button>
                  </div>

                  {/* Botón Editar */}
                  <div title={
                    puedeEditarse(cdp)
                      ? "Editar CDP"
                      : cdp.estado !== EstadoCDP.ELABORADO
                        ? `No se puede editar - Estado: ${cdp.estado}`
                        : "No se puede editar - Tiene RPs relacionados"
                  }>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => cdp.id && puedeEditarse(cdp) && onEditarCDP(cdp.id)}
                      className={`h-6 w-6 p-0 ${puedeEditarse(cdp)
                        ? 'hover:bg-green-100 dark:hover:bg-green-900/20 text-green-600 hover:text-green-700'
                        : 'text-pres-text-muted cursor-not-allowed'
                        }`}
                      disabled={!cdp.id || !puedeEditarse(cdp)}
                    >
                      <Edit className="h-3 w-3" />
                    </Button>
                  </div>

                  {/* Botón Anular */}
                  <div title={
                    puedeAnularse(cdp)
                      ? "Anular CDP"
                      : cdp.estado === EstadoCDP.ANULADO
                        ? "CDP ya está anulado"
                        : cdp.estado === EstadoCDP.EXPIRADO
                          ? "CDP ya está expirado"
                          : cdp.estado === EstadoCDP.CERTIFICADO
                            ? "No se puede anular - CDP certificado con RPs relacionados"
                            : cdp.tiene_rps_relacionados
                              ? "No se puede anular - Tiene RPs relacionados"
                              : "No se puede anular - Estado no válido"
                  }>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => cdp.id && puedeAnularse(cdp) && onEliminarCDP(cdp.id)}
                      className={`h-6 w-6 p-0 ${puedeAnularse(cdp)
                        ? 'hover:bg-red-100 dark:hover:bg-red-900/20 text-red-600 hover:text-red-700'
                        : 'text-pres-text-muted cursor-not-allowed'
                        }`}
                      disabled={!cdp.id || !puedeAnularse(cdp)}
                    >
                      <XCircle className="h-3 w-3" />
                    </Button>
                  </div>

                  {/* Botón Iniciar Proceso de Contratación (SIA OBSERVA) */}
                  {onIniciarProceso && (
                    <div title={
                      puedeIniciarProceso(cdp)
                        ? "Iniciar proceso de contratación"
                        : cdp.estado !== EstadoCDP.CERTIFICADO
                          ? `Solo CDPs certificados pueden iniciar proceso`
                          : !TIPOS_OPERACION_CONTRACTUALES.includes(cdp.tipo_operacion || '')
                            ? "Tipo de operación no es contractual"
                            : "No se puede iniciar proceso"
                    }>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => puedeIniciarProceso(cdp) && onIniciarProceso(cdp)}
                        className={`h-6 w-6 p-0 ${puedeIniciarProceso(cdp)
                          ? 'hover:bg-purple-100 dark:hover:bg-purple-900/20 text-purple-600 hover:text-purple-700'
                          : 'text-pres-text-muted cursor-not-allowed'
                          }`}
                        disabled={!puedeIniciarProceso(cdp)}
                      >
                        <Building2 className="h-3 w-3" />
                      </Button>
                    </div>
                  )}

                  {/* Botón Descargar PDF */}
                  {onDescargarPDF && (
                    <div title="Descargar PDF del CDP">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onDescargarPDF(cdp)}
                        className="h-6 w-6 p-0 hover:bg-indigo-100 dark:hover:bg-indigo-900/20 text-indigo-600 hover:text-indigo-700"
                        disabled={!cdp.id}
                      >
                        <Download className="h-3 w-3" />
                      </Button>
                    </div>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}

          {loading && (
            <TableRow>
              <TableCell colSpan={8} className="py-4 text-center text-xs text-pres-text-secondary">
                Cargando CDPs...
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>

      {!vigenciaActual && (
        <div className="text-center py-6">
          <div className="text-pres-text-secondary text-xs">
            Seleccione una vigencia para ver los CDPs disponibles
          </div>
        </div>
      )}

      {vigenciaActual && !loading && cdpsFiltrados.length === 0 && (
        <div className="text-center py-6">
          <div className="text-pres-text-secondary text-xs">
            No se encontraron CDPs para la vigencia {vigenciaActual} que coincidan con los filtros aplicados
          </div>
        </div>
      )}
    </>
  )
}

export default memo(CDPTableBody)