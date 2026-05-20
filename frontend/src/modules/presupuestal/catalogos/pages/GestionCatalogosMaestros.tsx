/**
 * Página GestionCatalogosMaestros
 * Gestión SuperAdmin de catálogos maestros presupuestales del Estado
 *
 * REGLAS GESPRECON APLICADAS:
 * - Componente embebido en DashboardLayout O como página independiente
 * - Prop opcional: onBack (si no se provee, usa navegación de React Router)
 * - Botón "Cerrar" en esquina superior derecha del header
 * - Iconos circulares con colores
 * - Cards transparentes (gesprecon-card-transparent)
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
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
import {
  X,
  Download,
  Upload,
  Plus,
  Database,
  Info,
  Shield,
} from 'lucide-react'

// Hooks y servicios
import { useEliminarRubroMaestro, useDescargarPlantilla } from '../hooks/useCatalogosMaestros'

// Componentes
import EstadisticasCatalogoMaestro from '../components/EstadisticasCatalogoMaestro'
import CatalogosMaestrosTable from '../components/CatalogosMaestrosTable'
import CrearEditarRubroModal from '../components/CrearEditarRubroModal'
import ImportarCatalogosModal from '../components/ImportarCatalogosModal'

// Tipos
import { TipoCatalogo, TIPO_CATALOGO_LABELS } from '../types/catalogos.types'
import type { CatalogoMaestro } from '../services/catalogosMaestrosService'
import { logger } from '@/utils/logger'

interface GestionCatalogosMaestrosProps {
  onBack?: () => void
}

export const GestionCatalogosMaestros: React.FC<GestionCatalogosMaestrosProps> = ({ onBack }) => {
  const navigate = useNavigate()

  // Función para manejar el botón de cerrar/volver
  const handleBack = () => {
    if (onBack) {
      onBack()
    } else {
      navigate('/dashboard')
    }
  }

  // Estado del catálogo seleccionado
  const [tipoCatalogoSeleccionado, setTipoCatalogoSeleccionado] = useState<TipoCatalogo>(
    TipoCatalogo.CCPET_INGRESOS
  )

  // Estados de modales
  const [modalCrearEditar, setModalCrearEditar] = useState<{
    isOpen: boolean
    rubro?: CatalogoMaestro
  }>({
    isOpen: false,
  })
  const [modalImportar, setModalImportar] = useState(false)
  const [rubroAEliminar, setRubroAEliminar] = useState<CatalogoMaestro | null>(null)

  // Mutations
  const eliminarMutation = useEliminarRubroMaestro()
  const descargarPlantillaMutation = useDescargarPlantilla()

  // Handlers
  const handleCrearNuevo = () => {
    setModalCrearEditar({ isOpen: true })
  }

  const handleEditar = (rubro: CatalogoMaestro) => {
    setModalCrearEditar({ isOpen: true, rubro })
  }

  const handleEliminarClick = (rubro: CatalogoMaestro) => {
    setRubroAEliminar(rubro)
  }

  const handleEliminarConfirm = async () => {
    if (!rubroAEliminar) return

    try {
      await eliminarMutation.mutateAsync({
        id: rubroAEliminar.id,
        tipo_catalogo: tipoCatalogoSeleccionado,
      })
      setRubroAEliminar(null)
    } catch (error) {
      logger.error('Error eliminando rubro:', error)
    }
  }

  const handleDescargarPlantilla = async () => {
    try {
      await descargarPlantillaMutation.mutateAsync(tipoCatalogoSeleccionado)
    } catch (error) {
      logger.error('Error descargando plantilla:', error)
    }
  }

  const handleExportar = async () => {
    try {
      const catalogosMaestrosService = await import('../services/catalogosMaestrosService')
      await catalogosMaestrosService.default.exportarExcel(tipoCatalogoSeleccionado)
    } catch (error) {
      logger.error('Error exportando catálogo:', error)
    }
  }

  const handleImportar = () => {
    setModalImportar(true)
  }

  return (
    <div className="space-y-6 pb-8 bg-pres-bg min-h-screen">
      {/* Header con botón cerrar (REGLA GESPRECON) */}
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 rounded-full bg-purple-500/20 flex items-center justify-center">
              <Shield className="w-6 h-6 text-purple-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-800">
                Gestión de Catálogos Maestros
              </h1>
              <p className="text-slate-600 mt-1">
                Administración de catálogos presupuestales del Estado
              </p>
            </div>
          </div>
        </div>

        {/* Botón Cerrar (REGLA GESPRECON - obligatorio) */}
        <Button
          variant="ghost"
          size="icon"
          onClick={handleBack}
          className="rounded-full hover:bg-slate-100"
        >
          <X className="w-6 h-6" />
        </Button>
      </div>

      {/* Información del sistema */}
      <Card className="border-0 bg-blue-50">
        <CardContent className="p-4 flex items-start space-x-3">
          <Info className="w-5 h-5 text-blue-500 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold text-blue-800 text-sm">
              Módulo SuperAdministrador
            </p>
            <p className="text-xs text-blue-700 mt-1">
              Gestiona los catálogos maestros presupuestales del Estado (CCPET/EICE).
              Estos son catálogos maestros que las empresas utilizarán para crear sus presupuestos.
              Puedes agregar rubros individuales o importarlos masivamente desde CSV.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Selector de tipo de catálogo y acciones */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="flex items-center space-x-2 text-lg">
            <Database className="w-5 h-5 text-slate-600" />
            <span>Seleccionar Catálogo</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Selector de catálogo */}
            <div className="space-y-2">
              <label className="text-sm font-semibold text-slate-700">
                Tipo de Catálogo
              </label>
              <Select
                value={tipoCatalogoSeleccionado}
                onValueChange={(value) => setTipoCatalogoSeleccionado(value as TipoCatalogo)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={TipoCatalogo.CCPET_INGRESOS}>
                    {TIPO_CATALOGO_LABELS[TipoCatalogo.CCPET_INGRESOS]}
                  </SelectItem>
                  <SelectItem value={TipoCatalogo.CCPET_GASTOS}>
                    {TIPO_CATALOGO_LABELS[TipoCatalogo.CCPET_GASTOS]}
                  </SelectItem>
                  <SelectItem value={TipoCatalogo.EICE_INGRESOS}>
                    {TIPO_CATALOGO_LABELS[TipoCatalogo.EICE_INGRESOS]}
                  </SelectItem>
                  <SelectItem value={TipoCatalogo.EICE_GASTOS}>
                    {TIPO_CATALOGO_LABELS[TipoCatalogo.EICE_GASTOS]}
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Acciones */}
            <div className="flex items-end gap-2">
              <Button
                onClick={handleDescargarPlantilla}
                variant="outline"
                size="sm"
                className="flex-1"
                disabled={true}
                title="Próximamente disponible"
              >
                <Download className="w-4 h-4 mr-2" />
                Plantilla CSV
              </Button>
              <Button
                onClick={handleExportar}
                variant="outline"
                size="sm"
                className="flex-1"
                disabled={true}
                title="Próximamente disponible"
              >
                <Database className="w-4 h-4 mr-2" />
                Exportar Excel
              </Button>
              <Button
                onClick={handleImportar}
                variant="outline"
                size="sm"
                className="flex-1"
                disabled={true}
                title="Próximamente disponible"
              >
                <Upload className="w-4 h-4 mr-2" />
                Importar CSV
              </Button>
              <Button
                onClick={handleCrearNuevo}
                variant="default"
                size="sm"
                className="flex-1 !bg-gradient-to-r !from-purple-500 !to-purple-600 hover:!from-purple-600 hover:!to-purple-700 !text-white border-0"
              >
                <Plus className="w-4 h-4 mr-2" />
                Nuevo Rubro
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Estadísticas */}
      <EstadisticasCatalogoMaestro tipoCatalogo={tipoCatalogoSeleccionado} />

      {/* Tabla de catálogos */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg">
            Catálogo: {TIPO_CATALOGO_LABELS[tipoCatalogoSeleccionado]}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <CatalogosMaestrosTable
            tipoCatalogo={tipoCatalogoSeleccionado}
            onAgregar={handleCrearNuevo}
            onEditar={handleEditar}
            onEliminar={handleEliminarClick}
          />
        </CardContent>
      </Card>

      {/* Modal Crear/Editar Rubro */}
      <CrearEditarRubroModal
        isOpen={modalCrearEditar.isOpen}
        onClose={() => setModalCrearEditar({ isOpen: false })}
        tipoCatalogo={tipoCatalogoSeleccionado}
        rubro={modalCrearEditar.rubro}
      />

      {/* Modal Importar CSV */}
      <ImportarCatalogosModal
        isOpen={modalImportar}
        onClose={() => setModalImportar(false)}
        tipoCatalogo={tipoCatalogoSeleccionado}
      />

      {/* Diálogo de confirmación para eliminar */}
      <AlertDialog
        open={!!rubroAEliminar}
        onOpenChange={() => setRubroAEliminar(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Eliminar Rubro</AlertDialogTitle>
            <AlertDialogDescription>
              ¿Estás seguro de que deseas eliminar el rubro{' '}
              <strong>{rubroAEliminar?.codigo_completo}</strong> -{' '}
              {rubroAEliminar?.nombre_cuenta}?
              <br />
              <br />
              Esta acción desactivará el rubro (soft delete). No se puede eliminar
              si tiene rubros hijos activos.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleEliminarConfirm}
              className="bg-red-500 hover:bg-red-600"
              disabled={eliminarMutation.isPending}
            >
              {eliminarMutation.isPending ? 'Eliminando...' : 'Eliminar'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}

export default GestionCatalogosMaestros
