# 🛡️ Sistema de Aprobaciones Presupuestales - Documentación

## 📋 **Descripción General**

El Sistema de Aprobaciones Presupuestales controla el bloqueo y desbloqueo de presupuestos para evitar modificaciones no autorizadas. Es un sistema de **seguridad** que protege la integridad de los datos presupuestales una vez que han sido aprobados oficialmente.

## 🎯 **Características Principales**

- ✅ **Bloqueo/Desbloqueo** de presupuestos por tipo (INGRESOS/GASTOS)
- ✅ **Control por vigencia fiscal** independiente
- ✅ **Validación de permisos** de usuario para operaciones
- ✅ **Historial completo** de aprobaciones y cambios
- ✅ **Integración transparente** con otros formularios
- ✅ **Alertas visuales** en tiempo real del estado

## 🏗️ **Arquitectura del Sistema**

### **Componentes Principales:**
```
AprobacionesPresupuestalesPage.tsx    # Página principal de gestión
├── FormularioAprobacion.tsx          # Formulario para aprobar/desaprobar
├── TablaAprobaciones.tsx             # Historial de aprobaciones
├── AlertaAprobacionPresupuestal.tsx  # Componente reutilizable de alerta
└── useAprobaciones.ts                # Hook de estado y lógica
```

### **Servicios y Utilidades:**
```
services/aprobacionesService.ts       # Cliente API REST
utils/aprobacionesHelpers.ts          # Funciones auxiliares
types/aprobaciones.types.ts           # Tipos TypeScript
```

## 🚀 **Uso del Sistema**

### **1. Página Principal**
```typescript
import { AprobacionesPresupuestalesPage } from '@/modules/presupuestal/presupuestos'

// En DashboardLayout
<AprobacionesPresupuestalesPage onCerrar={() => setVistaActual('dashboard')} />
```

### **2. Integración en Formularios**
```typescript
import { AlertaAprobacionPresupuestal, TipoPresupuesto } from '@/modules/presupuestal/presupuestos'

// En cualquier formulario presupuestal
<AlertaAprobacionPresupuestal
  tipoPresupuesto={TipoPresupuesto.GASTO}
  vigenciaFiscal={2025}
  mostrarDetalle={true}
/>
```

### **3. Validación Antes de Operaciones**
```typescript
import { validarOperacionPresupuestal, TipoPresupuesto } from '@/modules/presupuestal/presupuestos'

// Antes de crear/modificar rubros
const validacion = await validarOperacionPresupuestal(
  TipoPresupuesto.GASTO,
  vigenciaActual,
  'crear_rubro'
)

if (!validacion.permitida) {
  alert(validacion.mensaje)
  return
}
```

### **4. Hook para Estado en Componentes**
```typescript
import { useAprobaciones } from '@/modules/presupuestal/presupuestos'

const MiFormulario = () => {
  const { estaAprobado, validarOperacion } = useAprobaciones(vigenciaActual)
  
  const gastosAprobados = estaAprobado(TipoPresupuesto.GASTO, vigenciaActual)
  
  return (
    <div>
      {gastosAprobados && <div>⚠️ Presupuesto bloqueado</div>}
    </div>
  )
}
```

## 🔐 **Estados del Sistema**

### **Estados Posibles:**
- **BORRADOR**: Presupuesto permite modificaciones
- **APROBADO**: Presupuesto bloqueado contra cambios

### **Tipos de Presupuesto:**
- **INGRESO**: Control independiente para ingresos
- **GASTO**: Control independiente para gastos

### **Flujo de Estados:**
```
BORRADOR → APROBADO → BORRADOR (desaprobación)
```

## 🎨 **Diseño y UX**

### **Cumple Reglas CLAUDE.md:**
- ✅ **<400 líneas** por componente
- ✅ **Embebible** en DashboardLayout
- ✅ **Botón cerrar** obligatorio (X, variant="outline", size="sm")
- ✅ **Diseño compacto** con grid responsive
- ✅ **shadcn/ui exclusivo**
- ✅ **Colores GESPRECON** (--gesprecon-fog, etc.)

### **Alertas Estándar:**
```typescript
// Verde: Presupuesto permite modificaciones
<Alert className="border-green-200 bg-green-50">

// Naranja: Presupuesto bloqueado
<Alert className="border-orange-200 bg-orange-50">

// Azul: Cargando estado
<Alert className="border-blue-200 bg-blue-50">
```

## 🔧 **Endpoints Backend**

### **API Disponible:**
```
GET    /api/presupuestal/aprobaciones/           # Listar aprobaciones
POST   /api/presupuestal/aprobaciones/aprobar/   # Aprobar presupuesto  
POST   /api/presupuestal/aprobaciones/desaprobar/ # Desaprobar presupuesto
GET    /api/presupuestal/aprobaciones/estado/    # Consultar estado
POST   /api/presupuestal/aprobaciones/validar-operacion/ # Validar operación
GET    /api/presupuestal/aprobaciones/estadisticas/ # Estadísticas
GET    /api/presupuestal/aprobaciones/permisos/  # Verificar permisos usuario
```

## 🧪 **Testing y Validación**

### **Casos de Prueba Críticos:**
1. **Aprobar presupuesto** → Debe bloquear modificaciones
2. **Desaprobar presupuesto** → Debe permitir modificaciones  
3. **Validar operación** → Debe rechazar si está bloqueado
4. **Verificar permisos** → Solo usuarios autorizados
5. **Cambio de vigencia** → Estados independientes por vigencia

### **Comandos de Verificación:**
```bash
# Verificar tipos TypeScript
npx tsc --noEmit

# Verificar lint
npx eslint "src/modules/presupuestal/presupuestos/**/*.{ts,tsx}"

# Verificar construcción
npm run build
```

## 💡 **Mejores Prácticas**

### **Para Desarrolladores:**
1. **Siempre validar** antes de operaciones presupuestales
2. **Mostrar alertas** informativas en formularios 
3. **Manejar errores** de conexión graciosamente
4. **Usar tipos TypeScript** para seguridad de datos
5. **Respetar permisos** de usuario en UI

### **Para Usuarios:**
1. **Aprobar presupuestos** solo cuando estén finalizados
2. **Desaprobar con justificación** cuando sea necesario
3. **Verificar vigencia** antes de operaciones
4. **Documentar cambios** en observaciones

## 🚨 **Limitaciones y Consideraciones**

- **Solo administradores** pueden aprobar/desaprobar por defecto
- **Estados independientes** por tipo y vigencia
- **Sin rollback automático** - desaprobación es manual
- **Requiere conexión** al backend para validaciones
- **Cache de estado** se actualiza en tiempo real

## 📞 **Soporte e Integración**

Para integrar este sistema en nuevos formularios:

1. Importar `AlertaAprobacionPresupuestal`
2. Agregar validación con `validarOperacionPresupuestal`
3. Mostrar estados con `useAprobaciones` hook
4. Seguir patrones de diseño establecidos

**Recuerda**: Este sistema **protege** la integridad presupuestal de entidades públicas colombianas. Una mala configuración puede afectar procesos oficiales.