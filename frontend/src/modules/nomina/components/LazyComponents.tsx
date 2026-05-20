import React, { Suspense, lazy } from 'react'
import { Loader2 } from 'lucide-react'

// Importar hook personalizado
import { useLazyLoad } from '../hooks/useLazyLoad'

// Importar tipos para las interfaces
interface LiquidacionNomina {
  id: string
  periodo: {
    mes: number
    año: number
  }
  resumen: {
    total_devengado: number
    total_descuentos: number
    total_prestaciones: number
    total_parafiscales: number
  }
}

interface LoadingFallbackProps {
  message?: string
}

const LoadingFallback: React.FC<LoadingFallbackProps> = ({ 
  message = 'Cargando...' 
}) => (
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">{message}</span>
  </div>
)

/**
 * Componentes lazy load para las páginas del módulo de nómina
 */
export const LazyLiquidacionesPage = lazy(() => import('../pages/LiquidacionesPage').then(module => ({ default: module.LiquidacionesPage })))
export const LazyPrestacionesPage = lazy(() => import('../pages/PrestacionesPage').then(module => ({ default: module.PrestacionesPage })))
export const LazyEmpleadoDetail = lazy(() => import('./EmpleadoDetail').then(module => ({ default: module.EmpleadoDetail })))
export const LazyFlujoLiquidacionNominaModal = lazy(() => import('./FlujoLiquidacionNominaModal').then(module => ({ default: module.FlujoLiquidacionNominaModal })))
export const LazyValidacionDisponibilidadPresupuestalModal = lazy(() => import('./ValidacionDisponibilidadPresupuestalModal').then(module => ({ default: module.ValidacionDisponibilidadPresupuestalModal })))
export const LazyGenerarAsientoContableModal = lazy(() => import('./GenerarAsientoContableModal').then(module => ({ default: module.GenerarAsientoContableModal })))

/**
 * Componentes wrapper con Suspense para cada lazy component
 */
export const LiquidacionesPageWithSuspense: React.FC = () => (
  <Suspense fallback={<LoadingFallback message="Cargando Liquidaciones..." />}>
    <LazyLiquidacionesPage />
  </Suspense>
)

export const PrestacionesPageWithSuspense: React.FC = () => (
  <Suspense fallback={<LoadingFallback message="Cargando Prestaciones..." />}>
    <LazyPrestacionesPage />
  </Suspense>
)

/**
 * Componentes wrapper para modales con Suspense
 */
interface EmpleadoDetailProps {
  empleadoId: string
  onEdit?: (empleado: unknown) => void
  onConvertToBeneficiario?: (empleado: unknown) => void
  showConvertButton?: boolean
}

interface FlujoLiquidacionNominaModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (liquidacion: unknown) => void
}

interface ValidacionDisponibilidadPresupuestalModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (validacion: unknown) => void
}

interface GenerarAsientoContableModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  liquidacionNomina?: LiquidacionNomina
  onSuccess?: (asientoContable: unknown) => void
}

export const EmpleadoDetailWithSuspense: React.FC<EmpleadoDetailProps> = (props) => (
  <Suspense fallback={<LoadingFallback message="Cargando Detalles del Empleado..." />}>
    <LazyEmpleadoDetail {...props} />
  </Suspense>
)

export const FlujoLiquidacionNominaModalWithSuspense: React.FC<FlujoLiquidacionNominaModalProps> = (props) => (
  <Suspense fallback={<LoadingFallback message="Cargando Flujo de Liquidación..." />}>
    <LazyFlujoLiquidacionNominaModal {...props} />
  </Suspense>
)

export const ValidacionDisponibilidadPresupuestalModalWithSuspense: React.FC<ValidacionDisponibilidadPresupuestalModalProps> = (props) => (
  <Suspense fallback={<LoadingFallback message="Cargando Validación Presupuestal..." />}>
    <LazyValidacionDisponibilidadPresupuestalModal {...props} />
  </Suspense>
)

export const GenerarAsientoContableModalWithSuspense: React.FC<GenerarAsientoContableModalProps> = (props) => (
  <Suspense fallback={<LoadingFallback message="Cargando Generación de Asiento..." />}>
    <LazyGenerarAsientoContableModal {...props} />
  </Suspense>
)


/**
 * Componente para lazy load basado en la visibilidad
 */
interface VisibilityLazyLoadProps {
  children: React.ReactNode
  fallback?: React.ReactNode
  rootMargin?: string
}

export const VisibilityLazyLoad: React.FC<VisibilityLazyLoadProps> = ({ 
  children, 
  fallback = <LoadingFallback />,
}) => {
  const { hasIntersected, elementRef } = useLazyLoad()

  return (
    <div ref={elementRef}>
      {hasIntersected ? children : fallback}
    </div>
  )
}