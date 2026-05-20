/**
 * Component: VigenciasHistorial
 * Sistema GESPRECON - Frontend
 *
 * Lista de vigencias cerradas en formato timeline/historial
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { formatISODate } from '@/utils/dateUtils'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  History,
  Lock,
  Calendar,
  Eye,
  AlertTriangle,
  FileText
} from 'lucide-react'
import { useVigencias } from '../hooks/useVigencias'
import type { Vigencia } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface VigenciasHistorialProps {
  onVerVigencia?: (vigencia: Vigencia) => void
}

// ============================================================================
// SUB-COMPONENTS
// ============================================================================

/**
 * Item del timeline
 */
const HistorialItem: React.FC<{
  vigencia: Vigencia
  onVer?: (vigencia: Vigencia) => void
}> = ({ vigencia, onVer }) => {
  return (
    <div className="relative pl-8 pb-6 last:pb-0">
      {/* Línea vertical */}
      <div className="absolute left-[15px] top-0 bottom-0 w-[2px] bg-border last:hidden" />

      {/* Punto en la línea */}
      <div className="absolute left-2 top-1 w-3 h-3 rounded-full bg-gray-400 border-2 border-background" />

      <div className="border rounded-lg p-4 hover:shadow-md transition-shadow bg-card">
        <div className="flex items-start justify-between mb-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Lock className="h-4 w-4 text-gray-600" />
              <h4 className="font-semibold">Vigencia {vigencia.anio}</h4>
              <Badge variant="secondary" className="text-xs">
                Cerrada
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {vigencia.tipo_periodo === 'TRIMESTRAL' ? 'Trimestral' : 'Semestral'}
            </p>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={() => onVer?.(vigencia)}
          >
            <Eye className="h-3 w-3 mr-1" />
            Ver
          </Button>
        </div>

        {/* Fechas */}
        <div className="grid grid-cols-2 gap-3 text-xs mb-3">
          <div className="flex items-center gap-2 text-muted-foreground">
            <Calendar className="h-3 w-3" />
            <span>
              Cerrada:{' '}
              {vigencia.fecha_cierre
                ? formatISODate(vigencia.fecha_cierre, {
                    day: '2-digit',
                    month: 'short',
                    year: 'numeric'
                  })
                : '-'}
            </span>
          </div>
        </div>

        {/* Rezago */}
        {vigencia.tiene_rezago && (
          <div className="flex items-start gap-2 p-2 rounded bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800">
            <AlertTriangle className="h-3 w-3 text-amber-600 shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="text-xs font-medium text-amber-900 dark:text-amber-100">
                Rezago presupuestal
              </p>
              <div className="flex gap-1 mt-1">
                {vigencia.tiene_reservas && (
                  <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">RP</Badge>
                )}
                {vigencia.tiene_cuentas_pagar && (
                  <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">CPP</Badge>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Notas */}
        {vigencia.notas_cierre && (
          <div className="mt-2 flex items-start gap-2 text-xs">
            <FileText className="h-3 w-3 text-muted-foreground shrink-0 mt-0.5" />
            <p className="text-muted-foreground line-clamp-2">
              {vigencia.notas_cierre}
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const VigenciasHistorial: React.FC<VigenciasHistorialProps> = ({
  onVerVigencia
}) => {
  const { vigenciasCerradas, loading } = useVigencias()

  // Ordenar por año descendente
  const vigenciasOrdenadas = [...vigenciasCerradas].sort((a, b) => b.anio - a.anio)

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <History className="h-5 w-5" />
          Historial de Vigencias
        </CardTitle>
      </CardHeader>
      <CardContent>
        {loading && (
          <div className="text-center py-8 text-muted-foreground">
            Cargando historial...
          </div>
        )}

        {!loading && vigenciasOrdenadas.length === 0 && (
          <Alert>
            <History className="h-4 w-4" />
            <AlertDescription>
              No hay vigencias cerradas en el historial.
            </AlertDescription>
          </Alert>
        )}

        {!loading && vigenciasOrdenadas.length > 0 && (
          <ScrollArea className="h-[500px] pr-4">
            <div className="space-y-0">
              {vigenciasOrdenadas.map((vigencia) => (
                <HistorialItem
                  key={vigencia.id}
                  vigencia={vigencia}
                  onVer={onVerVigencia}
                />
              ))}
            </div>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  )
}
