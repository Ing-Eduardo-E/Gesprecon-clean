# Guía de Integración - Reporte de Movimientos y Saldos Mensuales

## Integración en el Router de React

### Opción 1: Usando React Router v6

```typescript
// En tu archivo de rutas principal (ej: App.tsx o routes/index.tsx)
import { Routes, Route } from 'react-router-dom'
import ReporteMovimientosMensualesPage from '@/modules/presupuestal/reportes/pages/ReporteMovimientosMensualesPage'

function PresupuestalRoutes() {
  return (
    <Routes>
      {/* Otras rutas de presupuestal */}
      <Route path="reportes">
        <Route path="disponibilidad" element={<ReporteDisponibilidadPage />} />
        <Route path="modificaciones" element={<ReporteModificacionesPage />} />
        <Route path="ejecucion-ingresos" element={<ReporteEjecucionIngresosPage />} />
        
        {/* ✅ NUEVA RUTA */}
        <Route 
          path="movimientos-mensuales" 
          element={<ReporteMovimientosMensualesPage />} 
        />
      </Route>
    </Routes>
  )
}
```

**URL resultante**: `/presupuestal/reportes/movimientos-mensuales`

### Opción 2: Configuración con Lazy Loading

```typescript
import { lazy, Suspense } from 'react'
import { Routes, Route } from 'react-router-dom'
import LoadingSpinner from '@/components/LoadingSpinner'

// Lazy load para optimizar bundle
const ReporteMovimientosMensualesPage = lazy(
  () => import('@/modules/presupuestal/reportes/pages/ReporteMovimientosMensualesPage')
)

function PresupuestalRoutes() {
  return (
    <Routes>
      <Route path="reportes">
        <Route 
          path="movimientos-mensuales" 
          element={
            <Suspense fallback={<LoadingSpinner />}>
              <ReporteMovimientosMensualesPage />
            </Suspense>
          } 
        />
      </Route>
    </Routes>
  )
}
```

## Integración en el Menú de Navegación

### Estructura de Menú Sugerida

```typescript
// En tu configuración de menú (ej: navigation.ts o sidebar.tsx)
import { FileBarChart, TrendingUp, FileText, Calendar } from 'lucide-react'

export const menuReportes = {
  titulo: 'Reportes Presupuestales',
  icono: FileBarChart,
  submenu: [
    {
      titulo: 'Disponibilidad Presupuestal',
      icono: FileText,
      ruta: '/presupuestal/reportes/disponibilidad',
      descripcion: 'Apropiación final, CDPs y saldos disponibles'
    },
    {
      titulo: 'Modificaciones Presupuestales',
      icono: TrendingUp,
      ruta: '/presupuestal/reportes/modificaciones',
      descripcion: 'Adiciones, reducciones y traslados'
    },
    {
      titulo: 'Ejecución de Ingresos',
      icono: FileText,
      ruta: '/presupuestal/reportes/ejecucion-ingresos',
      descripcion: 'Recaudos y ejecución presupuestal'
    },
    
    // ✅ NUEVA OPCIÓN DE MENÚ
    {
      titulo: 'Movimientos Mensuales',
      icono: Calendar,
      ruta: '/presupuestal/reportes/movimientos-mensuales',
      descripcion: 'Desglose mes a mes de movimientos y saldos',
      nuevo: true // Badge opcional de "nuevo"
    }
  ]
}
```

### Implementación en Sidebar Component

```typescript
// components/Sidebar.tsx
import { Link, useLocation } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'

export default function Sidebar() {
  const location = useLocation()
  
  return (
    <nav className="space-y-2">
      {menuReportes.submenu.map((item) => (
        <Link
          key={item.ruta}
          to={item.ruta}
          className={cn(
            "flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-slate-100",
            location.pathname === item.ruta && "bg-blue-50 text-blue-700"
          )}
        >
          <item.icono className="h-4 w-4" />
          <div className="flex-1">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium">{item.titulo}</span>
              {item.nuevo && (
                <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                  Nuevo
                </Badge>
              )}
            </div>
            <p className="text-xs text-slate-500">{item.descripcion}</p>
          </div>
        </Link>
      ))}
    </nav>
  )
}
```

## Integración con Sistema de Permisos

### Protección de Ruta por Rol

```typescript
import { Navigate } from 'react-router-dom'
import { useAuth } from '@/contexts/AuthContext'

function ProtectedRoute({ children, requiredPermission }: Props) {
  const { user, hasPermission } = useAuth()
  
  if (!user) {
    return <Navigate to="/login" />
  }
  
  if (requiredPermission && !hasPermission(requiredPermission)) {
    return <Navigate to="/unauthorized" />
  }
  
  return <>{children}</>
}

// En las rutas
<Route 
  path="movimientos-mensuales" 
  element={
    <ProtectedRoute requiredPermission="presupuestal.ver_reportes">
      <ReporteMovimientosMensualesPage />
    </ProtectedRoute>
  } 
/>
```

### Permisos Sugeridos

```python
# backend/apps/presupuestal/models.py o permissions.py

class ReportePermissions:
    VER_REPORTES = "presupuestal.ver_reportes"
    EXPORTAR_REPORTES = "presupuestal.exportar_reportes"
    VER_MOVIMIENTOS_MENSUALES = "presupuestal.ver_movimientos_mensuales"
```

## Breadcrumb Navigation

```typescript
// components/Breadcrumb.tsx
import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'

export default function Breadcrumb() {
  // Para /presupuestal/reportes/movimientos-mensuales
  return (
    <nav className="flex items-center gap-2 text-sm text-slate-600 mb-4">
      <Link to="/" className="hover:text-blue-600">Inicio</Link>
      <ChevronRight className="h-4 w-4" />
      <Link to="/presupuestal" className="hover:text-blue-600">Presupuestal</Link>
      <ChevronRight className="h-4 w-4" />
      <Link to="/presupuestal/reportes" className="hover:text-blue-600">Reportes</Link>
      <ChevronRight className="h-4 w-4" />
      <span className="font-medium text-slate-900">Movimientos Mensuales</span>
    </nav>
  )
}
```

## Integración en Dashboard

### Card de Acceso Rápido

```typescript
// pages/DashboardPresupuestal.tsx
import { Link } from 'react-router-dom'
import { Card, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Calendar } from 'lucide-react'

export default function DashboardPresupuestal() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {/* Otras cards de reportes */}
      
      {/* ✅ NUEVA CARD */}
      <Link to="/presupuestal/reportes/movimientos-mensuales">
        <Card className="hover:shadow-lg transition-shadow cursor-pointer">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <Calendar className="h-6 w-6 text-blue-600" />
              </div>
              <div>
                <CardTitle className="text-base">Movimientos Mensuales</CardTitle>
                <CardDescription className="text-xs">
                  Desglose mes a mes por rubro
                </CardDescription>
              </div>
            </div>
          </CardHeader>
        </Card>
      </Link>
    </div>
  )
}
```

## Integración con Backend

### Verificar Endpoint Disponible

```typescript
// utils/checkEndpoints.ts
export async function verificarEndpointMovimientosMensuales() {
  try {
    const response = await fetch('/api/presupuestal/reportes/movimientos-mensuales/', {
      method: 'OPTIONS',
      headers: { 'Authorization': `Bearer ${token}` }
    })
    
    if (response.ok) {
      console.log('✅ Endpoint de movimientos mensuales disponible')
      return true
    } else {
      console.error('❌ Endpoint no disponible:', response.status)
      return false
    }
  } catch (error) {
    console.error('❌ Error al verificar endpoint:', error)
    return false
  }
}
```

### Fallback si Backend no Está Listo

```typescript
// pages/ReporteMovimientosMensualesPage.tsx
import { useEffect, useState } from 'react'
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert'
import { AlertCircle } from 'lucide-react'

export default function ReporteMovimientosMensualesPage() {
  const [endpointDisponible, setEndpointDisponible] = useState<boolean | null>(null)
  
  useEffect(() => {
    verificarEndpointMovimientosMensuales().then(setEndpointDisponible)
  }, [])
  
  if (endpointDisponible === false) {
    return (
      <div className="container mx-auto py-6 px-4">
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Funcionalidad en Desarrollo</AlertTitle>
          <AlertDescription>
            El endpoint del backend para este reporte aún no está disponible.
            Por favor, contacta al equipo de desarrollo.
          </AlertDescription>
        </Alert>
      </div>
    )
  }
  
  return (
    <div className="container mx-auto py-6 px-4">
      <ReporteMovimientosMensuales />
    </div>
  )
}
```

## Testing de Integración

### Test de Navegación

```typescript
// __tests__/navigation.test.tsx
import { render, screen } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import userEvent from '@testing-library/user-event'
import App from '@/App'

describe('Navegación a Reporte de Movimientos Mensuales', () => {
  test('debe navegar correctamente desde el menú', async () => {
    const user = userEvent.setup()
    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>
    )
    
    // Navegar por el menú
    await user.click(screen.getByText('Reportes'))
    await user.click(screen.getByText('Movimientos Mensuales'))
    
    // Verificar que se cargó la página correcta
    expect(screen.getByText('Reporte de Movimientos y Saldos Mensuales')).toBeInTheDocument()
  })
})
```

## Checklist de Integración

- [ ] Agregar ruta en el router principal
- [ ] Agregar opción en el menú de navegación
- [ ] Configurar permisos de acceso
- [ ] Agregar breadcrumb navigation
- [ ] Crear card de acceso rápido en dashboard
- [ ] Implementar lazy loading si es necesario
- [ ] Configurar protección de ruta
- [ ] Verificar endpoint del backend
- [ ] Implementar fallback si backend no está listo
- [ ] Agregar tests de navegación
- [ ] Documentar en guía de usuario
- [ ] Notificar al equipo sobre nueva funcionalidad

## Troubleshooting

### Problema: Ruta no se carga

**Solución:**
1. Verificar que el import está correcto
2. Revisar que la ruta no esté duplicada
3. Asegurar que el componente se exporta como default

### Problema: Permisos no funcionan

**Solución:**
1. Verificar que el usuario tenga el permiso asignado en backend
2. Revisar que el sistema de permisos esté implementado
3. Comprobar que el token JWT incluya los permisos

### Problema: 404 al acceder

**Solución:**
1. Verificar configuración del servidor (nginx, apache)
2. Asegurar que hay fallback a index.html para SPA
3. Revisar que el basename del Router esté configurado

## Contacto y Soporte

Para problemas de integración, contacta a:
- **Frontend Lead**: [nombre@empresa.com]
- **Backend Lead**: [nombre@empresa.com]
- **DevOps**: [nombre@empresa.com]

---

**Última actualización**: Diciembre 2025
