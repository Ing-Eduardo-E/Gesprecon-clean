/**
 * Page: GestionUsuarios
 * Sistema GESPRECON - Frontend
 * 
 * Página para gestionar usuarios de la empresa (solo Admin)
 */

import React, { useState, useEffect, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  UserPlus,
  Search,
  MoreVertical,
  Mail,
  UserX,
  UserCheck,
  Shield,
  Loader2,
  AlertCircle,
  Edit,
  AtSign
} from 'lucide-react'
import { CrearUsuarioModal, EditarUsuarioModal, CambiarEmailModal } from '@/components/usuarios'
import { usuariosService } from '@/services/usuarios.service'
import { authService } from '@/modules/autenticacion/services/authService'
import type { Usuario } from '@/types/usuario.types'

// ============================================================================
// COMPONENT
// ============================================================================

export const GestionUsuarios: React.FC = () => {
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [busqueda, setBusqueda] = useState('')
  const [modalCrear, setModalCrear] = useState(false)
  const [modalEditar, setModalEditar] = useState(false)
  const [modalCambiarEmail, setModalCambiarEmail] = useState(false)
  const [usuarioSeleccionado, setUsuarioSeleccionado] = useState<Usuario | null>(null)

  // Obtener el usuario actual logueado
  const usuarioActual = authService.getCurrentUser()

  const cargarUsuarios = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      
      const response = await usuariosService.listarUsuarios({
        search: busqueda || undefined
      })

      if (response.success) {
        setUsuarios(response.data.usuarios)
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cargar usuarios'
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [busqueda])

  useEffect(() => {
    cargarUsuarios()
  }, [cargarUsuarios])

  const handleBuscar = () => {
    cargarUsuarios()
  }

  const handleCambiarEstado = async (usuario: Usuario) => {
    try {
      await usuariosService.cambiarEstadoUsuario(usuario.id, !usuario.is_active)
      cargarUsuarios()
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar estado'
      setError(errorMessage)
    }
  }

  const handleReenviarEmail = async (usuario: Usuario) => {
    try {
      setLoading(true)
      await usuariosService.reenviarNotificacion(usuario.id)
      setError(null)
      alert('✅ Email reenviado exitosamente con nueva contraseña temporal.\n\nLa contraseña anterior ya no es válida.')
      // Recargar lista para actualizar fecha de último envío
      cargarUsuarios()
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al reenviar email'
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  const handleEditarUsuario = (usuario: Usuario) => {
    setUsuarioSeleccionado(usuario)
    setModalEditar(true)
  }

  const handleCambiarEmail = (usuario: Usuario) => {
    setUsuarioSeleccionado(usuario)
    setModalCambiarEmail(true)
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            Gestión de Usuarios
          </h1>
          <p className="text-muted-foreground mt-2">
            Administra los usuarios de tu empresa
          </p>
        </div>

        <Button onClick={() => setModalCrear(true)}>
          <UserPlus className="h-4 w-4 mr-2" />
          Crear Usuario
        </Button>
      </div>

      {/* Búsqueda */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Buscar por email o nombre..."
                value={busqueda}
                onChange={(e) => setBusqueda(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleBuscar()}
                className="pl-10"
              />
            </div>
            <Button onClick={handleBuscar}>Buscar</Button>
          </div>
        </CardContent>
      </Card>

      {/* Error */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Tabla de usuarios */}
      <Card>
        <CardHeader>
          <CardTitle>Usuarios ({usuarios.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-primary" />
            </div>
          ) : usuarios.length === 0 ? (
            <Alert>
              <AlertDescription>
                No se encontraron usuarios. Crea el primer usuario.
              </AlertDescription>
            </Alert>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Usuario</TableHead>
                  <TableHead>Rol</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead>Último acceso</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {usuarios.map((usuario) => (
                  <TableRow key={usuario.id}>
                    <TableCell>
                      <div>
                        <div className="font-medium">{usuario.nombre_completo}</div>
                        <div className="text-sm text-muted-foreground">{usuario.email}</div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="gap-1">
                        {usuario.rol.codigo === 'ADMIN_GENERAL' && <Shield className="h-3 w-3" />}
                        {usuario.rol.nombre}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {usuario.is_active ? (
                        <Badge className="bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
                          Activo
                        </Badge>
                      ) : (
                        <Badge variant="secondary">
                          Inactivo
                        </Badge>
                      )}
                      {usuario.is_first_login && (
                        <Badge variant="outline" className="ml-2">
                          Pendiente activación
                        </Badge>
                      )}
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {usuario.ultimo_acceso ? (
                        new Date(usuario.ultimo_acceso).toLocaleDateString('es-CO')
                      ) : (
                        'Nunca'
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="sm">
                            <MoreVertical className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          {/* Editar usuario - No permitir editarse a sí mismo */}
                          {usuario.id !== Number(usuarioActual?.id) && (
                            <DropdownMenuItem onClick={() => handleEditarUsuario(usuario)}>
                              <Edit className="h-4 w-4 mr-2" />
                              Editar información
                            </DropdownMenuItem>
                          )}
                          {/* Cambiar email */}
                          {usuario.id !== Number(usuarioActual?.id) && (
                            <DropdownMenuItem onClick={() => handleCambiarEmail(usuario)}>
                              <AtSign className="h-4 w-4 mr-2" />
                              Cambiar email
                            </DropdownMenuItem>
                          )}
                          {/* Mostrar "Reenviar email" solo si el usuario no ha activado su cuenta Y no es el usuario actual */}
                          {usuario.is_first_login && usuario.id !== Number(usuarioActual?.id) && (
                            <DropdownMenuItem onClick={() => handleReenviarEmail(usuario)}>
                              <Mail className="h-4 w-4 mr-2" />
                              Reenviar email
                            </DropdownMenuItem>
                          )}
                          {/* No permitir que el usuario se desactive a sí mismo */}
                          {usuario.id !== Number(usuarioActual?.id) && (
                            <DropdownMenuItem onClick={() => handleCambiarEstado(usuario)}>
                              {usuario.is_active ? (
                                <>
                                  <UserX className="h-4 w-4 mr-2" />
                                  Desactivar
                                </>
                              ) : (
                                <>
                                  <UserCheck className="h-4 w-4 mr-2" />
                                  Activar
                                </>
                              )}
                            </DropdownMenuItem>
                          )}
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Modal crear usuario */}
      <CrearUsuarioModal
        open={modalCrear}
        onOpenChange={setModalCrear}
        onSuccess={cargarUsuarios}
      />

      {/* Modal editar usuario */}
      <EditarUsuarioModal
        open={modalEditar}
        onOpenChange={setModalEditar}
        usuario={usuarioSeleccionado}
        onSuccess={cargarUsuarios}
      />

      {/* Modal cambiar email */}
      <CambiarEmailModal
        open={modalCambiarEmail}
        onOpenChange={setModalCambiarEmail}
        usuario={usuarioSeleccionado}
        onSuccess={cargarUsuarios}
      />
    </div>
  )
}
