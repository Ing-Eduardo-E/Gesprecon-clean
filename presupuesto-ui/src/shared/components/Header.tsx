import { useLocation } from 'react-router-dom'
import { useAuth } from '@/shared/stores/auth-store'
import { useTenant } from '@/shared/stores/tenant-store'
import { useVigenciaActiva } from '@/shared/stores/vigencia-activa-store'

const ROUTE_LABELS: Record<string, string> = {
  dashboard:        'Dashboard',
  rubros:           'Rubros Presupuestales',
  disponibilidades: 'Certificados de Disponibilidad (CDP)',
  registros:        'Registros Presupuestales (RP)',
  obligaciones:     'Obligaciones Presupuestales (OP)',
  pagos:            'Pagos Presupuestales (PP)',
  ingresos:         'Ingresos',
  modificaciones:   'Modificaciones',
  vigencias:        'Vigencias Fiscales',
  reportes:         'Reportes',
}

export function Header() {
  const location = useLocation()
  const { user } = useAuth()
  const { tenant } = useTenant()
  const { vigenciaActiva } = useVigenciaActiva()

  const segments = location.pathname.split('/').filter(Boolean)
  const currentLabel = ROUTE_LABELS[segments[0] ?? ''] ?? ''

  return (
    <header className="flex h-16 flex-shrink-0 items-center justify-between border-b border-neutral-200 bg-white px-6">
      {/* Breadcrumb */}
      <nav aria-label="Ruta de navegación" className="flex items-center gap-1 text-sm">
        <span className="text-neutral-400">Presupuesto</span>
        {currentLabel && (
          <>
            <span className="text-neutral-300">/</span>
            <span className="font-medium text-neutral-900">{currentLabel}</span>
          </>
        )}
        {segments[1] && (
          <>
            <span className="text-neutral-300">/</span>
            <span className="font-medium text-neutral-900">Detalle</span>
          </>
        )}
      </nav>

      {/* Info de vigencia + tenant + usuario */}
      <div className="flex items-center gap-4 text-sm">
        {vigenciaActiva && (
          <span
            className={
              vigenciaActiva.estado === 'CERRADA'
                ? 'rounded-sm bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700'
                : 'rounded-sm bg-green-100 px-2 py-0.5 text-xs font-medium text-green-700'
            }
          >
            Vigencia {vigenciaActiva.anio}
          </span>
        )}
        {tenant && (
          <span className="hidden text-neutral-500 sm:block">{tenant.nombre}</span>
        )}
        {user && (
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-100 text-xs font-semibold text-primary-700">
              {user.nombre.charAt(0).toUpperCase()}
            </div>
            <span className="hidden text-neutral-700 lg:block">{user.nombre}</span>
          </div>
        )}
      </div>
    </header>
  )
}
