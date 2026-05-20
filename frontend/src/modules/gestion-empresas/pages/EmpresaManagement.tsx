/**
 * Página principal de Gestión de Empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Solo orquesta componentes de gestión
 * - Composition: Compone múltiples componentes
 * - Container/Presentational: Separa lógica de presentación
 *
 * Responsabilidades:
 * - Proveer contexto de empresa
 * - Orquestar componentes hijos
 * - Manejar navegación de regreso
 * - Mostrar estados de carga y error
 */

import { useState } from 'react'
import { ArrowLeft, RefreshCw, Edit, Upload, Shield } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { EmpresaProvider, useEmpresaContext } from '../context/EmpresaContext'
import { EmpresaCard } from '../components/EmpresaCard'
import { EmpresaForm } from '../components/EmpresaForm'
import { LogoUploader } from '../components/LogoUploader'
import { EmpresaStats } from '../components/EmpresaStats'
import { DiasLaboralesConfig } from '../components/DiasLaboralesConfig'
import { useAuth } from '@/modules/autenticacion'

// ============================================================================
// TIPOS
// ============================================================================

interface EmpresaManagementProps {
  /**
   * Callback para regresar al dashboard
   */
  onBack?: () => void
}

type ViewMode = 'view' | 'edit'

// ============================================================================
// SUB-COMPONENTES
// ============================================================================

/**
 * Header de la página con título y botón de regreso
 */
function PageHeader({ onBack }: { onBack?: () => void }) {
  const { refetch, loading } = useEmpresaContext()

  return (
    <div className="mb-6">
      <div className="flex items-center justify-between mb-4">
        {/* Título y botón de regreso */}
        <div className="flex items-center gap-3">
          {onBack && (
            <Button
              variant="ghost"
              size="icon"
              onClick={onBack}
              className="hover:bg-gesprecon-primary-100"
              aria-label="Regresar al dashboard"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
          )}
          <div>
            <h1 className="text-2xl font-bold text-gesprecon-neutral-900">
              Gestión de Empresa
            </h1>
            <p className="text-sm text-gesprecon-neutral-600">
              Administre la información de su empresa
            </p>
          </div>
        </div>

        {/* Botón de refrescar */}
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
      </div>

      {/* Separador */}
      <div className="h-px bg-gesprecon-neutral-200" />
    </div>
  )
}

/**
 * Skeleton de carga
 */
function LoadingSkeleton() {
  return (
    <div className="animate-pulse space-y-4">
      <div className="gesprecon-card-transparent p-6 space-y-4">
        <div className="flex items-start gap-4">
          <div className="w-20 h-20 rounded-lg bg-gesprecon-neutral-200" />
          <div className="flex-1 space-y-2">
            <div className="h-6 bg-gesprecon-neutral-200 rounded w-1/3" />
            <div className="h-4 bg-gesprecon-neutral-200 rounded w-1/4" />
            <div className="flex gap-2">
              <div className="h-6 bg-gesprecon-neutral-200 rounded w-20" />
              <div className="h-6 bg-gesprecon-neutral-200 rounded w-24" />
            </div>
          </div>
        </div>
        <div className="space-y-2">
          <div className="h-4 bg-gesprecon-neutral-200 rounded w-full" />
          <div className="h-4 bg-gesprecon-neutral-200 rounded w-5/6" />
          <div className="h-4 bg-gesprecon-neutral-200 rounded w-4/6" />
        </div>
      </div>
    </div>
  )
}

/**
 * Mensaje de error
 */
function ErrorMessage({ error, supportEmail }: { error: string; supportEmail?: string | null }) {
  return (
    <Alert variant="destructive" className="border-red-300">
      <AlertDescription>
        <p className="font-medium">{error}</p>
        {supportEmail && (
          <p className="mt-2 text-sm">
            Para más información, contacte a:{' '}
            <a
              href={`mailto:${supportEmail}`}
              className="underline font-medium"
            >
              {supportEmail}
            </a>
          </p>
        )}
      </AlertDescription>
    </Alert>
  )
}

/**
 * Contenido principal de la página
 */
function PageContent({ onBack }: EmpresaManagementProps) {
  const { empresa, loading, error, supportEmail, refetch, updateEmpresa } = useEmpresaContext()
  const { user } = useAuth()
  const [viewMode, setViewMode] = useState<ViewMode>('view')
  const [isLogoDialogOpen, setIsLogoDialogOpen] = useState(false)
  const [isUpdatingDiasLaborales, setIsUpdatingDiasLaborales] = useState(false)

  // Manejar cambio a modo edición
  const handleEdit = () => {
    setViewMode('edit')
  }

  // Manejar regreso a modo vista
  const handleCancelEdit = () => {
    setViewMode('view')
  }

  // Manejar guardado exitoso
  const handleSaveSuccess = () => {
    setViewMode('view')
  }

  // Manejar apertura del diálogo de logo
  const handleOpenLogoDialog = () => {
    setIsLogoDialogOpen(true)
  }

  // Manejar cierre del diálogo de logo
  const handleCloseLogoDialog = () => {
    setIsLogoDialogOpen(false)
  }

  // Manejar subida exitosa del logo
  const handleLogoUploadSuccess = () => {
    setIsLogoDialogOpen(false)
    refetch() // Refrescar datos de la empresa para obtener nuevo logo
  }

  // Manejar guardado de configuración de días laborales
  const handleSaveDiasLaborales = async (data: {
    tipo_horario: string
    dias_laborales: Record<string, boolean>
    ajustar_pagos_primeros_dias: boolean
    dia_limite_pago_mes: number
  }) => {
    setIsUpdatingDiasLaborales(true)
    try {
      await updateEmpresa(data)
      await refetch()
    } finally {
      setIsUpdatingDiasLaborales(false)
    }
  }

  // Si está en modo edición, mostrar formulario
  if (viewMode === 'edit' && empresa) {
    return (
      <div className="min-h-screen bg-gesprecon-neutral-50 p-6">
        <EmpresaForm
          onBack={handleCancelEdit}
          initialData={empresa}
          mode="edit"
          onSuccess={handleSaveSuccess}
        />
      </div>
    )
  }

  // Modo vista normal
  return (
    <div className="min-h-screen bg-gesprecon-neutral-50 p-6">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <PageHeader onBack={onBack} />

        {/* Estado de carga */}
        {loading && !empresa && <LoadingSkeleton />}

        {/* Estado de error */}
        {error && !loading && (
          <ErrorMessage error={error} supportEmail={supportEmail} />
        )}

        {/* Contenido principal */}
        {empresa && !loading && (
          <div className="space-y-6">
            {/* Card de información */}
            <EmpresaCard empresa={empresa} detailed={true} />

            {/* Acciones rápidas */}
            <div className="gesprecon-card-transparent p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-gesprecon-neutral-700">
                  Acciones Rápidas
                </h3>
              </div>
              <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3">
                <Button
                  variant="outline"
                  onClick={handleEdit}
                  className="gap-2 justify-start"
                >
                  <Edit className="h-4 w-4" />
                  Editar Información
                </Button>
                <Button
                  variant="outline"
                  onClick={handleOpenLogoDialog}
                  className="gap-2 justify-start"
                >
                  <Upload className="h-4 w-4" />
                  Gestionar Logo
                </Button>
              </div>
            </div>

            {/* Estadísticas de la empresa - Solo para Admin y SuperAdmin */}
            {(user?.rol?.codigo === 'ADMIN_EMPRESA' || user?.rol?.codigo === 'SUPERADMIN') && (
              <div className="gesprecon-card-transparent p-4">
                <h3 className="text-sm font-semibold text-gesprecon-neutral-700 mb-4">
                  Estadísticas
                </h3>
                <EmpresaStats />
              </div>
            )}

            {/* Configuración de Días Laborales - Solo para Administradores */}
            {(user?.rol?.codigo === 'ADMIN_EMPRESA' || user?.rol?.codigo === 'ADMIN_GENERAL') && (
              <DiasLaboralesConfig
                tipoHorario={empresa.tipo_horario || 'LUN_VIE'}
                diasLaborales={empresa.dias_laborales || {}}
                ajustarPagosPrimerosDias={empresa.ajustar_pagos_primeros_dias ?? true}
                diaLimitePagoMes={empresa.dia_limite_pago_mes || 28}
                onSave={handleSaveDiasLaborales}
                loading={isUpdatingDiasLaborales}
              />
            )}

            {/* Información adicional */}
            <div className="gesprecon-card-transparent p-4">
              <h3 className="text-sm font-semibold text-gesprecon-neutral-700 mb-2">
                Información del Sistema
              </h3>
              <div className="space-y-1 text-xs text-gesprecon-neutral-600">
                <p>
                  <span className="font-medium">ID de Empresa:</span>{' '}
                  {empresa.id}
                </p>
                <p>
                  <span className="font-medium">Última actualización:</span>{' '}
                  {new Date(empresa.updated_at).toLocaleString('es-CO')}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Dialog de Gestión de Logo */}
        <Dialog open={isLogoDialogOpen} onOpenChange={setIsLogoDialogOpen}>
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>Gestionar Logo de Empresa</DialogTitle>
              <DialogDescription>
                Sube o actualiza el logo de tu empresa. Formatos aceptados: JPG, PNG, GIF (máx. 2MB)
              </DialogDescription>
            </DialogHeader>
            <LogoUploader
              currentLogoUrl={empresa?.getLogoUrl() || null}
              onSuccess={handleLogoUploadSuccess}
              onCancel={handleCloseLogoDialog}
            />
          </DialogContent>
        </Dialog>
      </div>
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

/**
 * Página de Gestión de Empresa
/**
 * Componente para SuperAdmin sin empresa
 */
function SuperAdminMessage({ onBack }: { onBack?: () => void }) {
  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {onBack && (
            <Button variant="ghost" size="icon" onClick={onBack}>
              <ArrowLeft className="w-5 h-5" />
            </Button>
          )}
          <div>
            <h1 className="text-2xl font-bold text-gesprecon-neutral-900">
              Configuración de Empresa
            </h1>
            <p className="text-sm text-gesprecon-neutral-600">
              Usuario SuperAdmin - Nivel Sistema
            </p>
          </div>
        </div>
      </div>

      {/* Mensaje informativo */}
      <Alert className="bg-blue-50 border-blue-200">
        <Shield className="w-5 h-5 text-blue-600" />
        <AlertDescription className="text-blue-900">
          <strong>Usuario SuperAdmin:</strong> Como SuperAdmin, usted no está asociado a ninguna empresa específica.
          Su rol es administrar todas las empresas del sistema desde el módulo de SuperAdmin.
          <br /><br />
          Para gestionar empresas, acceda al módulo <strong>SuperAdmin → Gestión de Empresas</strong> desde el menú lateral.
        </AlertDescription>
      </Alert>
    </div>
  )
}

/**
 * Provee contexto y orquesta componentes del módulo
 *
 * @example
 * ```tsx
 * <EmpresaManagement onBack={() => navigate('/dashboard')} />
 * ```
 */
export function EmpresaManagement({ onBack }: EmpresaManagementProps) {
  const { user } = useAuth()

  // Si es SuperAdmin, mostrar mensaje informativo
  if (user?.rol?.codigo === 'SUPERADMIN') {
    return <SuperAdminMessage onBack={onBack} />
  }

  // Para usuarios con empresa, cargar el provider normal
  return (
    <EmpresaProvider autoLoad={true}>
      <PageContent onBack={onBack} />
    </EmpresaProvider>
  )
}
