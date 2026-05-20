/**
 * Página de gestión de administradores de empresas para SuperAdmin
 * Sistema GESPRECON - Clean Architecture
 */

import { useState } from 'react'
import { ArrowLeft, Users, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useToast } from '@/hooks/use-toast'
import { useSuperAdminUsuarios } from '../hooks/useSuperAdminUsuarios'
import { useToggleEstadoUsuario } from '../hooks/useToggleEstadoUsuario'
import { useCambiarEmailAdmin } from '../hooks/useCambiarEmailAdmin'
import { UsuariosAdminTable } from '../components/administradores/UsuariosAdminTable'
import { FiltrosUsuariosAdmin } from '../components/administradores/FiltrosUsuariosAdmin'
import { ToggleEstadoUsuarioDialog } from '../components/administradores/ToggleEstadoUsuarioDialog'
import { CambiarEmailUsuarioDialog } from '../components/administradores/CambiarEmailUsuarioDialog'
import type { UsuarioAdmin } from '../types/superadmin.types'
import { logger } from '@/utils/logger'

interface SuperAdminUsuariosProps {
  onBack?: () => void
}

export function SuperAdminUsuarios({ onBack }: SuperAdminUsuariosProps = {}) {
  const { toast } = useToast()

  // Estado de la página
  const {
    usuarios,
    loading,
    error,
    filtros,
    setFiltros,
    clearFiltros,
    refetch,
    total
  } = useSuperAdminUsuarios({ autoLoad: true })

  // Hooks de acciones
  const toggleEstadoHook = useToggleEstadoUsuario()
  const cambiarEmailHook = useCambiarEmailAdmin()

  // Estado de diálogos
  const [usuarioSeleccionado, setUsuarioSeleccionado] = useState<UsuarioAdmin | null>(null)
  const [dialogToggleEstadoOpen, setDialogToggleEstadoOpen] = useState(false)
  const [dialogCambiarEmailOpen, setDialogCambiarEmailOpen] = useState(false)

  /**
   * Abrir diálogo de toggle de estado
   */
  const handleOpenToggleEstado = (usuario: UsuarioAdmin) => {
    setUsuarioSeleccionado(usuario)
    setDialogToggleEstadoOpen(true)
  }

  /**
   * Abrir diálogo de cambiar email
   */
  const handleOpenCambiarEmail = (usuario: UsuarioAdmin) => {
    setUsuarioSeleccionado(usuario)
    setDialogCambiarEmailOpen(true)
  }

  /**
   * Confirmar toggle de estado
   */
  const handleConfirmToggleEstado = async (motivo: string) => {
    if (!usuarioSeleccionado) return

    try {
      await toggleEstadoHook.toggleEstado(usuarioSeleccionado.id, { motivo })

      const accion = usuarioSeleccionado.is_active ? 'desactivado' : 'activado'

      toast({
        title: 'Estado actualizado',
        description: `El administrador ha sido ${accion} exitosamente.`,
        variant: 'default'
      })

      // Cerrar diálogo y refrescar lista
      setDialogToggleEstadoOpen(false)
      await refetch()
    } catch (err) {
      // El error ya se muestra en el diálogo
      logger.error('Error al cambiar estado:', err)
    }
  }

  /**
   * Confirmar cambio de email
   */
  const handleConfirmCambiarEmail = async (nuevoEmail: string, motivo: string) => {
    if (!usuarioSeleccionado) return

    try {
      const resultado = await cambiarEmailHook.cambiarEmail(usuarioSeleccionado.id, {
        nuevo_email: nuevoEmail,
        motivo
      })

      // Mostrar mensaje según si se envió o no la notificación
      const notificacionEnviada = resultado.notificacion_enviada
      const descripcion = notificacionEnviada
        ? `El email ha sido cambiado a ${nuevoEmail}. Se ha enviado una notificación al nuevo correo con las instrucciones de acceso.`
        : `El email ha sido cambiado a ${nuevoEmail}, pero no se pudo enviar la notificación por email. ${resultado.notificacion_mensaje || ''}`

      toast({
        title: notificacionEnviada ? '✅ Email actualizado' : '⚠️ Email actualizado (sin notificación)',
        description: descripcion,
        variant: notificacionEnviada ? 'default' : 'destructive'
      })

      // Cerrar diálogo y refrescar lista
      setDialogCambiarEmailOpen(false)
      await refetch()
    } catch (err) {
      // El error ya se muestra en el diálogo
      logger.error('Error al cambiar email:', err)
    }
  }

  return (
    <div className="min-h-screen bg-gesprecon-neutral-50 p-6">
      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center gap-4 mb-2">
          {onBack && (
            <Button
              variant="ghost"
              size="icon"
              onClick={onBack}
              className="shrink-0"
            >
              <ArrowLeft className="h-5 w-5" />
            </Button>
          )}

          <div className="flex-1">
            <div className="flex items-center gap-3">
              <Users className="h-7 w-7 text-gesprecon-primary-600" />
              <div>
                <h1 className="text-2xl font-bold text-gesprecon-neutral-900">
                  Gestión de Administradores
                </h1>
                <p className="text-sm text-gesprecon-neutral-600">
                  Administre los usuarios administradores de empresas del sistema
                </p>
              </div>
            </div>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={refetch}
            disabled={loading}
            className="shrink-0"
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
        </div>

        {/* Contador de resultados */}
        {!loading && (
          <div className="flex items-center gap-2 text-sm text-gesprecon-neutral-600 mt-4">
            <Users className="h-4 w-4" />
            <span>
              Mostrando <span className="font-semibold">{usuarios.length}</span> de{' '}
              <span className="font-semibold">{total}</span> administradores
            </span>
          </div>
        )}
      </div>

      {/* Filtros */}
      <div className="mb-6">
        <FiltrosUsuariosAdmin
          filtros={filtros}
          onFiltrosChange={setFiltros}
          onClearFiltros={clearFiltros}
        />
      </div>

      {/* Error general */}
      {error && (
        <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <div className="flex-shrink-0 w-5 h-5 rounded-full bg-red-100 flex items-center justify-center">
              <span className="text-red-600 text-xs font-bold">!</span>
            </div>
            <div className="flex-1">
              <h3 className="text-sm font-medium text-red-800">
                Error al cargar administradores
              </h3>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={refetch}
              className="text-red-600 hover:text-red-700"
            >
              Reintentar
            </Button>
          </div>
        </div>
      )}

      {/* Tabla de usuarios */}
      <UsuariosAdminTable
        usuarios={usuarios}
        loading={loading}
        onToggleEstado={handleOpenToggleEstado}
        onCambiarEmail={handleOpenCambiarEmail}
      />

      {/* Diálogo: Toggle Estado */}
      <ToggleEstadoUsuarioDialog
        open={dialogToggleEstadoOpen}
        onOpenChange={setDialogToggleEstadoOpen}
        usuario={usuarioSeleccionado}
        onConfirm={handleConfirmToggleEstado}
        loading={toggleEstadoHook.loading}
      />

      {/* Diálogo: Cambiar Email */}
      <CambiarEmailUsuarioDialog
        open={dialogCambiarEmailOpen}
        onOpenChange={setDialogCambiarEmailOpen}
        usuario={usuarioSeleccionado}
        onConfirm={handleConfirmCambiarEmail}
        loading={cambiarEmailHook.loading}
      />
    </div>
  )
}
