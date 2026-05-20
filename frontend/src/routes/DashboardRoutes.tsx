import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { RoleProtectedRoute } from './ProtectedRoute'
import { ProtectedRoute } from '@/components/auth'
import { ModuleStub } from './ModuleStub'
import { ContratacionRoutes } from './ContratacionRoutes'
import { NominaRoutes } from './NominaRoutes'

const DemoComprobanteEgreso = React.lazy(() =>
  import('@/components/shared/comprobante-egreso/DemoComprobanteEgreso')
)

// 🔧 FASE 1: SOLO AUTENTICACIÓN Y DASHBOARD BÁSICO
// Temporalmente comentados los módulos con dependencias faltantes (MUI, recharts, formik)
// Se activarán progresivamente después de instalar dependencias

// Lazy load del módulo de contabilidad para reducir bundle inicial
const AsientosContablesPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.AsientosContablesPage }))
)
const PlanCuentasPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.PlanCuentasPage }))
)
const LibroMayorPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.LibroMayorPage }))
)
const PeriodosContablesPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.PeriodosContablesPage }))
)
const EstadosFinancierosPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.EstadosFinancierosPage }))
)
const HomologacionContablePage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.HomologacionContablePage }))
)
const MapeoSUIPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.MapeoSUIPage }))
)

// Lazy load de módulos
const EmpresaManagement = React.lazy(() =>
  import('@/modules/gestion-empresas').then(module => ({
    default: module.EmpresaManagement
  }))
)

const SuperAdminEmpresas = React.lazy(() =>
  import('@/modules/superadmin').then(module => ({
    default: module.SuperAdminEmpresas
  }))
)

const SuperAdminUsuarios = React.lazy(() =>
  import('@/modules/superadmin').then(module => ({
    default: module.SuperAdminUsuarios
  }))
)

// const GestionVigencias = React.lazy(() =>
//   import('@/modules/vigencias/pages/GestionVigencias').then(module => ({
//     default: module.GestionVigencias
//   }))
// )

const GestionUsuarios = React.lazy(() =>
  import('@/modules/usuarios').then(module => ({
    default: module.GestionUsuarios
  }))
)

// Componente de carga simple
const LoadingFallback: React.FC<{ text?: string }> = ({ text = 'Cargando...' }) => (
  <div className="flex items-center justify-center min-h-[400px]">
    <div className="text-center">
      <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-gesprecon-primary-600 border-r-transparent mb-4"></div>
      <p className="text-gesprecon-neutral-600">{text}</p>
    </div>
  </div>
)

const RubrosPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal/presupuesto').then(module => ({
    default: module.RubrosPresupuestalesPage
  }))
)

const GestionBPIN = React.lazy(() =>
  import('@/modules/presupuestal/presupuesto').then(module => ({
    default: module.GestionBPIN
  }))
)

const DisponibilidadesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.DisponibilidadesPage
  }))
)

const ResponsablesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.ResponsablesPage
  }))
)


const GestionCatalogosMaestros = React.lazy(() =>
  import('@/modules/presupuestal/catalogos').then(module => ({
    default: module.GestionCatalogosMaestros
  }))
)

const CatalogosContablesPage = React.lazy(() =>
  import('@/modules/presupuestal/catalogos-contables').then(module => ({
    default: module.CatalogosContablesPage
  }))
)

const GestionBeneficiariosPage = React.lazy(() =>
  import('@/modules/beneficiarios').then(module => ({
    default: module.GestionBeneficiariosPage
  }))
)

const BeneficiariosDashboardPage = React.lazy(() =>
  import('@/modules/beneficiarios').then(module => ({
    default: module.BeneficiariosDashboardPage
  }))
)

const ModificacionesPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal/modificaciones').then(module => ({
    default: module.ModificacionesPresupuestalesPage
  }))
)

const ReporteModificacionesPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteModificacionesPage
  }))
)

const ReporteEjecucionIngresosPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteEjecucionIngresosPage
  }))
)

const ReporteDisponibilidadPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteDisponibilidadPage
  }))
)

const ReporteEjecucionGastosPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteEjecucionGastosPage
  }))
)

const ReporteCDPsPorRubroPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteCDPsPorRubroPage
  }))
)

const ReporteRPsPorRubroPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteRPsPorRubroPage
  }))
)

const ReporteMovimientosMensualesPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteMovimientosMensualesPage
  }))
)

const ReportesContraloriaPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReportesContraloriaPage
  }))
)

const ReporteINPANUTPage = React.lazy(() =>
  import('@/modules/presupuestal/reportes').then(module => ({
    default: module.ReporteINPANUTPage
  }))
)

// ✅ ACTIVADO - Módulo de Registros Presupuestales
const RegistrosPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.RegistrosPresupuestalesPage
  }))
)

// ✅ ACTIVADO - Módulo de Obligaciones Presupuestales
const ObligacionesPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.ObligacionesPresupuestalesPage
  }))
)

// ✅ ACTIVADO - Módulo de Pagos Presupuestales
const PagosPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.PagosPresupuestalesPage
  }))
)
const PACPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.PACPage
  }))
)

// ✅ ACTIVADO - Cierre de Vigencia Fiscal (preview + ejecución)
const CierreVigenciaPage = React.lazy(() =>
  import('@/modules/presupuestal/cierre-vigencia/pages/CierreVigenciaPage').then(module => ({
    default: module.CierreVigenciaPage
  }))
)

// ✅ ACTIVADO - Módulo de Reservas Presupuestales
const ReservasPresupuestalesPage = React.lazy(() =>
  import('@/modules/presupuestal').then(module => ({
    default: module.ReservasPresupuestalesPage
  }))
)

// ✅ ACTIVADO - Dashboard Presupuestal (Enhanced)
const PresupuestalDashboardPage = React.lazy(() =>
  import('@/modules/presupuestal/pages/PresupuestalDashboardEnhancedPage').then(module => ({
    default: module.PresupuestalDashboardEnhancedPage
  }))
)

// ✅ ACTIVADO - Vigencias Futuras Presupuestales
const VigenciasFuturasPage = React.lazy(() =>
  import('@/modules/presupuestal/vigencias-futuras').then(module => ({
    default: module.VigenciasFuturasPage
  }))
)

// ✅ ACTIVADO - DRXC (Documentos de Recaudo por Clasificar)
const DRXCPage = React.lazy(() =>
  import('@/modules/presupuestal/ingresos').then(module => ({
    default: module.DRXCPage
  }))
)

// ✅ ACTIVADO - Reintegros de Ingresos
const ReintegrosPage = React.lazy(() =>
  import('@/modules/presupuestal/ingresos').then(module => ({
    default: module.ReintegrosPage
  }))
)

// ✅ ACTIVADO - Pagos No Presupuestales (Deducciones)
const DeduccionesPage = React.lazy(() =>
  import('@/modules/presupuestal/pagos-no-presupuestales').then(module => ({
    default: module.DeduccionesPage
  }))
)

// ✅ ACTIVADO - Pagos No Presupuestales (Órdenes de Pago)
const OrdenesPagoPage = React.lazy(() =>
  import('@/modules/presupuestal/pagos-no-presupuestales').then(module => ({
    default: module.OrdenesPagoPage
  }))
)

// ✅ ACTIVADO - Módulo de Ingresos Presupuestales
const IngresosMainView = React.lazy(() =>
  import('@/modules/presupuestal/ingresos').then(module => ({
    default: module.IngresosMainView
  }))
)

// ✅ ACTIVADO - Módulo de Deudores (Gestión de terceros para ingresos)
const DeudoresPage = React.lazy(() =>
  import('@/modules/deudores').then(module => ({
    default: module.DeudoresPage
  }))
)

const DeudorDetallePage = React.lazy(() =>
  import('@/modules/deudores').then(module => ({
    default: module.DeudorDetallePage
  }))
)

/**
 * Rutas del Dashboard con React Router
 * 🔧 FASE 1: Solo Dashboard básico y autenticación
 * Los módulos avanzados se activarán progresivamente
 */
export const DashboardRoutes: React.FC = () => {
  return (
    <Routes>
      {/* Configuración - Accesible para ADMIN_EMPRESA */}
      <Route path="configuracion">
        <Route
          path="empresa"
          element={
            <RoleProtectedRoute requiredRole={['ADMIN_GENERAL', 'SUPERADMIN']}>
              <React.Suspense fallback={<div className="flex items-center justify-center h-screen">Cargando...</div>}>
                <EmpresaManagement />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
      </Route>

      {/* 🔧 TEMPORALMENTE DESACTIVADO - Se activará en Fase 2 */}
      {/* Configuración - Accesible para ADMIN_EMPRESA */}
      {/* <Route path="configuracion">
        <Route
          path="vigencias"
          element={
            <ProtectedRoute modulo="VIGENCIAS">
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de vigencias..." />}>
                <GestionVigencias />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="usuarios"
          element={
            <RoleProtectedRoute requiredRole={['ADMIN_GENERAL', 'SUPERADMIN']}>
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de usuarios..." />}>
                <GestionUsuarios />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
      </Route> */}

      {/* Stubs para módulos no implementados */}
      <Route path="configuracion">
        <Route
          path="vigencias"
          element={
            <ModuleStub
              moduleName="Gestión de Vigencias"
              description="Administración de vigencias fiscales"
              features={[
                'Crear vigencias',
                'Activar/cerrar vigencias',
                'Configuración de períodos',
                'Historial de vigencias'
              ]}
            />
          }
        />
        <Route
          path="usuarios"
          element={
            <RoleProtectedRoute requiredRole={['ADMIN_GENERAL', 'SUPERADMIN']}>
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de usuarios..." />}>
                <GestionUsuarios />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
      </Route>

      {/* Admin - Accesible para roles administrativos */}
      <Route path="admin">
        <Route
          path="vigencias"
          element={
            <ModuleStub
              moduleName="Gestión de Vigencias"
              description="Administración de vigencias fiscales"
              features={[
                'Crear vigencias',
                'Activar/cerrar vigencias',
                'Configuración de períodos',
                'Historial de vigencias'
              ]}
            />
          }
        />
      </Route>

      {/* SuperAdmin - Solo accesible para SUPERADMIN */}
      <Route path="superadmin">
        <Route
          path="catalogos-maestros"
          element={
            <RoleProtectedRoute requiredRole="SUPERADMIN">
              <React.Suspense fallback={<div className="flex items-center justify-center h-screen">Cargando...</div>}>
                <GestionCatalogosMaestros />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
        <Route
          path="catalogos-contables"
          element={
            <RoleProtectedRoute requiredRole="SUPERADMIN">
              <React.Suspense fallback={<LoadingFallback text="Cargando catálogos contables..." />}>
                <CatalogosContablesPage />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
        <Route
          path="empresas"
          element={
            <RoleProtectedRoute requiredRole="SUPERADMIN">
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de empresas..." />}>
                <SuperAdminEmpresas />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
        <Route
          path="usuarios"
          element={
            <RoleProtectedRoute requiredRole="SUPERADMIN">
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de usuarios..." />}>
                <SuperAdminUsuarios />
              </React.Suspense>
            </RoleProtectedRoute>
          }
        />
        <Route
          path="configuracion"
          element={
            <RoleProtectedRoute requiredRole="SUPERADMIN">
              <ModuleStub
                moduleName="Configuración Global - SuperAdmin"
                description="Configuración del sistema completo"
                features={[
                  'Configuración de parámetros globales',
                  'Gestión de licencias',
                  'Configuración de notificaciones',
                  'Logs del sistema'
                ]}
              />
            </RoleProtectedRoute>
          }
        />
      </Route>

      {/* Módulo Presupuestal - Las rutas son relativas, el layout se aplica en App.tsx */}
      {/* Dashboard principal del módulo presupuestal */}
      <Route
        index
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Dashboard Presupuestal..." />}>
              <PresupuestalDashboardPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      {/* Presupuesto - Rubros */}
      <Route
        path="presupuesto/rubros"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando rubros presupuestales..." />}>
              <RubrosPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      {/* Presupuesto - Gestión BPIN (solo Alcaldías/Gobernaciones) */}
      <Route
        path="presupuesto/bpin"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Gestión BPIN..." />}>
              <GestionBPIN />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="rubros"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando rubros presupuestales..." />}>
              <RubrosPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="ingresos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando ingresos presupuestales..." />}>
              <IngresosMainView />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="cdp"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando CDPs..." />}>
              <DisponibilidadesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      <Route
        path="rp"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Registros Presupuestales..." />}>
              <RegistrosPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="obligaciones"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Obligaciones Presupuestales..." />}>
              <ObligacionesPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="pagos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Pagos Presupuestales..." />}>
              <PagosPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="pac"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Gestión de PAC..." />}>
              <PACPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reservas"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Reservas Presupuestales..." />}>
              <ReservasPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      <Route
        path="cierre-vigencia"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando cierre de vigencia..." />}>
              <CierreVigenciaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* Vigencias Futuras Presupuestales */}
      <Route
        path="vigencias-futuras"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Vigencias Futuras..." />}>
              <VigenciasFuturasPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* DRXC - Documentos de Recaudo por Clasificar */}
      <Route
        path="ingresos/drxc"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando DRXC..." />}>
              <DRXCPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* Reintegros de Ingresos */}
      <Route
        path="ingresos/reintegros"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Reintegros..." />}>
              <ReintegrosPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* Pagos No Presupuestales - Deducciones */}
      <Route
        path="deducciones"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Deducciones..." />}>
              <DeduccionesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* Pagos No Presupuestales - Órdenes de Pago */}
      <Route
        path="ordenes-pago-np"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Órdenes de Pago No Presupuestales..." />}>
              <OrdenesPagoPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="modificaciones"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando modificaciones presupuestales..." />}>
              <ModificacionesPresupuestalesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/modificaciones"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de modificaciones..." />}>
              <ReporteModificacionesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/ejecucion-ingresos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de ejecución de ingresos..." />}>
              <ReporteEjecucionIngresosPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/disponibilidad"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de disponibilidad..." />}>
              <ReporteDisponibilidadPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/registro"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de registro presupuestal..." />}>
              <ReporteEjecucionGastosPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/cdps-por-rubro"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de CDPs por rubro..." />}>
              <ReporteCDPsPorRubroPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/rps-por-rubro"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de RPs por rubro..." />}>
              <ReporteRPsPorRubroPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/movimientos-mensuales"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte de movimientos mensuales..." />}>
              <ReporteMovimientosMensualesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      {/* Reporte INPANUT - Indicador de PAC No Utilizado */}
      <Route
        path="reportes/inpanut"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reporte INPANUT..." />}>
              <ReporteINPANUTPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      {/* Rutas de Contraloría - CSV para Rendición de Cuentas */}
      <Route
        path="reportes/contraloria"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando reportes de Contraloría..." />}>
              <ReportesContraloriaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/contraloria/f06"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando F06 - Ejecución Ingresos..." />}>
              <ReportesContraloriaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/contraloria/f06a"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando F06A - Relación Ingresos..." />}>
              <ReportesContraloriaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/contraloria/f07"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando F07 - Ejecución Gastos..." />}>
              <ReportesContraloriaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="reportes/contraloria/f07a"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando F07A - Relación Compromisos..." />}>
              <ReportesContraloriaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route path="responsables">
        <Route
          index
          element={<Navigate replace to="/dashboard/configuracion/responsables" />}
        />
        <Route
          path="mapeo-sui"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Mapeo SUI..." />}>
                <MapeoSUIPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
      </Route>
      <Route
        path="registros"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Registros Presupuestales..." />}>
            <RegistrosPresupuestalesPage />
          </React.Suspense>
        }
      />


      {/* Gestión de Deudores (Terceros para Ingresos) */}
      <Route path="ingresos">
        <Route
          path="deudores"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando gestión de deudores..." />}>
                <DeudoresPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="deudores/:id"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando detalle del deudor..." />}>
                <DeudorDetallePage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Beneficiarios */}
      <Route
        path="beneficiarios"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Beneficiarios..." />}>
            <BeneficiariosDashboardPage />
          </React.Suspense>
        }
      />
      {/* Gestión detallada (listado clásico) */}
      <Route
        path="beneficiarios/gestion"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Gestión de Beneficiarios..." />}>
            <GestionBeneficiariosPage />
          </React.Suspense>
        }
      />

      <Route path="contable">
        {/* <Route
          path="dashboard"
          element={
            <ProtectedRoute>
              <ContabilidadDashboardPage />
            </ProtectedRoute>
          }
        /> */}
        <Route
          path="asientos"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Asientos Contables..." />}>
                <AsientosContablesPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="plan-cuentas"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Plan de Cuentas..." />}>
                <PlanCuentasPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="libro-mayor"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Libro Mayor..." />}>
                <LibroMayorPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="periodos"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Periodos Contables..." />}>
                <PeriodosContablesPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="estados-financieros"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Estados Financieros..." />}>
                <EstadosFinancierosPage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
        <Route
          path="homologacion"
          element={
            <ProtectedRoute>
              <React.Suspense fallback={<LoadingFallback text="Cargando Homologación Contable..." />}>
                <HomologacionContablePage />
              </React.Suspense>
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Módulo Comercial está montado directamente en App.tsx */}

      {/* Módulo de Reportes */}
      <Route path="reportes">
        <Route
          path="presupuestal"
          element={
            <ModuleStub
              moduleName="Reportes Presupuestales"
              description="Reportes y análisis presupuestal"
              features={[
                'Ejecución presupuestal',
                'Rezago presupuestal',
                'Formato F8A y F8B',
                'Exportación a Excel'
              ]}
            />
          }
        />
      </Route>

      {/* Módulo de Nómina */}
      <Route path="nomina/*" element={<NominaRoutes />} />

      {/* Módulo de Contratación */}
      <Route path="contratacion/contratos/*" element={<ContratacionRoutes />} />

      {/* Demo: Comprobante de Egreso Universal */}
      <Route
        path="dev/comprobante-demo"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Demo..." />}>
            <DemoComprobanteEgreso />
          </React.Suspense>
        }
      />
    </Routes>
  )
}

