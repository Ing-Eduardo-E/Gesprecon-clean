/**
 * Componente de estadísticas para Registros Presupuestales
 * Muestra métricas GLOBALES (no paginadas) del estado de los RPs
 * 
 * Las estadísticas son independientes de la paginación de la tabla principal
 * y reflejan el estado real de TODOS los RPs en la base de datos.
 * 
 * Incluye:
 * - Animación hover con scale
 * - Filtrado por estado al hacer clic
 * - Indicador visual del estado activo
 */

import React, { useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { FileCheck, Loader2, XCircle, FileText, Clock, CheckCircle2 } from 'lucide-react'
import type { EstadisticasRP as EstadisticasRPType } from '../types/rp.types'
import { EstadoRP } from '../types/rp.types'

interface EstadisticasRPProps {
  estadisticas?: EstadisticasRPType
  isLoading?: boolean
  onFiltrarPorEstado?: (estado: EstadoRP | 'ALL') => void
  estadoActual?: EstadoRP | 'ALL'
}

const EstadisticasRP: React.FC<EstadisticasRPProps> = React.memo(function EstadisticasRP({
  estadisticas,
  isLoading = false,
  onFiltrarPorEstado,
  estadoActual = 'ALL'
}) {
  const formatearValor = useCallback((valor: number | undefined) => {
    if (!valor) return '$0'
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(valor)
  }, [])

  const handleCardClick = useCallback((estado: EstadoRP | 'ALL') => {
    onFiltrarPorEstado?.(estado)
  }, [onFiltrarPorEstado])

  const isActive = (estado: EstadoRP | 'ALL') => estadoActual === estado

  // Obtener valores por estado
  const totalBorrador = estadisticas?.total_por_estado?.BORRADOR || 0
  const totalExpedidos = estadisticas?.total_expedidos || 0
  const totalAnulados = estadisticas?.total_anulados || 0
  const totalEjecutados = estadisticas?.total_por_estado?.EJECUTADO || 0
  const totalParcialmenteEjecutados = estadisticas?.total_por_estado?.PARCIALMENTE_EJECUTADO || 0

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
      {/* Total RPs (Global) */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive('ALL') 
            ? 'ring-2 ring-blue-500 bg-blue-50 dark:bg-blue-950/40 dark:ring-blue-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick('ALL')}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <FileText className="h-3 w-3" />
            Total RPs
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              estadisticas?.total_rps || 0
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Todos los estados
          </p>
        </CardContent>
      </Card>

      {/* RPs en Borrador */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive(EstadoRP.BORRADOR) 
            ? 'ring-2 ring-yellow-500 bg-yellow-50 dark:bg-yellow-950/40 dark:ring-yellow-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick(EstadoRP.BORRADOR)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <Clock className="h-3 w-3" />
            Borrador
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              totalBorrador
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Pendientes
          </p>
        </CardContent>
      </Card>

      {/* RPs Expedidos */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive(EstadoRP.EXPEDIDO) 
            ? 'ring-2 ring-green-500 bg-green-50 dark:bg-green-950/40 dark:ring-green-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick(EstadoRP.EXPEDIDO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <FileCheck className="h-3 w-3" />
            Expedidos
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-green-600 dark:text-green-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              totalExpedidos
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {formatearValor(estadisticas?.valor_total_expedido)}
          </p>
        </CardContent>
      </Card>

      {/* RPs Parcialmente Ejecutados */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive(EstadoRP.PARCIALMENTE_EJECUTADO) 
            ? 'ring-2 ring-orange-500 bg-orange-50 dark:bg-orange-950/40 dark:ring-orange-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick(EstadoRP.PARCIALMENTE_EJECUTADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <Clock className="h-3 w-3" />
            Parcial
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-orange-600 dark:text-orange-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              totalParcialmenteEjecutados
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            En ejecución
          </p>
        </CardContent>
      </Card>

      {/* RPs Ejecutados */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive(EstadoRP.EJECUTADO) 
            ? 'ring-2 ring-emerald-500 bg-emerald-50 dark:bg-emerald-950/40 dark:ring-emerald-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick(EstadoRP.EJECUTADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <CheckCircle2 className="h-3 w-3" />
            Ejecutados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              totalEjecutados
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Completados
          </p>
        </CardContent>
      </Card>

      {/* RPs Anulados */}
      <Card 
        className={`cursor-pointer transition-all hover:shadow-md hover:scale-105 ${
          isActive(EstadoRP.ANULADO) 
            ? 'ring-2 ring-red-500 bg-red-50 dark:bg-red-950/40 dark:ring-red-400' 
            : 'border-pres-border'
        }`}
        onClick={() => handleCardClick(EstadoRP.ANULADO)}
      >
        <CardHeader className="pb-2 pt-3">
          <CardTitle className="text-xs font-medium text-muted-foreground flex items-center gap-1 transition-colors">
            <XCircle className="h-3 w-3" />
            Anulados
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-0 pb-3">
          <div className="text-2xl font-bold text-red-600 dark:text-red-400">
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              totalAnulados
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Sin efecto
          </p>
        </CardContent>
      </Card>
    </div>
  )
})

export default EstadisticasRP