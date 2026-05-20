/**
 * Component: RezagoPresupuestalPanel
 * Sistema GESPRECON - Frontend
 *
 * Panel para mostrar vigencias con rezago presupuestal
 * Alertas sobre RP y CPP pendientes de vigencias cerradas
 */

import React from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { formatISODate } from '@/utils/dateUtils'
import {
  AlertTriangle,
  Eye,
  FileWarning,
  TrendingUp,
  Calendar
} from 'lucide-react'
import { useVigencias } from '../hooks/useVigencias'
import type { Vigencia } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface RezagoPresupuestalPanelProps {
  onVerVigencia?: (vigencia: Vigencia) => void
}

// ============================================================================
// SUB-COMPONENTS
// ============================================================================

/**
 * Fila de vigencia con rezago
 */
const RezagoRow: React.FC<{
  vigencia: Vigencia
  onVer?: (vigencia: Vigencia) => void
}> = ({ vigencia, onVer }) => {
  return (
    <div className="flex items-center justify-between p-4 border rounded-lg hover:bg-muted/50 transition-colors">
      <div className="flex items-start gap-3 flex-1">
        <div className="rounded-full p-2 bg-amber-100 dark:bg-amber-900/20">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
        </div>

        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <h4 className="font-semibold">Vigencia {vigencia.anio}</h4>
            <Badge variant="secondary" className="text-xs">
              {vigencia.tipo_periodo}
            </Badge>
          </div>

          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
            <Calendar className="h-3 w-3" />
            <span>
              Cerrada:{' '}
              {vigencia.fecha_cierre
                ? formatISODate(vigencia.fecha_cierre)
                : '-'}
            </span>
          </div>

          <div className="flex gap-2">
            {vigencia.tiene_reservas && (
              <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">
                <FileWarning className="h-3 w-3 mr-1" />
                Reservas Presupuestales
              </Badge>
            )}
            {vigencia.tiene_cuentas_pagar && (
              <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">
                <TrendingUp className="h-3 w-3 mr-1" />
                Cuentas Por Pagar
              </Badge>
            )}
          </div>
        </div>
      </div>

      <Button
        variant="outline"
        size="sm"
        onClick={() => onVer?.(vigencia)}
      >
        <Eye className="h-4 w-4 mr-2" />
        Ver detalles
      </Button>
    </div>
  )
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const RezagoPresupuestalPanel: React.FC<RezagoPresupuestalPanelProps> = ({
  onVerVigencia
}) => {
  const { vigenciasConRezago, loading } = useVigencias()

  // Ordenar por año descendente
  const vigenciasOrdenadas = [...vigenciasConRezago].sort((a, b) => b.anio - a.anio)

  // Estadísticas
  const totalRP = vigenciasConRezago.filter(v => v.tiene_reservas).length
  const totalCPP = vigenciasConRezago.filter(v => v.tiene_cuentas_pagar).length

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-600" />
              Rezago Presupuestal
            </CardTitle>
            <CardDescription className="mt-2">
              Vigencias cerradas con Reservas Presupuestales (RP) o Cuentas Por Pagar (CPP) pendientes
            </CardDescription>
          </div>

          {vigenciasConRezago.length > 0 && (
            <div className="flex gap-2">
              <div className="text-center px-3 py-2 rounded-lg bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800">
                <p className="text-2xl font-bold text-amber-600">
                  {vigenciasConRezago.length}
                </p>
                <p className="text-xs text-muted-foreground">
                  Con rezago
                </p>
              </div>
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent>
        {loading && (
          <div className="text-center py-8 text-muted-foreground">
            Cargando información de rezago...
          </div>
        )}

        {!loading && vigenciasConRezago.length === 0 && (
          <Alert variant="default" className="bg-green-100 dark:bg-green-900/30 border-green-300 dark:border-green-700">
            <AlertDescription className="flex items-center gap-2 text-green-900 dark:text-green-300">
              <span className="font-medium">¡Sin rezago presupuestal!</span>
              No hay vigencias cerradas con RP o CPP pendientes.
            </AlertDescription>
          </Alert>
        )}

        {!loading && vigenciasConRezago.length > 0 && (
          <div className="space-y-4">
            {/* Estadísticas resumidas */}
            <div className="grid grid-cols-2 gap-3 p-4 bg-muted/50 rounded-lg border">
              <div className="flex items-center gap-3">
                <div className="rounded-full p-2 bg-amber-100 dark:bg-amber-900/20">
                  <FileWarning className="h-4 w-4 text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{totalRP}</p>
                  <p className="text-xs text-muted-foreground">
                    Vigencias con RP
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <div className="rounded-full p-2 bg-amber-100 dark:bg-amber-900/20">
                  <TrendingUp className="h-4 w-4 text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{totalCPP}</p>
                  <p className="text-xs text-muted-foreground">
                    Vigencias con CPP
                  </p>
                </div>
              </div>
            </div>

            {/* Lista de vigencias con rezago */}
            <div className="space-y-3">
              {vigenciasOrdenadas.map((vigencia) => (
                <RezagoRow
                  key={vigencia.id}
                  vigencia={vigencia}
                  onVer={onVerVigencia}
                />
              ))}
            </div>

            {/* Info adicional */}
            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription className="text-sm">
                <strong>Recordatorio:</strong> El rezago presupuestal debe ser gestionado
                y fenecido antes del 31 de enero del segundo año siguiente, según el
                Decreto 111/1996.
              </AlertDescription>
            </Alert>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
