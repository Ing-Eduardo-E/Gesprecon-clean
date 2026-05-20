/**
 * Página Principal - Gestión de Catálogos Contables
 */
import React, { useState, useEffect } from 'react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Upload,
  Trash2,
  Loader2,
  Building2,
  Building,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'
import { ImportarContablesModal } from '../components/ImportarContablesModal'
import { TablaCuentasContables } from '../components/TablaCuentasContables'
import { catalogosContablesService } from '../services/catalogosContablesService'
import type { TipoEntidadContable, EstadisticasContable } from '../types/catalogoContable.types'

export const CatalogosContablesPage: React.FC = () => {
  const [tipoEntidadActual, setTipoEntidadActual] = useState<TipoEntidadContable>('PUBLICA')
  const [estadisticasPublica, setEstadisticasPublica] = useState<EstadisticasContable | null>(null)
  const [estadisticasEICE, setEstadisticasEICE] = useState<EstadisticasContable | null>(null)
  const [isLoadingEstadisticas, setIsLoadingEstadisticas] = useState(false)
  const [modalImportarOpen, setModalImportarOpen] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  // Cargar estadísticas al montar el componente
  useEffect(() => {
    cargarEstadisticas()
  }, [])

  const cargarEstadisticas = async () => {
    setIsLoadingEstadisticas(true)
    setError(null)

    try {
      const [statsPublica, statsEICE] = await Promise.all([
        catalogosContablesService.obtenerEstadisticas('PUBLICA'),
        catalogosContablesService.obtenerEstadisticas('EICE'),
      ])

      setEstadisticasPublica(statsPublica)
      setEstadisticasEICE(statsEICE)
    } catch (err) {
      const error = err as { response?: { data?: { error?: string } } }
      setError(error.response?.data?.error || 'Error al cargar estadísticas')
    } finally {
      setIsLoadingEstadisticas(false)
    }
  }

  const handleEliminarCatalogo = async () => {
    const confirmacion = window.confirm(
      `¿Está seguro de eliminar TODAS las cuentas contables del catálogo de ${getNombreTipoEntidad(tipoEntidadActual)}?\n\nEsta acción NO se puede deshacer.`
    )

    if (!confirmacion) return

    setIsDeleting(true)
    setError(null)
    setSuccessMessage(null)

    try {
      await catalogosContablesService.eliminarCatalogo({
        tipo_entidad: tipoEntidadActual,
        confirmar: true,
      })

      setSuccessMessage(`Catálogo de ${getNombreTipoEntidad(tipoEntidadActual)} eliminado correctamente`)
      await cargarEstadisticas()
    } catch (err) {
      const error = err as { response?: { data?: { error?: string } } }
      setError(error.response?.data?.error || 'Error al eliminar catálogo')
    } finally {
      setIsDeleting(false)
    }
  }

  const handleSuccessImportar = async () => {
    setSuccessMessage('Catálogo importado correctamente')
    await cargarEstadisticas()
    setTimeout(() => setSuccessMessage(null), 3000)
  }

  const handleExportar = async (tipoEntidad: TipoEntidadContable) => {
    try {
      await catalogosContablesService.exportarExcel(tipoEntidad)
      setSuccessMessage(`Catálogo de ${getNombreTipoEntidad(tipoEntidad)} exportado exitosamente`)
      setTimeout(() => setSuccessMessage(null), 3000)
    } catch (err) {
      const error = err as { message?: string }
      setError(error.message || 'Error al exportar catálogo')
      setTimeout(() => setError(null), 5000)
    }
  }

  const getNombreTipoEntidad = (tipo: TipoEntidadContable) => {
    return tipo === 'PUBLICA' ? 'Entidades Públicas' : 'Empresas EICE'
  }

  return (
    <div className="container mx-auto py-6 space-y-6 bg-pres-bg min-h-screen">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Catálogos Contables</h1>
          <p className="text-gray-600 mt-1">
            Gestión de catálogos contables para Entidades Públicas y Empresas EICE
          </p>
        </div>
      </div>

      {/* Mensajes */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {successMessage && (
        <Alert>
          <CheckCircle2 className="h-4 w-4" />
          <AlertDescription>{successMessage}</AlertDescription>
        </Alert>
      )}

      {/* Tabs */}
      <Tabs value={tipoEntidadActual} onValueChange={(v) => setTipoEntidadActual(v as TipoEntidadContable)}>
        <TabsList className="grid w-full max-w-md grid-cols-2">
          <TabsTrigger value="PUBLICA">
            <Building2 className="mr-2 h-4 w-4" />
            Entidades Públicas
          </TabsTrigger>
          <TabsTrigger value="EICE">
            <Building className="mr-2 h-4 w-4" />
            Empresas EICE
          </TabsTrigger>
        </TabsList>

        <TabsContent value="PUBLICA" className="space-y-6">
          <EstadisticasCard
            estadisticas={estadisticasPublica}
            isLoading={isLoadingEstadisticas}
            tipoEntidad="PUBLICA"
            onImportar={() => setModalImportarOpen(true)}
            onExportar={() => handleExportar('PUBLICA')}
            onEliminar={handleEliminarCatalogo}
            isDeleting={isDeleting}
          />

          {/* Tabla de cuentas contables */}
          <TablaCuentasContables
            tipoEntidad="PUBLICA"
            onDataChange={cargarEstadisticas}
          />
        </TabsContent>

        <TabsContent value="EICE" className="space-y-6">
          <EstadisticasCard
            estadisticas={estadisticasEICE}
            isLoading={isLoadingEstadisticas}
            tipoEntidad="EICE"
            onImportar={() => setModalImportarOpen(true)}
            onExportar={() => handleExportar('EICE')}
            onEliminar={handleEliminarCatalogo}
            isDeleting={isDeleting}
          />

          {/* Tabla de cuentas contables */}
          <TablaCuentasContables
            tipoEntidad="EICE"
            onDataChange={cargarEstadisticas}
          />
        </TabsContent>
      </Tabs>

      {/* Modal Importar */}
      <ImportarContablesModal
        isOpen={modalImportarOpen}
        onClose={() => setModalImportarOpen(false)}
        tipoEntidad={tipoEntidadActual}
        onSuccess={handleSuccessImportar}
      />
    </div>
  )
}

// Componente para mostrar estadísticas
interface EstadisticasCardProps {
  estadisticas: EstadisticasContable | null
  isLoading: boolean
  tipoEntidad: TipoEntidadContable
  onImportar: () => void
  onExportar: () => void
  onEliminar: () => void
  isDeleting: boolean
}

const EstadisticasCard: React.FC<EstadisticasCardProps> = ({
  estadisticas,
  isLoading,
  tipoEntidad,
  onImportar,
  onExportar,
  onEliminar,
  isDeleting,
}) => {
  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    )
  }

  const tieneCuentas = estadisticas && estadisticas.total_cuentas > 0

  return (
    <div className="grid gap-6">
      {/* Acciones */}
      <Card>
        <CardHeader>
          <CardTitle>Acciones</CardTitle>
          <CardDescription>
            Importar o eliminar catálogo completo de {tipoEntidad === 'PUBLICA' ? 'Entidades Públicas' : 'Empresas EICE'}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex gap-4">
          <Button onClick={onImportar} className="flex-1">
            <Upload className="mr-2 h-4 w-4" />
            Importar Catálogo CSV
          </Button>
          <Button onClick={onExportar} variant="outline" disabled={!tieneCuentas} className="flex-1">
            <Upload className="mr-2 h-4 w-4 transform rotate-180" />
            Exportar Excel
          </Button>
          <Button
            variant="destructive"
            onClick={onEliminar}
            disabled={!tieneCuentas || isDeleting}
            className="flex-1"
          >
            {isDeleting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Eliminando...
              </>
            ) : (
              <>
                <Trash2 className="mr-2 h-4 w-4" />
                Eliminar Catálogo Completo
              </>
            )}
          </Button>
        </CardContent>
      </Card>

      {/* Estadísticas */}
      {tieneCuentas ? (
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-gray-600">
                Total de Cuentas
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{estadisticas.total_cuentas.toLocaleString()}</div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-gray-600">
                Cuentas Débito
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-blue-600">
                {estadisticas.cuentas_debito.toLocaleString()}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-gray-600">
                Cuentas Crédito
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-green-600">
                {estadisticas.cuentas_credito.toLocaleString()}
              </div>
            </CardContent>
          </Card>
        </div>
      ) : (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500">No hay cuentas contables registradas</p>
            <Button onClick={onImportar} className="mt-4">
              <Upload className="mr-2 h-4 w-4" />
              Importar primer catálogo
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Distribución por Clase */}
      {tieneCuentas && estadisticas.por_clase && (
        <Card>
          <CardHeader>
            <CardTitle>Distribución por Clase Contable</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
              {Object.entries(estadisticas.por_clase).map(([clase, cantidad]) => (
                <div key={clase} className="border rounded-lg p-4">
                  <div className="text-sm text-gray-600 mb-1">Clase {clase}</div>
                  <div className="text-2xl font-bold">{cantidad.toLocaleString()}</div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
