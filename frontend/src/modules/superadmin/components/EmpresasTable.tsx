/**
 * EmpresasTable.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Tabla de empresas con acciones para SuperAdmin
 *
 * Responsabilidades:
 * - Mostrar lista de empresas con estadísticas
 * - Ordenamiento y paginación
 * - Acciones: Editar, Activar/Desactivar
 * - Badges de estado
 */

import { useMemo, useState } from 'react'
import { formatISODate } from '@/utils/dateUtils'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Edit, Power, PowerOff, Building2, Shield } from 'lucide-react'
import { dashboardComponents } from '@/lib/theme'
import type { EmpresaConEstadisticas } from '../types/superadmin.types'
import { LicenciaBadge } from './LicenciaBadge'
import { GestionarLicenciaDialog } from './GestionarLicenciaDialog'

// ============================================================================
// TYPES
// ============================================================================

interface EmpresasTableProps {
  /**
   * Lista de empresas
   */
  empresas: EmpresaConEstadisticas[]

  /**
   * Estado de carga
   */
  loading?: boolean

  /**
   * Callback al editar empresa
   */
  onEdit?: (empresa: EmpresaConEstadisticas) => void

  /**
   * Callback al toggle estado
   */
  onToggleEstado?: (empresa: EmpresaConEstadisticas) => void

  /**
   * Callback al gestionar licencia exitosamente
   */
  onLicenciaGestionada?: () => void
}

// ============================================================================
// SUB-COMPONENTES
// ============================================================================

/**
 * Badge de tipo de empresa
 */
function TipoBadge({ tipo }: { tipo: string }) {
  const variant = tipo === 'PUBLICA' ? 'default' : 'secondary'
  return (
    <Badge variant={variant} className="text-xs">
      {tipo}
    </Badge>
  )
}

/**
 * Badge de estado (activa/inactiva)
 */
function EstadoBadge({ activa }: { activa: boolean }) {
  return activa ? (
    <Badge className="bg-green-500 text-white text-xs">Activa</Badge>
  ) : (
    <Badge variant="destructive" className="text-xs">
      Inactiva
    </Badge>
  )
}

/**
 * Skeleton de tabla
 */
function TableSkeleton() {
  return (
    <div className="space-y-3">
      {[1, 2, 3, 4, 5].map((i) => (
        <div key={i} className="flex gap-4 animate-pulse">
          <div className="h-12 bg-gesprecon-neutral-200 rounded flex-1" />
        </div>
      ))}
    </div>
  )
}

/**
 * Mensaje de tabla vacía
 */
function EmptyState() {
  return (
    <div className="text-center py-12">
      <Building2 className="w-12 h-12 mx-auto text-gesprecon-neutral-400 mb-4" />
      <p className="text-gesprecon-neutral-600 font-medium">No hay empresas registradas</p>
      <p className="text-sm text-gesprecon-neutral-500 mt-1">
        Crea la primera empresa para comenzar
      </p>
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

export function EmpresasTable({
  empresas,
  loading = false,
  onEdit,
  onToggleEstado,
  onLicenciaGestionada
}: EmpresasTableProps) {
  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [empresaGestionarLicencia, setEmpresaGestionarLicencia] =
    useState<EmpresaConEstadisticas | null>(null)

  // ---------------------------------------------------------------------------
  // Memoización
  // ---------------------------------------------------------------------------

  const sortedEmpresas = useMemo(() => {
    return [...empresas].sort((a, b) => a.nombre.localeCompare(b.nombre))
  }, [empresas])

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleGestionarLicencia = (empresa: EmpresaConEstadisticas) => {
    setEmpresaGestionarLicencia(empresa)
  }

  const handleCloseGestionarLicencia = () => {
    setEmpresaGestionarLicencia(null)
  }

  const handleLicenciaGestionadaSuccess = () => {
    setEmpresaGestionarLicencia(null)
    if (onLicenciaGestionada) {
      onLicenciaGestionada()
    }
  }

  // ---------------------------------------------------------------------------
  // Renders
  // ---------------------------------------------------------------------------

  if (loading) {
    return <TableSkeleton />
  }

  if (empresas.length === 0) {
    return <EmptyState />
  }

  return (
    <div className={dashboardComponents.table.container}>
      <Table>
        <TableHeader
          className={`${dashboardComponents.table.header} bg-green-700 dark:bg-green-800`}
        >
          <TableRow>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              Logo
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              Empresa
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              NIT
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              Tipo
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              Estado
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCell} text-gray-100 dark:text-gray-400 text-center`}
            >
              Licencia
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCellCenter} text-gray-100 dark:text-gray-400 text-center`}
            >
              Usuarios
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCellCenter} text-gray-100 dark:text-gray-400 text-center`}
            >
              Vigencias
            </TableHead>
            <TableHead
              className={`${dashboardComponents.table.headerCellCenter} text-gray-100 dark:text-gray-400 text-center`}
            >
              Acciones
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {sortedEmpresas.map((empresa) => (
            <TableRow key={empresa.id} className={dashboardComponents.table.row}>
              {/* Logo */}
              <TableCell>
                {empresa.logotipo_url ? (
                  <img
                    src={empresa.logotipo_url}
                    alt={empresa.nombre}
                    className="w-10 h-10 rounded object-cover"
                  />
                ) : (
                  <div className="w-10 h-10 rounded bg-gesprecon-neutral-200 flex items-center justify-center">
                    <Building2 className="w-5 h-5 text-gesprecon-neutral-500" />
                  </div>
                )}
              </TableCell>

              {/* Empresa */}
              <TableCell>
                <div>
                  <p className="font-medium text-gesprecon-neutral-900">{empresa.nombre}</p>
                  <p className="text-xs text-gesprecon-neutral-500">{empresa.razon_social}</p>
                </div>
              </TableCell>

              {/* NIT */}
              <TableCell className="text-sm text-gesprecon-neutral-600">
                {empresa.nit}
              </TableCell>

              {/* Tipo */}
              <TableCell>
                <TipoBadge tipo={empresa.tipo} />
              </TableCell>

              {/* Estado */}
              <TableCell>
                <EstadoBadge activa={empresa.activa} />
              </TableCell>

              {/* Licencia */}
              <TableCell>
                <div className="space-y-1">
                  <LicenciaBadge
                    estado={empresa.licencia.estado}
                    diasRestantes={empresa.licencia.dias_restantes}
                    vigente={empresa.licencia.licencia_vigente}
                    size="sm"
                  />
                  {empresa.licencia.fecha_vencimiento && (
                    <p className="text-xs text-gesprecon-neutral-500">
                      {formatISODate(empresa.licencia.fecha_vencimiento, {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric'
                      })}
                    </p>
                  )}
                </div>
              </TableCell>

              {/* Usuarios */}
              <TableCell className="text-center">
                <div className="text-sm">
                  <span className="font-semibold text-gesprecon-neutral-900">
                    {empresa.usuarios_activos}
                  </span>
                  <span className="text-gesprecon-neutral-500">
                    /{empresa.total_usuarios}
                  </span>
                </div>
              </TableCell>

              {/* Vigencias */}
              <TableCell className="text-center">
                <span className="text-sm font-medium text-gesprecon-neutral-900">
                  {empresa.vigencias_count}
                </span>
              </TableCell>

              {/* Acciones */}
              <TableCell className="text-right">
                <div className="flex items-center justify-end gap-2">
                  {/* Botón Editar */}
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onEdit?.(empresa)}
                    className="h-8 w-8"
                    title="Editar empresa"
                  >
                    <Edit className="h-4 w-4" />
                  </Button>

                  {/* Botón Gestionar Licencia */}
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => handleGestionarLicencia(empresa)}
                    className="h-8 w-8 text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300 hover:bg-blue-50 dark:hover:bg-blue-950"
                    title="Gestionar licencia"
                  >
                    <Shield className="h-4 w-4" />
                  </Button>

                  {/* Botón Toggle Estado */}
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onToggleEstado?.(empresa)}
                    className={`h-8 w-8 ${
                      empresa.activa
                        ? 'text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300'
                        : 'text-green-600 dark:text-green-400 hover:text-green-700 dark:hover:text-green-300'
                    }`}
                    title={empresa.activa ? 'Desactivar empresa' : 'Activar empresa'}
                  >
                    {empresa.activa ? (
                      <PowerOff className="h-4 w-4" />
                    ) : (
                      <Power className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {/* Diálogo de gestión de licencia */}
      <GestionarLicenciaDialog
        open={!!empresaGestionarLicencia}
        onClose={handleCloseGestionarLicencia}
        empresa={empresaGestionarLicencia}
        onSuccess={handleLicenciaGestionadaSuccess}
      />
    </div>
  )
}
