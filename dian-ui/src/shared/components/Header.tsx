import { useLocation } from 'react-router-dom'
import { useAuth } from '@/shared/stores/auth-store'
import { useTenant } from '@/shared/stores/tenant-store'
import { useVigenciaActiva } from '@/shared/stores/vigencia-activa-store'
import { cn } from '@/shared/lib/cn'

const ROUTE_LABELS: Record<string, string> = {
  '/dashboard':           'Dashboard',
  '/nomina-electronica':  'Nómina Electrónica DIAN',
  '/documentos-soporte':  'Documentos Soporte',
  '/notas':               'Notas Crédito / Débito',
  '/tracking':            'Tracking y Auditoría',
}

function getBreadcrumb(pathname: string): string {
  const base = '/' + pathname.split('/')[1]
  return ROUTE_LABELS[base ?? ''] ?? 'DIAN'
}

export function Header() {
  const { pathname } = useLocation()
  const { user } = useAuth()
  const { tenant } = useTenant()
  const { vigenciaActiva } = useVigenciaActiva()

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-neutral-200 bg-white px-6">
      <h1 className="text-sm font-semibold text-neutral-800">{getBreadcrumb(pathname)}</h1>

      <div className="flex items-center gap-2">
        {vigenciaActiva && (
          <span
            className={cn(
              'rounded px-2 py-0.5 text-xs font-medium',
              vigenciaActiva.estado === 'CERRADA'
                ? 'bg-red-50 text-red-700'
                : 'bg-green-50 text-green-700',
            )}
          >
            {vigenciaActiva.anio} · {vigenciaActiva.estado}
          </span>
        )}

        {tenant && (
          <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs text-neutral-600">
            {tenant.nombre}
          </span>
        )}

        {user && (
          <span className="text-xs font-medium text-neutral-700">{user.nombre}</span>
        )}
      </div>
    </header>
  )
}
