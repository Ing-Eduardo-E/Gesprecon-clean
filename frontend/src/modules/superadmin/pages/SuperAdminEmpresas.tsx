/**
 * SuperAdminEmpresas.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Página principal de gestión de empresas para SuperAdmin
 *
 * Responsabilidades:
 * - Orquestar componentes del módulo
 * - Manejar estado global de la página
 * - Coordinar acciones (crear, editar, toggle)
 */

import { useState } from 'react'
import { ArrowLeft, Plus, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useToast } from '@/hooks/use-toast'
import { useSuperAdminEmpresas } from '../hooks/useSuperAdminEmpresas'
import { useEditarEmpresaSuperAdmin } from '../hooks/useEditarEmpresaSuperAdmin'
import { EstadisticasGlobales } from '../components/EstadisticasGlobales'
import { FiltrosEmpresas } from '../components/FiltrosEmpresas'
import { EmpresasTable } from '../components/EmpresasTable'
import { CrearEmpresaDialog } from '../components/CrearEmpresaDialog'
import { EditarEmpresaDialog } from '../components/EditarEmpresaDialog'
import type { EmpresaConEstadisticas } from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface SuperAdminEmpresasProps {
  /**
   * Callback para regresar (opcional, para embedded mode)
   */
  onBack?: () => void
}

// ============================================================================
// COMPONENTE
// ============================================================================

export function SuperAdminEmpresas({ onBack }: SuperAdminEmpresasProps = {}) {
  // ---------------------------------------------------------------------------
  // Hooks
  // ---------------------------------------------------------------------------

  const { toast } = useToast()

  const {
    empresas,
    loading,
    error,
    filtros,
    setFiltros,
    refetch,
    clearFiltros
  } = useSuperAdminEmpresas({
    autoLoad: true
    // Sin auto-refresh: Solo el superusuario crea empresas, refresh manual con botón
  })

  const { toggleEstado, isTogglingEstado } = useEditarEmpresaSuperAdmin({
    onToggleSuccess: () => {
      refetch() // Recargar lista después de toggle
    }
  })

  // ---------------------------------------------------------------------------
  // Estado local
  // ---------------------------------------------------------------------------

  const [isCrearDialogOpen, setIsCrearDialogOpen] = useState(false)
  const [isEditarDialogOpen, setIsEditarDialogOpen] = useState(false)
  const [empresaAEditar, setEmpresaAEditar] = useState<EmpresaConEstadisticas | null>(null)

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleCrearEmpresa = () => {
    setIsCrearDialogOpen(true)
  }

  const handleEditarEmpresa = (empresa: EmpresaConEstadisticas) => {
    setEmpresaAEditar(empresa)
    setIsEditarDialogOpen(true)
  }

  const handleToggleEstado = async (empresa: EmpresaConEstadisticas) => {
    const accion = empresa.activa ? 'desactivar' : 'activar'
    const confirmar = window.confirm(
      `¿Está seguro de ${accion} la empresa "${empresa.nombre}"?`
    )

    if (confirmar) {
      await toggleEstado(empresa.id)
    }
  }

  const handleSuccessCrear = (data?: Record<string, unknown>) => {
    refetch() // Recargar lista después de crear

    // Mostrar mensaje con información del email enviado si hay admin creado
    if (data?.empresa?.admin_created) {
      const adminCreated = data.empresa.admin_created
      const emailEnviado = adminCreated.email_sent
      const adminEmail = adminCreated.email

      if (emailEnviado) {
        toast({
          title: '✅ Empresa y Administrador creados exitosamente',
          description: `Se ha enviado un email con las credenciales de acceso a ${adminEmail}`,
          variant: 'default'
        })
      } else {
        toast({
          title: '⚠️ Empresa creada pero error enviando email',
          description: `La empresa se creó correctamente pero hubo un error al enviar las credenciales a ${adminEmail}. ${adminCreated.email_message || ''}`,
          variant: 'destructive'
        })
      }
    } else {
      toast({
        title: '✅ Empresa creada exitosamente',
        description: 'La empresa ha sido registrada en el sistema',
        variant: 'default'
      })
    }
  }

  const handleSuccessEditar = () => {
    refetch() // Recargar lista después de editar
  }

  const handleLicenciaGestionada = () => {
    refetch() // Recargar lista después de gestionar licencia
  }

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div className="min-h-screen bg-gesprecon-neutral-50 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <div className="flex items-center justify-between mb-4">
            {/* Título */}
            <div className="flex items-center gap-3">
              {onBack && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={onBack}
                  className="hover:bg-gesprecon-primary-100"
                >
                  <ArrowLeft className="w-5 h-5" />
                </Button>
              )}
              <div>
                <h1 className="text-2xl font-bold text-gesprecon-neutral-900">
                  Gestión de Empresas - SuperAdmin
                </h1>
                <p className="text-sm text-gesprecon-neutral-600">
                  Administre todas las empresas del sistema
                </p>
              </div>
            </div>

            {/* Acciones */}
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => refetch()}
                disabled={loading}
                className="gap-2"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                Refrescar
              </Button>
              <Button onClick={handleCrearEmpresa} className="gap-2">
                <Plus className="w-4 h-4" />
                Crear Empresa
              </Button>
            </div>
          </div>

          {/* Separador */}
          <div className="h-px bg-gesprecon-neutral-200" />
        </div>

        {/* Estadísticas Globales */}
        <div className="mb-6">
          <EstadisticasGlobales />
        </div>

        {/* Filtros */}
        <div className="mb-6">
          <FiltrosEmpresas
            filtros={filtros}
            onChange={setFiltros}
            onClear={clearFiltros}
          />
        </div>

        {/* Error */}
        {error && (
          <Alert variant="destructive" className="mb-6">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Tabla de Empresas */}
        <EmpresasTable
          empresas={empresas}
          loading={loading || isTogglingEstado}
          onEdit={handleEditarEmpresa}
          onToggleEstado={handleToggleEstado}
          onLicenciaGestionada={handleLicenciaGestionada}
        />

        {/* Diálogos */}
        <CrearEmpresaDialog
          open={isCrearDialogOpen}
          onOpenChange={setIsCrearDialogOpen}
          onSuccess={handleSuccessCrear}
        />

        <EditarEmpresaDialog
          empresa={empresaAEditar}
          open={isEditarDialogOpen}
          onOpenChange={setIsEditarDialogOpen}
          onSuccess={handleSuccessEditar}
        />
      </div>
    </div>
  )
}
