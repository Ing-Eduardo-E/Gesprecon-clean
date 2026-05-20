import React, { Suspense, lazy } from 'react'
import { Loader2 } from 'lucide-react'

interface LazyLoadWrapperProps {
  children: React.ReactNode
  fallback?: React.ReactNode
}

/**
 * Componente wrapper para implementar lazy loading con un fallback personalizado
 */
export const LazyLoadWrapper: React.FC<LazyLoadWrapperProps> = ({ 
  children, 
  fallback = (
    <div className="flex items-center justify-center p-8">
      <Loader2 className="h-8 w-8 animate-spin text-primary" />
      <span className="ml-2 text-muted-foreground">Cargando...</span>
    </div>
  )
}) => {
  return (
    <Suspense fallback={fallback}>
      {children}
    </Suspense>
  )
}

/**
 * Función para crear componentes lazy load con un fallback personalizado
 */
export const createLazyComponent = <T extends React.ComponentType<unknown>>(
  importFunc: () => Promise<{ default: T }>,
  fallback?: React.ReactNode
) => {
  const LazyComponent = lazy(importFunc)
  
  return (props: React.ComponentProps<T>) => (
    <LazyLoadWrapper fallback={fallback}>
      <LazyComponent {...props} />
    </LazyLoadWrapper>
  )
}

/**
 * Componentes lazy load para las páginas del módulo de nómina
 */
export const LazyLiquidacionesPage = createLazyComponent(
  () => import('../pages/LiquidacionesPage').then(module => ({ default: module.LiquidacionesPage })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Liquidaciones...</span>
  </div>
)

export const LazyPrestacionesPage = createLazyComponent(
  () => import('../pages/PrestacionesPage').then(module => ({ default: module.PrestacionesPage })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Prestaciones...</span>
  </div>
)

export const LazyEmpleadoDetail = createLazyComponent(
  () => import('./EmpleadoDetail').then(module => ({ default: module.EmpleadoDetail })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Detalles del Empleado...</span>
  </div>
)

export const LazyFlujoLiquidacionNominaModal = createLazyComponent(
  () => import('./FlujoLiquidacionNominaModal').then(module => ({ default: module.FlujoLiquidacionNominaModal })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Flujo de Liquidación...</span>
  </div>
)

export const LazyValidacionDisponibilidadPresupuestalModal = createLazyComponent(
  () => import('./ValidacionDisponibilidadPresupuestalModal').then(module => ({ default: module.ValidacionDisponibilidadPresupuestalModal })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Validación Presupuestal...</span>
  </div>
)

export const LazyGenerarAsientoContableModal = createLazyComponent(
  () => import('./GenerarAsientoContableModal').then(module => ({ default: module.GenerarAsientoContableModal })),
  <div className="flex items-center justify-center p-8">
    <Loader2 className="h-8 w-8 animate-spin text-primary" />
    <span className="ml-2 text-muted-foreground">Cargando Generación de Asiento...</span>
  </div>
)