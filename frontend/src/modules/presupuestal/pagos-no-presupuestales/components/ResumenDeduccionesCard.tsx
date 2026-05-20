/**
 * Tarjetas de resumen de deducciones
 * Muestra totales por estado y desglose por tipo de deducción
 */
import React, { memo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Loader2, Receipt, PackageCheck, CreditCard, Ban } from 'lucide-react'
import { cn } from '@/lib/theme'
import type { ResumenDeducciones } from '../types/pagos-no-presupuestales.types'

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)

type ResumenDeduccionesCardProps = {
  resumen: ResumenDeducciones | undefined
  isLoading: boolean
}

export const ResumenDeduccionesCard = memo(function ResumenDeduccionesCard({
  resumen,
  isLoading,
}: ResumenDeduccionesCardProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-32">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  if (!resumen) return null

  const tarjetas = [
    {
      titulo: 'Causadas',
      valor: resumen.total_causadas,
      icono: Receipt,
      color: 'text-yellow-600 dark:text-yellow-400',
      bgIcon: 'bg-yellow-100 dark:bg-yellow-900/30',
    },
    {
      titulo: 'Acumuladas',
      valor: resumen.total_acumuladas,
      icono: PackageCheck,
      color: 'text-blue-600 dark:text-blue-400',
      bgIcon: 'bg-blue-100 dark:bg-blue-900/30',
    },
    {
      titulo: 'Pagadas',
      valor: resumen.total_pagadas,
      icono: CreditCard,
      color: 'text-emerald-600 dark:text-emerald-400',
      bgIcon: 'bg-emerald-100 dark:bg-emerald-900/30',
    },
    {
      titulo: 'Anuladas',
      valor: resumen.total_anuladas,
      icono: Ban,
      color: 'text-red-600 dark:text-red-400',
      bgIcon: 'bg-red-100 dark:bg-red-900/30',
    },
  ]

  return (
    <div className="space-y-4">
      {/* Tarjetas de totales por estado */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {tarjetas.map((t) => (
          <Card key={t.titulo}>
            <CardContent className="pt-6">
              <div className="flex items-center">
                <div className={cn('h-10 w-10 rounded-full flex items-center justify-center', t.bgIcon)}>
                  <t.icono className={cn('h-5 w-5', t.color)} />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-muted-foreground">{t.titulo}</p>
                  <p className={cn('text-xl font-bold tabular-nums', t.color)}>
                    {formatCurrency(t.valor)}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Desglose por tipo */}
      {resumen.por_tipo.length > 0 && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">Desglose por tipo</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {resumen.por_tipo.map((item) => (
                <div key={item.tipo_deduccion} className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">
                    {item.label}{' '}
                    <span className="text-xs">({item.cantidad})</span>
                  </span>
                  <span className="font-medium tabular-nums">{formatCurrency(item.total)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
})
