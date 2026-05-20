/**
 * Página principal de Reintegros de Ingresos
 * Gestión completa: listar, crear, aprobar, pagar, rechazar, anular
 */
import React, { useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Plus, RotateCw, Filter } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'
import {
  ReintegrosTable,
  CrearReintegroModal,
  AprobarReintegroModal,
  PagarReintegroModal,
  DetalleReintegroModal,
} from '../components/reintegros'
import {
  useReintegros,
  useReintegro,
  useCrearReintegro,
  useAprobarReintegro,
  usePagarReintegro,
  useRechazarReintegro,
  useAnularReintegro,
} from '../hooks/useReintegros'
import {
  EstadoReintegro,
  EstadoReintegroLabels,
  type ReintegroIngreso,
  type FiltrosReintegro,
} from '../types/reintegro.types'

export const ReintegrosPage: React.FC = () => {
  const { toast } = useToast()

  // Filtros
  const [filtros, setFiltros] = useState<FiltrosReintegro>({})

  // Queries
  const { data: reintegros = [], isLoading, refetch } = useReintegros(filtros)

  // Mutations
  const crearMutation = useCrearReintegro()
  const aprobarMutation = useAprobarReintegro()
  const pagarMutation = usePagarReintegro()
  const rechazarMutation = useRechazarReintegro()
  const anularMutation = useAnularReintegro()

  // Modales
  const [showCrear, setShowCrear] = useState(false)
  const [showAprobar, setShowAprobar] = useState(false)
  const [showPagar, setShowPagar] = useState(false)
  const [showDetalle, setShowDetalle] = useState(false)
  const [selectedReintegro, setSelectedReintegro] = useState<ReintegroIngreso | null>(null)
  const [selectedId, setSelectedId] = useState<number>(0)

  // Query de detalle
  const { data: detalleReintegro, isLoading: loadingDetalle } = useReintegro(selectedId)

  // Handlers
  const handleVerDetalle = useCallback((r: ReintegroIngreso) => {
    setSelectedId(r.id)
    setShowDetalle(true)
  }, [])

  const handleAprobar = useCallback((r: ReintegroIngreso) => {
    setSelectedReintegro(r)
    setShowAprobar(true)
  }, [])

  const handlePagar = useCallback((r: ReintegroIngreso) => {
    setSelectedReintegro(r)
    setShowPagar(true)
  }, [])

  const handleRechazar = useCallback(
    (r: ReintegroIngreso) => {
      if (confirm(`¿Rechazar el reintegro ${r.numero_reintegro}?`)) {
        rechazarMutation.mutate(
          { id: r.id, data: { observacion: 'Rechazado por el usuario' } },
          {
            onSuccess: () => {
              toast({ title: 'Reintegro rechazado', description: r.numero_reintegro })
            },
            onError: (err: unknown) => {
              toast({ title: 'Error', description: String(err), variant: 'destructive' })
            },
          }
        )
      }
    },
    [rechazarMutation, toast]
  )

  const handleAnular = useCallback(
    (r: ReintegroIngreso) => {
      if (confirm(`¿Anular el reintegro ${r.numero_reintegro}? Esta acción no se puede deshacer.`)) {
        anularMutation.mutate(
          { id: r.id, data: { observacion: 'Anulado por el usuario' } },
          {
            onSuccess: () => {
              toast({ title: 'Reintegro anulado', description: r.numero_reintegro })
            },
            onError: (err: unknown) => {
              toast({ title: 'Error', description: String(err), variant: 'destructive' })
            },
          }
        )
      }
    },
    [anularMutation, toast]
  )

  const handleCrearSubmit = useCallback(
    (data: Parameters<typeof crearMutation.mutate>[0]) => {
      crearMutation.mutate(data, {
        onSuccess: (result) => {
          toast({ title: 'Reintegro creado', description: result.numero_reintegro })
          setShowCrear(false)
        },
        onError: (err: unknown) => {
          toast({ title: 'Error al crear', description: String(err), variant: 'destructive' })
        },
      })
    },
    [crearMutation, toast]
  )

  const handleAprobarSubmit = useCallback(
    (id: number, data: { numero_acto: string }) => {
      aprobarMutation.mutate(
        { id, data },
        {
          onSuccess: () => {
            toast({ title: 'Reintegro aprobado' })
            setShowAprobar(false)
          },
          onError: (err: unknown) => {
            toast({ title: 'Error', description: String(err), variant: 'destructive' })
          },
        }
      )
    },
    [aprobarMutation, toast]
  )

  const handlePagarSubmit = useCallback(
    (id: number, data: Parameters<typeof pagarMutation.mutate>[0]['data']) => {
      pagarMutation.mutate(
        { id, data },
        {
          onSuccess: () => {
            toast({ title: 'Pago registrado' })
            setShowPagar(false)
          },
          onError: (err: unknown) => {
            toast({ title: 'Error', description: String(err), variant: 'destructive' })
          },
        }
      )
    },
    [pagarMutation, toast]
  )

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Reintegros de Ingresos</h1>
          <p className="text-muted-foreground text-sm">
            Devolución de ingresos previamente recaudados (REI-YYYY-NNNN)
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RotateCw className="h-4 w-4 mr-2" />
            Actualizar
          </Button>
          <Button size="sm" onClick={() => setShowCrear(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Nuevo Reintegro
          </Button>
        </div>
      </div>

      {/* Filtros */}
      <Card>
        <CardHeader className="py-3">
          <CardTitle className="text-sm flex items-center gap-2">
            <Filter className="h-4 w-4" />
            Filtros
          </CardTitle>
        </CardHeader>
        <CardContent className="py-3">
          <div className="flex gap-4 flex-wrap">
            <div className="w-48">
              <Select
                value={filtros.estado ?? 'TODOS'}
                onValueChange={(v) =>
                  setFiltros((prev) => ({
                    ...prev,
                    estado: v === 'TODOS' ? undefined : (v as FiltrosReintegro['estado']),
                  }))
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Estado" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TODOS">Todos los estados</SelectItem>
                  {Object.entries(EstadoReintegroLabels).map(([key, label]) => (
                    <SelectItem key={key} value={key}>
                      {label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Tabla */}
      <Card>
        <CardContent className="pt-6">
          <ReintegrosTable
            data={reintegros}
            loading={isLoading}
            onVerDetalle={handleVerDetalle}
            onAprobar={handleAprobar}
            onPagar={handlePagar}
            onRechazar={handleRechazar}
            onAnular={handleAnular}
          />
        </CardContent>
      </Card>

      {/* Modales */}
      <CrearReintegroModal
        open={showCrear}
        onClose={() => setShowCrear(false)}
        onSubmit={handleCrearSubmit}
        isLoading={crearMutation.isPending}
      />

      <AprobarReintegroModal
        open={showAprobar}
        onClose={() => setShowAprobar(false)}
        reintegro={selectedReintegro}
        onSubmit={handleAprobarSubmit}
        isLoading={aprobarMutation.isPending}
      />

      <PagarReintegroModal
        open={showPagar}
        onClose={() => setShowPagar(false)}
        reintegro={selectedReintegro}
        onSubmit={handlePagarSubmit}
        isLoading={pagarMutation.isPending}
      />

      <DetalleReintegroModal
        open={showDetalle}
        onClose={() => {
          setShowDetalle(false)
          setSelectedId(0)
        }}
        reintegro={detalleReintegro ?? null}
        loading={loadingDetalle}
      />
    </div>
  )
}
