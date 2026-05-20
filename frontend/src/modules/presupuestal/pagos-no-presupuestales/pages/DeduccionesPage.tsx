/**
 * Página de gestión de Deducciones Presupuestales
 * Permite listar, filtrar, seleccionar y acumular deducciones para pago
 */
import React, { useState, useCallback } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Receipt } from 'lucide-react'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import { useDeducciones, useResumenDeducciones, useAcumularDeducciones } from '../hooks/useDeducciones'
import { DeduccionesTable } from '../components/DeduccionesTable'
import { ResumenDeduccionesCard } from '../components/ResumenDeduccionesCard'
import type { FiltrosDeducciones } from '../types/pagos-no-presupuestales.types'

const pagoColors = getWorkflowColors('pago')

export function DeduccionesPage() {
  const { vigenciaActual } = useVigencia()
  const vigencia = vigenciaActual?.anio

  const [filtros, setFiltros] = useState<FiltrosDeducciones>({
    vigencia_fiscal: vigencia,
    page: 1,
    page_size: 20,
  })
  const [seleccionadas, setSeleccionadas] = useState<number[]>([])

  const { data: deduccionesData, isLoading } = useDeducciones({
    ...filtros,
    vigencia_fiscal: vigencia,
  })
  const { data: resumen, isLoading: loadingResumen } = useResumenDeducciones(vigencia)
  const acumularMutation = useAcumularDeducciones()

  const handleFiltrosChange = useCallback((nuevosFiltros: FiltrosDeducciones) => {
    setFiltros(nuevosFiltros)
    setSeleccionadas([])
  }, [])

  const handleAcumular = useCallback(() => {
    if (seleccionadas.length === 0) return
    acumularMutation.mutate(
      { deduccion_ids: seleccionadas },
      {
        onSuccess: () => setSeleccionadas([]),
      },
    )
  }, [seleccionadas, acumularMutation])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className={cn('p-2 rounded-lg', pagoColors.headerBg)}>
          <Receipt className={cn('h-6 w-6', pagoColors.icon)} />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Deducciones Presupuestales</h1>
          <p className="text-sm text-muted-foreground">
            Retenciones y descuentos generados por pagos presupuestales
            {vigencia && ` — Vigencia ${vigencia}`}
          </p>
        </div>
      </div>

      <Tabs defaultValue="listado">
        <TabsList>
          <TabsTrigger value="resumen">Resumen</TabsTrigger>
          <TabsTrigger value="listado">Listado</TabsTrigger>
        </TabsList>

        <TabsContent value="resumen" className="mt-4">
          <ResumenDeduccionesCard resumen={resumen} isLoading={loadingResumen} />
        </TabsContent>

        <TabsContent value="listado" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Deducciones</CardTitle>
              <CardDescription>
                Seleccione deducciones en estado &quot;Causada&quot; y acumúlelas para generar órdenes de pago.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <DeduccionesTable
                deducciones={deduccionesData?.results ?? []}
                isLoading={isLoading}
                filtros={filtros}
                onFiltrosChange={handleFiltrosChange}
                seleccionadas={seleccionadas}
                onSeleccionChange={setSeleccionadas}
                onAcumular={handleAcumular}
                acumulando={acumularMutation.isPending}
              />

              {/* Paginación simple */}
              {deduccionesData && deduccionesData.count > (filtros.page_size || 20) && (
                <div className="flex items-center justify-between mt-4">
                  <p className="text-sm text-muted-foreground">
                    {deduccionesData.count} resultado(s)
                  </p>
                  <div className="flex gap-2">
                    <button
                      className="text-sm underline disabled:opacity-50 disabled:no-underline"
                      disabled={!deduccionesData.previous}
                      onClick={() => setFiltros((f) => ({ ...f, page: (f.page || 1) - 1 }))}
                    >
                      Anterior
                    </button>
                    <button
                      className="text-sm underline disabled:opacity-50 disabled:no-underline"
                      disabled={!deduccionesData.next}
                      onClick={() => setFiltros((f) => ({ ...f, page: (f.page || 1) + 1 }))}
                    >
                      Siguiente
                    </button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
