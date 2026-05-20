/**
 * Componente para mostrar el resumen presupuestal de gastos
 * Extraído del FormularioPresupuestoGastos.tsx para reducir su tamaño
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { TrendingUp, TrendingDown, AlertTriangle, Activity } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { formatearMoneda } from '@/lib/utils/formatters'
import type { ResumenPresupuestal } from '../types/presupuesto.types'

interface ResumenPresupuestalGastosProps {
  resumen: ResumenPresupuestal
  loading: boolean
}

export const ResumenPresupuestalGastos: React.FC<ResumenPresupuestalGastosProps> = ({
  resumen,
  loading
}) => {
  if (loading) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <Card key={i} className="gesprecon-stats-card animate-pulse">
            <CardContent className="p-4">
              <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4 mb-2"></div>
              <div className="h-8 bg-slate-200 dark:bg-slate-700 rounded w-1/2"></div>
            </CardContent>
          </Card>
        ))}
      </div>
    )
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {/* Presupuesto Total */}
      <Card className="gesprecon-stats-card group">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-700 dark:text-slate-300">Presupuesto Total</CardTitle>
          <div className="p-1.5 bg-blue-100 dark:bg-blue-900/40 rounded-lg transition-transform duration-300 group-hover:scale-110">
            <Activity className="h-4 w-4 text-blue-600 dark:text-blue-400" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
            {formatearMoneda(resumen.presupuesto_total)}
          </div>
          <Badge variant="outline" className="mt-1 text-xs border-blue-200 dark:border-blue-700/50 text-blue-700 dark:text-blue-300">
            Base Inicial
          </Badge>
        </CardContent>
      </Card>

      {/* Comprometido */}
      <Card className="gesprecon-stats-card group">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-700 dark:text-slate-300">Comprometido</CardTitle>
          <div className="p-1.5 bg-orange-100 dark:bg-orange-900/40 rounded-lg transition-transform duration-300 group-hover:scale-110">
            <TrendingUp className="h-4 w-4 text-orange-600 dark:text-orange-400" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-orange-600 dark:text-orange-400">
            {formatearMoneda(resumen.comprometido_total)}
          </div>
          <Badge variant="secondary" className="mt-1 text-xs bg-orange-100 dark:bg-orange-900/40 text-orange-700 dark:text-orange-300">
            En Ejecución
          </Badge>
        </CardContent>
      </Card>

      {/* Disponible */}
      <Card className="gesprecon-stats-card group">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-700 dark:text-slate-300">Disponible</CardTitle>
          <div className={`p-1.5 rounded-lg transition-transform duration-300 group-hover:scale-110 ${resumen.disponible_total > 0 ? 'bg-green-100 dark:bg-green-900/40' : 'bg-red-100 dark:bg-red-900/40'}`}>
            <TrendingDown className={`h-4 w-4 ${resumen.disponible_total > 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`} />
          </div>
        </CardHeader>
        <CardContent>
          <div className={`text-2xl font-bold ${resumen.disponible_total > 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
            {formatearMoneda(resumen.disponible_total)}
          </div>
          <Badge 
            variant={resumen.disponible_total > 0 ? "default" : "destructive"} 
            className={`mt-1 text-xs ${resumen.disponible_total > 0 ? 'bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300' : 'bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300'}`}
          >
            {resumen.disponible_total > 0 ? 'Disponible' : 'Sin Saldo'}
          </Badge>
        </CardContent>
      </Card>

      {/* CDPs Activos */}
      <Card className="gesprecon-stats-card group">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-700 dark:text-slate-300">CDPs Activos</CardTitle>
          <div className="p-1.5 bg-purple-100 dark:bg-purple-900/40 rounded-lg transition-transform duration-300 group-hover:scale-110">
            <AlertTriangle className="h-4 w-4 text-purple-600 dark:text-purple-400" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-purple-600 dark:text-purple-400">
            {formatearMoneda(resumen.cdps_activos_total)}
          </div>
          <Badge variant="outline" className="mt-1 text-xs border-purple-200 dark:border-purple-700/50 text-purple-700 dark:text-purple-300">
            Reservados
          </Badge>
        </CardContent>
      </Card>
    </div>
  )
}
