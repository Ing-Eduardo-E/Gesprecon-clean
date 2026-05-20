/**
 * Componente EstadisticasCatalogoMaestro
 * Muestra las estadísticas de un catálogo maestro (SuperAdmin)
 * Diseño GESPRECON con iconos coloridos y cards transparentes
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { BarChart3, CheckCircle2, Layers } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useEstadisticasCatalogoMaestro } from '../hooks/useCatalogosMaestros'
import type { TipoCatalogo } from '../types/catalogos.types'

interface EstadisticasCatalogoMaestroProps {
  tipoCatalogo: TipoCatalogo
}

export const EstadisticasCatalogoMaestro: React.FC<EstadisticasCatalogoMaestroProps> = ({
  tipoCatalogo,
}) => {
  const { data: stats, isLoading, error } = useEstadisticasCatalogoMaestro(tipoCatalogo)

  if (isLoading) {
    return (
      <Card className="gesprecon-card-transparent border-0">
        <CardContent className="p-6">
          <div className="animate-pulse space-y-4">
            <div className="h-4 bg-slate-200 rounded w-3/4"></div>
            <div className="h-4 bg-slate-200 rounded w-1/2"></div>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error || !stats) {
    return (
      <Card className="gesprecon-card-transparent border-0">
        <CardContent className="p-6">
          <p className="text-sm text-slate-500">Error al cargar estadísticas</p>
        </CardContent>
      </Card>
    )
  }

  const metricas = [
    {
      titulo: 'Total Rubros',
      valor: stats.total_rubros,
      icon: BarChart3,
      color: 'bg-blue-500/20 text-blue-400',
    },
    {
      titulo: 'Cuentas Finales',
      valor: stats.cuentas_finales,
      icon: CheckCircle2,
      color: 'bg-green-500/20 text-green-400',
    },
    {
      titulo: 'Cuentas Auxiliares',
      valor: stats.cuentas_auxiliares,
      icon: Layers,
      color: 'bg-purple-500/20 text-purple-400',
    },
  ]

  return (
    <Card className="gesprecon-card-transparent border-0">
      <CardHeader>
        <CardTitle className="flex items-center space-x-2 text-lg">
          <BarChart3 className="w-5 h-5 text-slate-600" />
          <span>Estadísticas del Catálogo</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Métricas principales */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {metricas.map((metrica) => (
            <div
              key={metrica.titulo}
              className="bg-white rounded-lg p-4 border border-slate-200"
            >
              <div className="flex items-center space-x-3">
                <div
                  className={cn(
                    'w-10 h-10 rounded-full flex items-center justify-center',
                    metrica.color
                  )}
                >
                  <metrica.icon className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-800">
                    {metrica.valor.toLocaleString()}
                  </p>
                  <p className="text-xs text-slate-500">{metrica.titulo}</p>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Distribución por nivel */}
        {Object.keys(stats.por_nivel).length > 0 && (
          <div>
            <h4 className="text-sm font-semibold text-slate-700 mb-3">
              Distribución por Nivel
            </h4>
            <div className="grid grid-cols-3 md:grid-cols-6 gap-2">
              {Object.entries(stats.por_nivel)
                .sort(([a], [b]) => parseInt(a) - parseInt(b))
                .map(([nivel, cantidad]) => (
                  <div
                    key={nivel}
                    className="bg-slate-50 rounded-lg p-3 text-center border border-slate-200"
                  >
                    <p className="text-lg font-bold text-slate-800">{cantidad}</p>
                    <p className="text-xs text-slate-500">Nivel {nivel}</p>
                  </div>
                ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default EstadisticasCatalogoMaestro
