/**
 * Tarjeta de Beneficiario - Componente para mostrar detalles
 *
 * Muestra información completa de un beneficiario en formato de tarjeta.
 * Útil para vistas de detalle, previsualización, etc.
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  User,
  Mail,
  Phone,
  MapPin,
  Briefcase,
  IdCard,
  Edit,
  Trash2,
  CheckCircle2,
  XCircle,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { Beneficiario } from '../types/beneficiarios.types'
import {
  TipoBeneficiarioLabels,
  TipoPersonaLabels,
  TipoIdentificacionLabels,
  EstadoBeneficiario,
} from '../types/beneficiarios.types'

export interface TarjetaBeneficiarioProps {
  /** Beneficiario a mostrar */
  beneficiario: Beneficiario

  /** Mostrar botones de acciones */
  mostrarAcciones?: boolean

  /** Callback para editar */
  onEditar?: (beneficiario: Beneficiario) => void

  /** Callback para eliminar */
  onEliminar?: (beneficiario: Beneficiario) => void

  /** Callback para activar/inactivar */
  onCambiarEstado?: (beneficiario: Beneficiario) => void

  /** Clases CSS adicionales */
  className?: string

  /** Mostrar información completa o resumida */
  modo?: 'completo' | 'resumido'
}

export const TarjetaBeneficiario: React.FC<TarjetaBeneficiarioProps> = ({
  beneficiario,
  mostrarAcciones = false,
  onEditar,
  onEliminar,
  onCambiarEstado,
  className,
  modo = 'completo',
}) => {
  const esActivo = beneficiario.estado === EstadoBeneficiario.ACTIVO

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <div className="flex-shrink-0 w-12 h-12 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
              <User className="w-6 h-6 text-white" />
            </div>
            <div className="flex-1 min-w-0">
              <CardTitle className="text-lg truncate">
                {beneficiario.nombre_completo}
              </CardTitle>
              <div className="flex items-center gap-2 mt-1">
                <Badge
                  variant={esActivo ? 'default' : 'secondary'}
                  className={cn(
                    'text-xs',
                    esActivo ? 'bg-green-500 hover:bg-green-600' : 'bg-gray-400'
                  )}
                >
                  {esActivo ? (
                    <CheckCircle2 className="w-3 h-3 mr-1" />
                  ) : (
                    <XCircle className="w-3 h-3 mr-1" />
                  )}
                  {esActivo ? 'Activo' : 'Inactivo'}
                </Badge>
                <Badge variant="outline" className="text-xs">
                  {TipoBeneficiarioLabels[beneficiario.tipo_beneficiario]}
                </Badge>
                <Badge variant="outline" className="text-xs">
                  {TipoPersonaLabels[beneficiario.tipo_persona]}
                </Badge>
              </div>
            </div>
          </div>

          {/* Botones de acciones */}
          {mostrarAcciones && (
            <div className="flex gap-1">
              {onEditar && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onEditar(beneficiario)}
                  className="h-8 w-8 p-0"
                >
                  <Edit className="h-4 w-4" />
                </Button>
              )}
              {onCambiarEstado && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onCambiarEstado(beneficiario)}
                  className="h-8 w-8 p-0"
                >
                  {esActivo ? (
                    <XCircle className="h-4 w-4 text-orange-500" />
                  ) : (
                    <CheckCircle2 className="h-4 w-4 text-green-500" />
                  )}
                </Button>
              )}
              {onEliminar && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onEliminar(beneficiario)}
                  className="h-8 w-8 p-0 hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4 text-red-500" />
                </Button>
              )}
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Identificación */}
        <div className="flex items-center gap-2 text-sm">
          <IdCard className="w-4 h-4 text-gray-400 flex-shrink-0" />
          <span className="text-gray-600">
            {TipoIdentificacionLabels[beneficiario.tipo_identificacion]}:
          </span>
          <span className="font-medium">{beneficiario.numero_identificacion}</span>
        </div>

        {/* Email */}
        {beneficiario.email && (
          <div className="flex items-center gap-2 text-sm">
            <Mail className="w-4 h-4 text-gray-400 flex-shrink-0" />
            <a
              href={`mailto:${beneficiario.email}`}
              className="text-blue-600 hover:underline truncate"
            >
              {beneficiario.email}
            </a>
          </div>
        )}

        {/* Teléfono */}
        {beneficiario.telefono && (
          <div className="flex items-center gap-2 text-sm">
            <Phone className="w-4 h-4 text-gray-400 flex-shrink-0" />
            <a
              href={`tel:${beneficiario.telefono}`}
              className="text-blue-600 hover:underline"
            >
              {beneficiario.telefono}
            </a>
          </div>
        )}

        {/* Dirección */}
        {beneficiario.direccion && (
          <div className="flex items-start gap-2 text-sm">
            <MapPin className="w-4 h-4 text-gray-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <div className="text-gray-700">{beneficiario.direccion}</div>
              {(beneficiario.ciudad || beneficiario.departamento) && (
                <div className="text-xs text-gray-500 mt-0.5">
                  {beneficiario.ciudad}
                  {beneficiario.ciudad && beneficiario.departamento && ', '}
                  {beneficiario.departamento}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Cargo */}
        {beneficiario.cargo && modo === 'completo' && (
          <div className="flex items-center gap-2 text-sm">
            <Briefcase className="w-4 h-4 text-gray-400 flex-shrink-0" />
            <span className="text-gray-600">Cargo:</span>
            <span className="font-medium">{beneficiario.cargo}</span>
          </div>
        )}

        {/* Información adicional en modo completo */}
        {modo === 'completo' && beneficiario.puede_ser_responsable && (
          <div className="pt-2 mt-2 border-t">
            <Badge variant="outline" className="bg-purple-50 text-purple-700 text-xs">
              ✓ Puede ser responsable de documentos
            </Badge>
          </div>
        )}

        {/* Auditoría en modo completo */}
        {modo === 'completo' && (
          <div className="pt-2 mt-2 border-t text-xs text-gray-500 space-y-1">
            {beneficiario.created_by && (
              <div>Creado por: {beneficiario.created_by}</div>
            )}
            {beneficiario.created_at && (
              <div>
                Fecha creación:{' '}
                {new Date(beneficiario.created_at).toLocaleDateString('es-CO')}
              </div>
            )}
            {beneficiario.updated_by && (
              <div>Última modificación: {beneficiario.updated_by}</div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
