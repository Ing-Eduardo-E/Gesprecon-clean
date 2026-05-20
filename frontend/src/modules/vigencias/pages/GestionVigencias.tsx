/**
 * Page: GestionVigencias
 * Sistema GESPRECON - Frontend
 *
 * Página principal para gestión de vigencias fiscales
 * Permite crear, cerrar, activar y consultar vigencias
 */

import React, { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Calendar,
  Plus,
  History,
  AlertTriangle,
  Loader2,
  Lock
} from 'lucide-react'
import { useVigencias } from '../hooks/useVigencias'
import { useVigencia } from '../hooks/useVigencia'
import { usePermisos } from '@/hooks/usePermisos'
import { PERMISOS_PRESUPUESTO, PERMISOS_VIGENCIAS } from '@/types/permisos.types'
import {
  VigenciaCard,
  CrearVigenciaFuturaModal,
  CrearVigenciaHistoricaModal,
  CerrarVigenciaModal,
  VigenciasHistorial,
  RezagoPresupuestalPanel,
  BannerModoConsulta
} from '../components'
import type { Vigencia } from '../types/vigencia.types'
import { logger } from '@/utils/logger'

// ============================================================================
// COMPONENT
// ============================================================================

export const GestionVigencias: React.FC = () => {
  const {
    vigenciasAbiertas,
    vigenciasFuturas,
    vigenciasConRezago,
    estadisticas,
    loading,
    error,
    recargar
  } = useVigencias()

  const { cambiarVigencia, activarVigencia } = useVigencia()
  const { tienePermiso } = usePermisos()

  // Permisos: Crear vigencias requiere permisos de presupuesto
  const puedeCrearVigencias = tienePermiso(PERMISOS_PRESUPUESTO.CREAR) || 
                               tienePermiso(PERMISOS_PRESUPUESTO.MODIFICAR)
  const puedeCerrarVigencias = tienePermiso(PERMISOS_VIGENCIAS.CERRAR)

  // Modal states
  const [modalCrearFutura, setModalCrearFutura] = useState(false)
  const [modalCrearHistorica, setModalCrearHistorica] = useState(false)
  const [modalCerrar, setModalCerrar] = useState(false)
  const [vigenciaSeleccionada, setVigenciaSeleccionada] = useState<Vigencia | null>(null)

  /**
   * Handler: abrir modal cerrar vigencia
   */
  const handleCerrarVigencia = (vigencia: Vigencia) => {
    setVigenciaSeleccionada(vigencia)
    setModalCerrar(true)
  }

  /**
   * Handler: ver vigencia (cambiar a ella)
   */
  const handleVerVigencia = (vigencia: Vigencia) => {
    cambiarVigencia(vigencia.id)
  }

  /**
   * Handler: activar vigencia futura
   */
  const handleActivarVigencia = async (vigencia: Vigencia) => {
    try {
      await activarVigencia(vigencia.id)
      await recargar()
    } catch (err) {
      logger.error('Error al activar vigencia:', err)
    }
  }

  /**
   * Handler: éxito en operaciones (recargar)
   */
  const handleSuccess = async () => {
    await recargar()
  }

  return (
    <div className="space-y-6">
      {/* Banner modo consulta */}
      <BannerModoConsulta />

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <Calendar className="h-8 w-8" />
            Gestión de Vigencias Fiscales
          </h1>
          <p className="text-muted-foreground mt-2">
            Administra las vigencias fiscales de tu empresa
          </p>
        </div>

        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => setModalCrearHistorica(true)}
            disabled={!puedeCrearVigencias}
            title={!puedeCrearVigencias ? "Requiere permiso de presupuesto" : ""}
          >
            {!puedeCrearVigencias && <Lock className="h-4 w-4 mr-2" />}
            {puedeCrearVigencias && <History className="h-4 w-4 mr-2" />}
            Crear histórica
          </Button>
          <Button 
            onClick={() => setModalCrearFutura(true)}
            disabled={!puedeCrearVigencias}
            title={!puedeCrearVigencias ? "Requiere permiso de presupuesto (crear o modificar)" : "Crear vigencia del próximo año (Nov-Dic)"}
          >
            {!puedeCrearVigencias && <Lock className="h-4 w-4 mr-2" />}
            {puedeCrearVigencias && <Plus className="h-4 w-4 mr-2" />}
            Crear vigencia futura
          </Button>
        </div>
      </div>

      {/* Estadísticas */}
      <div className="grid gap-4 md:grid-cols-4">
        <div className="border rounded-lg p-4">
          <p className="text-sm text-muted-foreground">Total vigencias</p>
          <p className="text-3xl font-bold mt-1">{estadisticas.total}</p>
        </div>

        <div className="border rounded-lg p-4 bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-800">
          <p className="text-sm text-green-700 dark:text-green-300">Activas</p>
          <p className="text-3xl font-bold mt-1 text-green-700 dark:text-green-300">
            {estadisticas.abiertas}
          </p>
        </div>

        <div className="border rounded-lg p-4 bg-blue-50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-800">
          <p className="text-sm text-blue-700 dark:text-blue-300">Futuras</p>
          <p className="text-3xl font-bold mt-1 text-blue-700 dark:text-blue-300">
            {estadisticas.futuras}
          </p>
        </div>

        <div className="border rounded-lg p-4 bg-amber-50 dark:bg-amber-950/20 border-amber-200 dark:border-amber-800">
          <p className="text-sm text-amber-700 dark:text-amber-300">Con rezago</p>
          <p className="text-3xl font-bold mt-1 text-amber-700 dark:text-amber-300">
            {estadisticas.con_rezago}
          </p>
        </div>
      </div>

      {/* Error alert */}
      {error && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}

      {/* Loading state */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      )}

      {/* Content */}
      {!loading && (
        <Tabs defaultValue="activas" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="activas">
              Vigencias Activas ({vigenciasAbiertas.length})
            </TabsTrigger>
            <TabsTrigger value="futuras">
              Vigencias Futuras ({vigenciasFuturas.length})
            </TabsTrigger>
            <TabsTrigger value="historial">
              Historial ({estadisticas.cerradas})
            </TabsTrigger>
          </TabsList>

          {/* Tab: Vigencias Activas */}
          <TabsContent value="activas" className="space-y-4 mt-6">
            {vigenciasAbiertas.length === 0 ? (
              <Alert>
                <AlertDescription>
                  No hay vigencias activas. Crea una vigencia futura o histórica.
                </AlertDescription>
              </Alert>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {vigenciasAbiertas.map((vigencia) => (
                  <VigenciaCard
                    key={vigencia.id}
                    vigencia={vigencia}
                    onVer={handleVerVigencia}
                    onCerrar={handleCerrarVigencia}
                  />
                ))}
              </div>
            )}

            {/* Panel de rezago si hay */}
            {vigenciasConRezago.length > 0 && (
              <div className="mt-6">
                <RezagoPresupuestalPanel onVerVigencia={handleVerVigencia} />
              </div>
            )}
          </TabsContent>

          {/* Tab: Vigencias Futuras */}
          <TabsContent value="futuras" className="space-y-4 mt-6">
            {vigenciasFuturas.length === 0 ? (
              <Alert>
                <AlertDescription>
                  No hay vigencias futuras. Las vigencias futuras se crean en noviembre-diciembre.
                </AlertDescription>
              </Alert>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {vigenciasFuturas.map((vigencia) => (
                  <VigenciaCard
                    key={vigencia.id}
                    vigencia={vigencia}
                    onVer={handleVerVigencia}
                    onActivar={handleActivarVigencia}
                  />
                ))}
              </div>
            )}
          </TabsContent>

          {/* Tab: Historial */}
          <TabsContent value="historial" className="mt-6">
            <VigenciasHistorial onVerVigencia={handleVerVigencia} />
          </TabsContent>
        </Tabs>
      )}

      {/* Modals */}
      <CrearVigenciaFuturaModal
        open={modalCrearFutura}
        onOpenChange={setModalCrearFutura}
        onSuccess={handleSuccess}
      />

      <CrearVigenciaHistoricaModal
        open={modalCrearHistorica}
        onOpenChange={setModalCrearHistorica}
        onSuccess={handleSuccess}
      />

      <CerrarVigenciaModal
        open={modalCerrar}
        onOpenChange={setModalCerrar}
        vigencia={vigenciaSeleccionada}
        onSuccess={handleSuccess}
      />
    </div>
  )
}
