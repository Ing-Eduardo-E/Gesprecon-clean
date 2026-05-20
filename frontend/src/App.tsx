import React from 'react'
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'
import { AuthProvider, LoginPage, PasswordRecoveryPage, WelcomePage, ProtectedRoute, PublicRoute, CambiarContrasenaRequerida } from './modules/autenticacion'
import { AccesoDenegado } from './shared/components/AccesoDenegado'
import { DashboardRoutes } from './routes'
import { VigenciaProvider } from './contexts/VigenciaContext'
import { PermisosProvider } from './contexts/PermisosContext'
import { ThemeProvider } from './contexts/ThemeContext'
import { UserPreferencesProvider } from './contexts/UserPreferencesContext'
import { ModuleSelector } from './components/module-selector'
import { PresupuestalLayout } from './modules/presupuestal/components/layout'
import { NominaLayout } from './modules/nomina/components/layout/NominaLayout'
import { ConfiguracionLayout } from './modules/configuracion/components/layout/ConfiguracionLayout'
import { BeneficiariosLayout } from './modules/beneficiarios/components/layout/BeneficiariosLayout'
import { NominaRoutes } from './routes/NominaRoutes'
import { ConfiguracionRoutes } from './routes/ConfiguracionRoutes'
import { ContratacionLayout } from './modules/contratacion/components/layout/ContratacionLayout'
import { ContratacionRoutes } from './routes/ContratacionRoutes'
import { ComercialRoutes } from './routes/ComercialRoutes'
import { ContabilidadLayout } from './modules/contabilidad/components/layout'
import { ContabilidadRoutes } from './routes/ContabilidadRoutes'
import { ViaticosLayout } from './modules/viaticos/components/layout/ViaticosLayout'
import { ViaticosRoutes } from './routes/ViaticosRoutes'

const CentrosCostosDashboard = React.lazy(() =>
  import('./modules/centros-costos').then(m => ({ default: m.CentrosCostosDashboard }))
)

const BeneficiariosDashboardLazy = React.lazy(() =>
  import('./modules/beneficiarios').then(m => ({ default: m.BeneficiariosDashboardPage }))
)

const DemoComprobanteEgreso = React.lazy(() =>
  import('./components/shared/comprobante-egreso/DemoComprobanteEgreso')
)

// Componente temporal mientras se crean los dashboards de cada módulo
const TemporaryModuleLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <div className="p-8">
        <div className="max-w-7xl mx-auto">
          <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold text-yellow-900 dark:text-yellow-200 mb-2">Dashboard en construcción</h2>
            <p className="text-yellow-800 dark:text-yellow-300">Este módulo está siendo desarrollado. Pronto estará disponible.</p>
          </div>
          {children}
        </div>
      </div>
    </div>
  )
}

// Crear cliente de React Query
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 5 * 60 * 1000 // 5 minutos
    }
  }
})

function App() {
  return (
    <ThemeProvider defaultTheme="system" storageKey="gesprecon-theme">
      <UserPreferencesProvider>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <PermisosProvider>
              <VigenciaProvider>
                <Router>
                  <Routes>
                    {/* Rutas públicas */}
                    <Route path="/" element={
                      <PublicRoute>
                        <WelcomePage />
                      </PublicRoute>
                    } />
                    <Route path="/auth/login" element={
                      <PublicRoute>
                        <LoginPage />
                      </PublicRoute>
                    } />
                    <Route path="/auth/password-recovery" element={
                      <PublicRoute>
                        <PasswordRecoveryPage />
                      </PublicRoute>
                    } />

                    {/* Cambio de contraseña obligatorio (primer login / restablecimiento admin) */}
                    <Route path="/auth/cambiar-contrasena-requerida" element={
                      <ProtectedRoute>
                        <CambiarContrasenaRequerida />
                      </ProtectedRoute>
                    } />

                    {/* Selector de Módulos - Pantalla completa sin layout */}
                    {/* Alias /module-selector para compatibilidad con navegaciones internas */}
                    <Route path="/module-selector" element={
                      <ProtectedRoute>
                        <ModuleSelector />
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard" element={
                      <ProtectedRoute>
                        <ModuleSelector />
                      </ProtectedRoute>
                    } />

                    {/* Rutas protegidas de módulos - Con DashboardLayout */}
                    {/* Centros de Costos - Dashboard standalone */}
                    <Route path="/dashboard/centros-costos" element={
                      <ProtectedRoute>
                        <React.Suspense fallback={<div className="flex items-center justify-center h-64"><div className="h-8 w-8 animate-spin rounded-full border-4 border-emerald-500 border-r-transparent" /></div>}>
                          <CentrosCostosDashboard />
                        </React.Suspense>
                      </ProtectedRoute>
                    } />

                    {/* Módulo Presupuestal - Layout Independiente */}
                    <Route path="/dashboard/presupuestal/*" element={
                      <ProtectedRoute>
                        <PresupuestalLayout>
                          <DashboardRoutes />
                        </PresupuestalLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/nomina/*" element={
                      <ProtectedRoute>
                        <NominaLayout>
                          <NominaRoutes />
                        </NominaLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/beneficiarios/*" element={
                      <ProtectedRoute>
                        <BeneficiariosLayout>
                          <React.Suspense fallback={<div className="flex items-center justify-center h-64"><div className="h-8 w-8 animate-spin rounded-full border-4 border-orange-400 border-r-transparent" /></div>}>
                            <BeneficiariosDashboardLazy />
                          </React.Suspense>
                        </BeneficiariosLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/contabilidad/*" element={
                      <ProtectedRoute>
                        <ContabilidadLayout>
                          <ContabilidadRoutes />
                        </ContabilidadLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/contratacion/*" element={
                      <ProtectedRoute>
                        <ContratacionLayout>
                          <ContratacionRoutes />
                        </ContratacionLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/comercial/*" element={
                      <ProtectedRoute>
                        <div className="min-h-screen bg-comercial-bg">
                          <ComercialRoutes />
                        </div>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/reportes/*" element={
                      <ProtectedRoute>
                        <TemporaryModuleLayout>
                          <DashboardRoutes />
                        </TemporaryModuleLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/usuarios/*" element={
                      <ProtectedRoute>
                        <TemporaryModuleLayout>
                          <DashboardRoutes />
                        </TemporaryModuleLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/configuracion/*" element={
                      <ProtectedRoute>
                        <ConfiguracionLayout>
                          <ConfiguracionRoutes />
                        </ConfiguracionLayout>
                      </ProtectedRoute>
                    } />
                    <Route path="/dashboard/viaticos/*" element={
                      <ProtectedRoute>
                        <ViaticosLayout>
                          <ViaticosRoutes />
                        </ViaticosLayout>
                      </ProtectedRoute>
                    } />

                    {/* Dev: Demo Comprobante de Egreso */}
                    <Route path="/dashboard/dev/comprobante-demo" element={
                      <ProtectedRoute>
                        <React.Suspense fallback={<div className="flex items-center justify-center h-screen">Cargando Demo...</div>}>
                          <DemoComprobanteEgreso />
                        </React.Suspense>
                      </ProtectedRoute>
                    } />

                    <Route path="/sin-acceso" element={
                      <ProtectedRoute>
                        <TemporaryModuleLayout>
                          <AccesoDenegado />
                        </TemporaryModuleLayout>
                      </ProtectedRoute>
                    } />
                  </Routes>
                </Router>
              </VigenciaProvider>
            </PermisosProvider>
          </AuthProvider>
          <Toaster position="top-right" richColors />
        </QueryClientProvider>
      </UserPreferencesProvider>
    </ThemeProvider>
  )
}

export default App
