/**
 * Tabla de administradores de empresas para SuperAdmin
 * Sistema GESPRECON - Clean Architecture
 */

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table'
import { UserCheck, UserX, Mail, Building2, Calendar } from 'lucide-react'
import type { UsuarioAdmin } from '../../types/superadmin.types'
import { formatearFecha } from '@/lib/utils/formatters'
import { dashboardComponents } from '@/lib/theme'

interface UsuariosAdminTableProps {
  usuarios: UsuarioAdmin[]
  loading?: boolean
  onToggleEstado?: (usuario: UsuarioAdmin) => void
  onCambiarEmail?: (usuario: UsuarioAdmin) => void
}

export function UsuariosAdminTable({
  usuarios,
  loading = false,
  onToggleEstado,
  onCambiarEmail
}: UsuariosAdminTableProps) {
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gesprecon-primary-600" />
        <span className="ml-3 text-sm text-gesprecon-neutral-600">
          Cargando administradores...
        </span>
      </div>
    )
  }

  if (usuarios.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <Building2 className="h-12 w-12 text-gesprecon-neutral-400 mb-4" />
        <h3 className="text-lg font-medium text-gesprecon-neutral-900 mb-2">
          No se encontraron administradores
        </h3>
        <p className="text-sm text-gesprecon-neutral-600 max-w-md">
          No hay administradores que coincidan con los filtros aplicados.
        </p>
      </div>
    )
  }

  /**
   * Obtener badge de estado del usuario
   */
  const getEstadoBadge = (usuario: UsuarioAdmin) => {
    if (!usuario.is_active) {
      return (
        <Badge className={dashboardComponents.table.statusBadge.inactive}>
          <UserX className="h-3 w-3 mr-1" />
          Inactivo
        </Badge>
      )
    }

    if (usuario.estado_activacion === 'activo') {
      return (
        <Badge className={dashboardComponents.table.statusBadge.active}>
          <UserCheck className="h-3 w-3 mr-1" />
          Activo
        </Badge>
      )
    }

    if (usuario.estado_activacion === 'pendiente') {
      return (
        <Badge className={dashboardComponents.table.statusBadge.pending}>
          <Calendar className="h-3 w-3 mr-1" />
          Pendiente
        </Badge>
      )
    }

    if (usuario.estado_activacion === 'expirado') {
      return (
        <Badge className={dashboardComponents.table.statusBadge.default}>
          <Calendar className="h-3 w-3 mr-1" />
          Expirado
        </Badge>
      )
    }

    return null
  }

  return (
    <div className={dashboardComponents.table.container}>
      <Table>
        <TableHeader 
          className={dashboardComponents.table.header}
          style={{ backgroundColor: '#15803d' }}
        >
          <TableRow className="border-b border-gesprecon-success-800 hover:bg-gesprecon-success-700">
            <TableHead 
              className={dashboardComponents.table.headerCell}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Administrador
            </TableHead>
            <TableHead 
              className={dashboardComponents.table.headerCell}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Email
            </TableHead>
            <TableHead 
              className={dashboardComponents.table.headerCell}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Empresa
            </TableHead>
            <TableHead 
              className={dashboardComponents.table.headerCell}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Estado
            </TableHead>
            <TableHead 
              className={dashboardComponents.table.headerCell}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Último acceso
            </TableHead>
            <TableHead 
              className={dashboardComponents.table.headerCellRight}
              style={{ color: '#cbd5e1', textAlign: 'center' }}
            >
              Acciones
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {usuarios.map((usuario) => (
            <TableRow key={usuario.id} className={dashboardComponents.table.row}>
              {/* Columna: Administrador */}
              <TableCell className={dashboardComponents.table.cell}>
                <div className="flex flex-col">
                  <span className={dashboardComponents.table.text.primary}>
                    {usuario.nombre_completo}
                  </span>
                  {usuario.telefono && (
                    <span className={dashboardComponents.table.text.secondary}>
                      {usuario.telefono}
                    </span>
                  )}
                </div>
              </TableCell>

              {/* Columna: Email */}
              <TableCell className={dashboardComponents.table.cell}>
                <div className="flex items-center gap-1 text-sm">
                  <Mail className="h-3 w-3 text-gesprecon-neutral-400" />
                  <span className="truncate">{usuario.email}</span>
                </div>
              </TableCell>

              {/* Columna: Empresa */}
              <TableCell className={dashboardComponents.table.cell}>
                {usuario.empresa_info ? (
                  <div className="flex flex-col">
                    <span className={dashboardComponents.table.text.primary}>
                      {usuario.empresa_info.nombre}
                    </span>
                    <div className="flex items-center gap-2">
                      <span className={dashboardComponents.table.text.secondary}>
                        {usuario.empresa_info.nit}
                      </span>
                      <Badge 
                        variant="outline" 
                        className={
                          usuario.empresa_info.tipo === 'PUBLICA' 
                            ? dashboardComponents.table.typeBadge.publica
                            : dashboardComponents.table.typeBadge.eice
                        }
                      >
                        {usuario.empresa_info.tipo}
                      </Badge>
                    </div>
                  </div>
                ) : (
                  <span className={dashboardComponents.table.text.muted}>
                    Sin empresa
                  </span>
                )}
              </TableCell>

              {/* Columna: Estado */}
              <TableCell className={dashboardComponents.table.cellCenter}>{getEstadoBadge(usuario)}</TableCell>

              {/* Columna: Último acceso */}
              <TableCell className={dashboardComponents.table.cell}>
                {usuario.last_login ? (
                  <span className={dashboardComponents.table.text.muted}>
                    {formatearFecha(usuario.last_login)}
                  </span>
                ) : (
                  <span className={dashboardComponents.table.text.secondary}>
                    Nunca
                  </span>
                )}
              </TableCell>

              {/* Columna: Acciones */}
              <TableCell className={dashboardComponents.table.cellRight}>
                <div className="flex items-center justify-end gap-2">
                  {/* Botón: Cambiar email */}
                  {onCambiarEmail && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => onCambiarEmail(usuario)}
                      className={dashboardComponents.table.actionButton.edit}
                      title="Cambiar email"
                    >
                      <Mail className="h-4 w-4" />
                    </Button>
                  )}

                  {/* Botón: Toggle estado */}
                  {onToggleEstado && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => onToggleEstado(usuario)}
                      className={
                        usuario.is_active 
                          ? dashboardComponents.table.actionButton.deactivate
                          : dashboardComponents.table.actionButton.activate
                      }
                      title={usuario.is_active ? 'Desactivar usuario' : 'Activar usuario'}
                    >
                      {usuario.is_active ? (
                        <UserX className="h-4 w-4" />
                      ) : (
                        <UserCheck className="h-4 w-4" />
                      )}
                    </Button>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
