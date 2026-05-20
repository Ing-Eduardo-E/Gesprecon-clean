/**
 * Página de gestión de Órdenes de Pago No Presupuestal
 * Permite listar, crear, pagar y anular órdenes de pago
 */
import React, { useState, useCallback } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Plus, FileText } from 'lucide-react'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import { useDeducciones } from '../hooks/useDeducciones'
import {
  useOrdenesPagoNP,
  useCrearOrdenPagoNP,
  usePagarOrdenNP,
  useAnularOrdenNP,
} from '../hooks/useOrdenesPago'
import { OrdenesTable } from '../components/OrdenesTable'
import { CrearOrdenPagoModal } from '../components/CrearOrdenPagoModal'
import { PagarOrdenModal } from '../components/PagarOrdenModal'
import { DetalleOrdenModal } from '../components/DetalleOrdenModal'
import { EstadoDeduccion } from '../types/pagos-no-presupuestales.types'
import type {
  OrdenPagoNoPresupuestal,
  FiltrosOrdenesPago,
  CrearOrdenPagoData,
  PagarOrdenData,
} from '../types/pagos-no-presupuestales.types'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Textarea } from '@/components/ui/textarea'

const pagoColors = getWorkflowColors('pago')

export function OrdenesPagoPage() {
  const { vigenciaActual } = useVigencia()
  const vigencia = vigenciaActual?.anio

  // Estado de filtros
  const [filtros, setFiltros] = useState<FiltrosOrdenesPago>({
    vigencia_fiscal: vigencia,
    page: 1,
    page_size: 20,
  })

  // Modales
  const [showCrear, setShowCrear] = useState(false)
  const [ordenPagar, setOrdenPagar] = useState<OrdenPagoNoPresupuestal | null>(null)
  const [ordenDetalle, setOrdenDetalle] = useState<OrdenPagoNoPresupuestal | null>(null)
  const [ordenAnular, setOrdenAnular] = useState<OrdenPagoNoPresupuestal | null>(null)
  const [motivoAnulacion, setMotivoAnulacion] = useState('')

  // Queries
  const { data: ordenesData, isLoading } = useOrdenesPagoNP({
    ...filtros,
    vigencia_fiscal: vigencia,
  })

  // Para el modal de crear: listar deducciones acumuladas
  const { data: deduccionesAcumuladas } = useDeducciones(
    showCrear ? { estado: EstadoDeduccion.ACUMULADA, vigencia_fiscal: vigencia, page_size: 200 } : { page_size: 0 },
  )

  // Mutations
  const crearMutation = useCrearOrdenPagoNP()
  const pagarMutation = usePagarOrdenNP()
  const anularMutation = useAnularOrdenNP()

  // Handlers
  const handleCrear = useCallback(
    (data: CrearOrdenPagoData) => {
      crearMutation.mutate(data, {
        onSuccess: () => setShowCrear(false),
      })
    },
    [crearMutation],
  )

  const handlePagar = useCallback(
    (data: PagarOrdenData) => {
      if (!ordenPagar) return
      pagarMutation.mutate(
        { id: ordenPagar.id, data },
        { onSuccess: () => setOrdenPagar(null) },
      )
    },
    [ordenPagar, pagarMutation],
  )

  const handleAnular = useCallback(() => {
    if (!ordenAnular || !motivoAnulacion.trim()) return
    anularMutation.mutate(
      { id: ordenAnular.id, data: { motivo: motivoAnulacion } },
      {
        onSuccess: () => {
          setOrdenAnular(null)
          setMotivoAnulacion('')
        },
      },
    )
  }, [ordenAnular, motivoAnulacion, anularMutation])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={cn('p-2 rounded-lg', pagoColors.headerBg)}>
            <FileText className={cn('h-6 w-6', pagoColors.icon)} />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Órdenes de Pago No Presupuestal</h1>
            <p className="text-sm text-muted-foreground">
              Gestión de pagos de retenciones y deducciones a terceros
              {vigencia && ` — Vigencia ${vigencia}`}
            </p>
          </div>
        </div>

        <Button onClick={() => setShowCrear(true)}>
          <Plus className="mr-2 h-4 w-4" />
          Nueva Orden
        </Button>
      </div>

      {/* Tabla */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Órdenes de Pago</CardTitle>
          <CardDescription>
            Órdenes generadas a partir de deducciones acumuladas
          </CardDescription>
        </CardHeader>
        <CardContent>
          <OrdenesTable
            ordenes={ordenesData?.results ?? []}
            isLoading={isLoading}
            filtros={filtros}
            onFiltrosChange={setFiltros}
            onVerDetalle={setOrdenDetalle}
            onPagar={setOrdenPagar}
            onAnular={(o) => {
              setOrdenAnular(o)
              setMotivoAnulacion('')
            }}
          />

          {/* Paginación */}
          {ordenesData && ordenesData.count > (filtros.page_size || 20) && (
            <div className="flex items-center justify-between mt-4">
              <p className="text-sm text-muted-foreground">
                {ordenesData.count} resultado(s)
              </p>
              <div className="flex gap-2">
                <button
                  className="text-sm underline disabled:opacity-50 disabled:no-underline"
                  disabled={!ordenesData.previous}
                  onClick={() => setFiltros((f) => ({ ...f, page: (f.page || 1) - 1 }))}
                >
                  Anterior
                </button>
                <button
                  className="text-sm underline disabled:opacity-50 disabled:no-underline"
                  disabled={!ordenesData.next}
                  onClick={() => setFiltros((f) => ({ ...f, page: (f.page || 1) + 1 }))}
                >
                  Siguiente
                </button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Modal: Crear orden */}
      <CrearOrdenPagoModal
        open={showCrear}
        onClose={() => setShowCrear(false)}
        deducciones={deduccionesAcumuladas?.results ?? []}
        onCrear={handleCrear}
        isSubmitting={crearMutation.isPending}
      />

      {/* Modal: Pagar orden */}
      <PagarOrdenModal
        open={!!ordenPagar}
        onClose={() => setOrdenPagar(null)}
        orden={ordenPagar}
        onPagar={handlePagar}
        isSubmitting={pagarMutation.isPending}
      />

      {/* Modal: Detalle orden */}
      <DetalleOrdenModal
        open={!!ordenDetalle}
        onClose={() => setOrdenDetalle(null)}
        orden={ordenDetalle}
      />

      {/* Dialog: Anular orden */}
      <AlertDialog open={!!ordenAnular} onOpenChange={(v) => !v && setOrdenAnular(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Anular orden {ordenAnular?.numero_orden}</AlertDialogTitle>
            <AlertDialogDescription>
              Esta acción es irreversible. Las deducciones volverán al estado &quot;Causada&quot;.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <Textarea
            placeholder="Motivo de la anulación (obligatorio)"
            value={motivoAnulacion}
            onChange={(e) => setMotivoAnulacion(e.target.value)}
            rows={3}
          />
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleAnular}
              disabled={!motivoAnulacion.trim() || anularMutation.isPending}
              className="bg-red-600 hover:bg-red-700"
            >
              Anular Orden
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
