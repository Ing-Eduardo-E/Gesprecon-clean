/**
 * Componente Card para visualización de Empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Solo muestra información de empresa
 * - Presentational Component: Solo recibe datos y renderiza
 * - Composition: Componible con otros componentes
 *
 * Responsabilidades:
 * - Mostrar información visual de la empresa
 * - Mostrar logo o avatar con iniciales
 * - Indicar estado (activa/inactiva)
 * - Mostrar badges de tipo y sector
 */

import React from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/theme'
import { EmpresaEntity } from '../domain/entities/Empresa.entity'
import {
  Building2,
  Mail,
  Phone,
  MapPin,
  Calendar,
  FileText
} from 'lucide-react'

// ============================================================================
// TIPOS
// ============================================================================

interface EmpresaCardProps {
  /**
   * Entidad de empresa a mostrar
   */
  empresa: EmpresaEntity

  /**
   * Mostrar información detallada
   * @default false
   */
  detailed?: boolean

  /**
   * Clase CSS adicional para el contenedor
   */
  className?: string

  /**
   * Callback cuando se hace click en el card
   */
  onClick?: () => void
}

// ============================================================================
// SUB-COMPONENTES
// ============================================================================

/**
 * Avatar de empresa con logo o iniciales
 */
function EmpresaAvatar({ empresa }: { empresa: EmpresaEntity }) {
  const logoUrl = empresa.getLogoUrl()
  
  if (empresa.hasLogo() && logoUrl) {
    return (
      <div className="w-20 h-20 rounded-lg overflow-hidden border-2 border-gesprecon-neutral-200 bg-white shadow-sm">
        <img
          src={logoUrl}
          alt={`Logo de ${empresa.nombre}`}
          className="w-full h-full object-contain p-2"
        />
      </div>
    )
  }

  // Avatar con iniciales
  const initials = empresa.getInitials()
  const bgColor = empresa.isPublica()
    ? 'bg-gesprecon-primary-100'
    : 'bg-purple-100'
  const textColor = empresa.isPublica()
    ? 'text-gesprecon-primary-700'
    : 'text-purple-700'

  return (
    <div
      className={cn(
        'w-20 h-20 rounded-lg flex items-center justify-center',
        'border-2 border-gesprecon-neutral-200 shadow-sm',
        bgColor,
        textColor
      )}
    >
      <span className="text-2xl font-bold">{initials}</span>
    </div>
  )
}

/**
 * Badge de estado (activa/inactiva)
 */
function EstadoBadge({ empresa }: { empresa: EmpresaEntity }) {
  const isActive = empresa.isActive()

  return (
    <Badge
      className={cn(
        'text-xs font-medium',
        isActive
          ? 'bg-green-100 text-green-700 border border-green-300'
          : 'bg-red-100 text-red-700 border border-red-300'
      )}
    >
      {empresa.getEstadoLabel()}
    </Badge>
  )
}

/**
 * Badge de tipo (pública/privada)
 */
function TipoBadge({ empresa }: { empresa: EmpresaEntity }) {
  const isPublica = empresa.isPublica()

  return (
    <Badge
      className={cn(
        'text-xs font-medium',
        isPublica
          ? 'bg-gesprecon-primary-100 text-gesprecon-primary-700 border border-gesprecon-primary-300'
          : 'bg-purple-100 text-purple-700 border border-purple-300'
      )}
    >
      {empresa.getTipoLabel()}
    </Badge>
  )
}

/**
 * Badge de licencia con estado (vigente/por vencer/vencida)
 */
function LicenciaBadge({ empresa }: { empresa: EmpresaEntity }) {
  if (!empresa.fecha_vencimiento_licencia) return null
  
  const diasRestantes = empresa.getDiasRestantesLicencia()
  const fechaVencimiento = empresa.getFechaVencimientoLicencia()
  
  let bgColor = 'bg-green-100'
  let textColor = 'text-green-700'
  let borderColor = 'border-green-300'
  let label = 'Licencia Vigente'
  
  if (empresa.isLicenciaVencida()) {
    bgColor = 'bg-red-100'
    textColor = 'text-red-700'
    borderColor = 'border-red-300'
    label = 'Licencia Vencida'
  } else if (empresa.isLicenciaPorVencer()) {
    bgColor = 'bg-yellow-100'
    textColor = 'text-yellow-700'
    borderColor = 'border-yellow-300'
    label = `Vence en ${diasRestantes} días`
  } else if (diasRestantes > 0) {
    label = `${diasRestantes} días restantes`
  }

  return (
    <Badge
      className={cn(
        'text-xs font-medium',
        bgColor,
        textColor,
        `border ${borderColor}`
      )}
      title={`Vence: ${fechaVencimiento}`}
    >
      {label}
    </Badge>
  )
}

/**
 * Línea de información con icono
 */
function InfoLine({
  icon: Icon,
  label,
  value,
  className
}: {
  icon: React.ElementType
  label: string
  value: string | undefined
  className?: string
}) {
  if (!value) return null

  return (
    <div className={cn('flex items-start gap-2', className)}>
      <Icon className="w-4 h-4 text-gesprecon-neutral-500 mt-0.5 flex-shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="text-xs text-gesprecon-neutral-500 font-medium">
          {label}
        </p>
        <p className="text-sm text-gesprecon-neutral-800 break-words">
          {value}
        </p>
      </div>
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

/**
 * Card de visualización de empresa
 *
 * @example
 * ```tsx
 * <EmpresaCard
 *   empresa={empresaEntity}
 *   detailed={true}
 *   onClick={() => console.log('Clicked')}
 * />
 * ```
 */
export function EmpresaCard({
  empresa,
  detailed = false,
  className,
  onClick
}: EmpresaCardProps) {
  const isClickable = Boolean(onClick)

  return (
    <Card
      className={cn(
        'gesprecon-card-transparent overflow-hidden transition-all duration-200',
        isClickable && 'cursor-pointer hover:shadow-lg hover:scale-[1.01]',
        className
      )}
      onClick={onClick}
    >
      {/* Header con logo y badges */}
      <CardHeader className="pb-4">
        <div className="flex items-start gap-4">
          <EmpresaAvatar empresa={empresa} />

          <div className="flex-1 min-w-0">
            {/* Nombre y NIT */}
            <h3 className="text-lg font-bold text-gesprecon-neutral-900 truncate">
              {empresa.getDisplayName()}
            </h3>
            <p className="text-sm text-gesprecon-neutral-600 font-mono">
              NIT: {empresa.getFormattedNIT()}
            </p>

            {/* Badges */}
            <div className="flex flex-wrap gap-2 mt-2">
              <EstadoBadge empresa={empresa} />
              <TipoBadge empresa={empresa} />
              <LicenciaBadge empresa={empresa} />
              <Badge
                variant="outline"
                className="text-xs text-gesprecon-neutral-600"
              >
                {empresa.getSectorLabel()}
              </Badge>
              {empresa.isNew() && (
                <Badge className="bg-yellow-100 text-yellow-700 border border-yellow-300 text-xs">
                  Nueva
                </Badge>
              )}
            </div>
          </div>
        </div>
      </CardHeader>

      {/* Content con información de contacto */}
      <CardContent className="space-y-3">
        {/* Razón Social */}
        <InfoLine
          icon={Building2}
          label="Razón Social"
          value={empresa.razon_social}
        />

        {/* Email */}
        <InfoLine icon={Mail} label="Email" value={empresa.email} />

        {/* Teléfono */}
        <InfoLine icon={Phone} label="Teléfono" value={empresa.telefono} />

        {/* Dirección */}
        <InfoLine icon={MapPin} label="Dirección" value={empresa.direccion} />

        {/* Información adicional solo en modo detallado */}
        {detailed && (
          <>
            {/* Fecha de registro */}
            <InfoLine
              icon={Calendar}
              label="Fecha de Registro"
              value={new Date(empresa.created_at).toLocaleDateString('es-CO', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
              })}
            />

            {/* Antigüedad */}
            <div className="pt-2 border-t border-gesprecon-neutral-200">
              <div className="flex items-center gap-2 text-xs text-gesprecon-neutral-600">
                <FileText className="w-3 h-3" />
                <span>
                  Empresa registrada hace {empresa.getAgeInDays()} días
                </span>
              </div>
            </div>
          </>
        )}

        {/* Mensaje si la empresa está inactiva */}
        {!empresa.isActive() && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
            <p className="text-xs text-red-700 font-medium">
              Esta empresa se encuentra inactiva. Para más información,
              contacte a soporte.
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
