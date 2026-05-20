/**
 * Header para la vista de detalle del CDP
 * Muestra número, estado y acciones contextuales
 */

import React from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { X, Edit, CheckCircle, XCircle, Copy, Printer, Building2 } from 'lucide-react'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { formatISODate } from '@/utils/dateUtils'
import { EstadoCDP, ESTADO_CDP_LABELS } from '../types/cdp.types'

// Tipos de operación contractuales (C1-C12)
const TIPOS_OPERACION_CONTRACTUALES = [
  'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12'
]

interface CDPDetalleHeaderProps {
  cdp: DisponibilidadPresupuestal
  onEditar?: () => void
  onCertificar?: () => void
  onAnular?: () => void
  onDuplicar?: () => void
  onImprimir?: () => void
  onCerrar?: () => void
  onIniciarProceso?: () => void // Nuevo: para iniciar proceso de contratación
}

const CDPDetalleHeader: React.FC<CDPDetalleHeaderProps> = ({
  cdp,
  onEditar,
  onCertificar,
  onAnular,
  onDuplicar,
  onImprimir,
  onCerrar,
  onIniciarProceso
}) => {
  // Determinar color del badge según estado
  const getEstadoBadgeColor = (estado?: string) => {
    switch (estado) {
      case EstadoCDP.ELABORADO:
        return 'bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300 border-blue-300 dark:border-blue-800'
      case EstadoCDP.CERTIFICADO:
        return 'bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300 border-green-300 dark:border-green-800'
      case EstadoCDP.ANULADO:
        return 'bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-300 border-red-300 dark:border-red-800'
      case EstadoCDP.EXPIRADO:
        return 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-300 border-gray-300 dark:border-gray-700'
      default:
        return 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-300 border-gray-300 dark:border-gray-700'
    }
  }

  // Determinar qué acciones mostrar según estado
  const puedeEditar = cdp.estado === EstadoCDP.ELABORADO && !cdp.tiene_rps_relacionados
  const puedeCertificar = cdp.estado === EstadoCDP.ELABORADO
  const puedeAnular = cdp.puede_anularse || (
    cdp.estado === EstadoCDP.ELABORADO && !cdp.tiene_rps_relacionados
  )

  // Nuevo: Puede iniciar proceso de contratación si está certificado y es tipo contractual
  const puedeIniciarProceso =
    cdp.estado === EstadoCDP.CERTIFICADO &&
    cdp.activo &&
    TIPOS_OPERACION_CONTRACTUALES.includes(cdp.tipo_operacion || '')

  return (
    <div className="flex items-center justify-between gap-4 pb-4 border-b border-pres-border transition-colors">
      {/* Información del CDP */}
      <div className="flex-1">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold text-pres-text transition-colors">
            {cdp.numero_cdp || 'CDP Sin Número'}
          </h1>
          <Badge
            variant="outline"
            className={`${getEstadoBadgeColor(cdp.estado)} font-semibold`}
          >
            {ESTADO_CDP_LABELS[cdp.estado as EstadoCDP] || cdp.estado}
          </Badge>
        </div>
        <p className="text-sm text-pres-text-secondary mt-1 transition-colors">
          Vigencia {cdp.vigencia_fiscal || cdp.vigencia} {cdp.fecha_expedicion || cdp.fecha_elaboracion ? '• ' : ''}
          {(cdp.fecha_expedicion || cdp.fecha_elaboracion) && `Expedido el ${formatISODate((cdp.fecha_expedicion || cdp.fecha_elaboracion) as string)}`}
        </p>
      </div>

      {/* Acciones */}
      <div className="flex items-center gap-2">
        {/* Editar */}
        {puedeEditar && onEditar && (
          <Button
            onClick={onEditar}
            variant="outline"
            size="sm"
            className="gap-2"
          >
            <Edit className="h-4 w-4" />
            Editar
          </Button>
        )}

        {/* Certificar */}
        {puedeCertificar && onCertificar && (
          <Button
            onClick={onCertificar}
            variant="default"
            size="sm"
            className="gap-2 bg-green-600 hover:bg-green-700"
          >
            <CheckCircle className="h-4 w-4" />
            Certificar
          </Button>
        )}

        {/* Iniciar Proceso de Contratación - Nuevo según SIA OBSERVA */}
        {puedeIniciarProceso && onIniciarProceso && (
          <Button
            onClick={onIniciarProceso}
            variant="default"
            size="sm"
            className="gap-2 bg-purple-600 hover:bg-purple-700"
            title="Iniciar proceso de contratación según SIA OBSERVA"
          >
            <Building2 className="h-4 w-4" />
            Iniciar Proceso
          </Button>
        )}

        {/* Anular */}
        {puedeAnular && onAnular && (
          <Button
            onClick={onAnular}
            variant="outline"
            size="sm"
            className="gap-2 text-red-600 border-red-300 hover:bg-red-50"
          >
            <XCircle className="h-4 w-4" />
            Anular
          </Button>
        )}

        {/* Duplicar */}
        {onDuplicar && (
          <Button
            onClick={onDuplicar}
            variant="outline"
            size="sm"
            className="gap-2"
          >
            <Copy className="h-4 w-4" />
            Duplicar
          </Button>
        )}

        {/* Imprimir */}
        {onImprimir && (
          <Button
            onClick={onImprimir}
            variant="outline"
            size="sm"
            className="gap-2"
          >
            <Printer className="h-4 w-4" />
            Imprimir
          </Button>
        )}

        {/* Cerrar */}
        {onCerrar && (
          <Button
            onClick={onCerrar}
            variant="ghost"
            size="sm"
            className="h-8 w-8 p-0"
          >
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>
    </div>
  )
}

export default CDPDetalleHeader
