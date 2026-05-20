# Guía de Manejo de Errores Presupuestales

## 📋 Descripción General

Esta guía documenta el sistema centralizado de manejo de errores presupuestales implementado en Gesprecon. El sistema proporciona mensajes de error amigables y específicos para los usuarios cuando intentan realizar operaciones presupuestales que no cumplen con las validaciones del backend.

## 🎯 Objetivo

Proporcionar una forma consistente y reutilizable de manejar errores presupuestales en todos los módulos del sistema (CDP, RP, Obligaciones, Órdenes de Pago, etc.), mejorando la experiencia del usuario con mensajes claros y accionables.

## 📁 Ubicación de los Archivos

```
frontend/src/modules/presupuestal/shared/utils/
├── presupuestoErrorHandler.ts    # Utilidades de manejo de errores
├── index.ts                       # Exportaciones
└── GUIA_MANEJO_ERRORES_PRESUPUESTALES.md  # Esta guía
```

## 🔧 Componentes del Sistema

### 1. Tipos de Errores Presupuestales

El sistema identifica y maneja 3 tipos principales de errores:

```typescript
export type TipoErrorPresupuestal = 
  | ''PRESUPUESTO_NO_APROBADO''    // Presupuesto de la vigencia no está aprobado
  | ''SALDO_INSUFICIENTE''         // No hay saldo suficiente para la operación
  | ''VIGENCIA_INVALIDA''          // La vigencia especificada no es válida
```

### 2. Funciones Principales

#### `analizarErrorPresupuestal(error: unknown): ErrorPresupuestal | null`

Analiza un error de Axios y determina si es un error presupuestal específico.

**Retorna:**
- Objeto `ErrorPresupuestal` si detecta un error presupuestal conocido
- `null` si es un error genérico o no relacionado con presupuesto

#### `formatearMensajeError(errorInfo: ErrorPresupuestal): MensajeError`

Formatea un error presupuestal en un mensaje amigable para el usuario.

**Retorna:**
- Objeto con `titulo` y `descripcion` optimizados para mostrar en toast

## 🚀 Implementación en Nuevos Módulos

### Paso 1: Importar las utilidades

```typescript
import { analizarErrorPresupuestal, formatearMensajeError } from ''../../shared/utils''
import { toast } from ''sonner''
```

### Paso 2: Implementar en el manejador de errores

```typescript
const handleSubmit = async (data: FormData) => {
  try {
    // Tu lógica de creación/actualización
    await mutation.mutateAsync(data)
    
    // Éxito
    toast.success(''Operación exitosa'')
    
  } catch (error) {
    console.log(''🔍 [NombrePagina] Entrando al bloque catch con error:'', error)
    
    // Analizar si es un error presupuestal específico
    console.log(''🔍 [NombrePagina] Llamando a analizarErrorPresupuestal'')
    const errorPresupuestal = analizarErrorPresupuestal(error)
    console.log(''📋 [NombrePagina] Resultado del análisis:'', errorPresupuestal)
    
    if (errorPresupuestal) {
      console.log(''✅ [NombrePagina] Se detectó un error presupuestal, formateando mensaje'')
      const mensajeFormateado = formatearMensajeError(errorPresupuestal)
      console.log(''📝 [NombrePagina] Mensaje formateado:'', mensajeFormateado)
      console.log(''🔍 [NombrePagina] Mostrando toast con título:'', mensajeFormateado.titulo)
      console.log(''🔍 [NombrePagina] Descripción:'', mensajeFormateado.descripcion)
      
      toast.error(mensajeFormateado.titulo, {
        description: mensajeFormateado.descripcion,
        duration: 6000  // 6 segundos para que el usuario pueda leer el mensaje completo
      })
    } else {
      console.log(''⚠️ [NombrePagina] No se detectó error presupuestal específico, mostrando error genérico'')
      toast.error(''Error en la operación'', {
        description: ''Verifique los datos e intente nuevamente''
      })
    }
    
    console.error(''Error:'', error)
  }
}
```

## 📝 Ejemplos de Implementación

### Ejemplo 1: CDP (Certificados de Disponibilidad Presupuestal)

**Archivo:** `frontend/src/modules/presupuestal/cdp/pages/CrearCDPPage.tsx`

```typescript
import { analizarErrorPresupuestal, formatearMensajeError } from ''../../shared/utils''
import { toast } from ''sonner''

const handleSubmit = async (data: CDPFormData) => {
  try {
    await crearCDPMutation.mutateAsync(data)
    toast.success(''CDP creado exitosamente'')
  } catch (error) {
    const errorPresupuestal = analizarErrorPresupuestal(error)
    
    if (errorPresupuestal) {
      const mensajeFormateado = formatearMensajeError(errorPresupuestal)
      toast.error(mensajeFormateado.titulo, {
        description: mensajeFormateado.descripcion,
        duration: 6000
      })
    } else {
      toast.error(''Error al crear CDP'')
    }
  }
}
```

### Ejemplo 2: RP (Registros Presupuestales)

**Archivo:** `frontend/src/modules/presupuestal/registros/pages/CrearRPPage.tsx`

```typescript
import { analizarErrorPresupuestal, formatearMensajeError } from ''../../shared/utils''
import { toast } from ''sonner''

const handleSubmit = async (data: RPFormData) => {
  try {
    await crearRPMutation.mutateAsync(data)
    toast.success(''RP creado exitosamente'')
  } catch (error) {
    const errorPresupuestal = analizarErrorPresupuestal(error)
    
    if (errorPresupuestal) {
      const mensajeFormateado = formatearMensajeError(errorPresupuestal)
      toast.error(mensajeFormateado.titulo, {
        description: mensajeFormateado.descripcion,
        duration: 6000
      })
    } else {
      toast.error(''Error al crear RP'')
    }
  }
}
```

## 🎨 Mensajes de Error por Tipo

### PRESUPUESTO_NO_APROBADO
- **Título:** "Presupuesto no aprobado"
- **Descripción:** "Debe aprobar el presupuesto de {TIPO_PRESUPUESTO} de la vigencia {VIGENCIA} antes de continuar"
- **Acción requerida:** Usuario debe ir a la sección de aprobaciones y aprobar el presupuesto

### SALDO_INSUFICIENTE
- **Título:** "Saldo insuficiente"
- **Descripción:** "No hay saldo suficiente disponible para esta operación. Verifique el presupuesto disponible"
- **Acción requerida:** Usuario debe ajustar el valor o verificar presupuesto disponible

### VIGENCIA_INVALIDA
- **Título:** "Vigencia inválida"
- **Descripción:** "La vigencia especificada no es válida. Verifique e intente nuevamente"
- **Acción requerida:** Usuario debe corregir la vigencia

## 🔍 Debugging y Logging

El sistema incluye logging extensivo para facilitar el debugging:

- **🔍** Indica inicio de análisis o verificación
- **✅** Indica detección exitosa de error presupuestal
- **📋** Indica resultado de análisis
- **📝** Indica formateo de mensaje
- **⚠️** Indica advertencia o caso no manejado
- **❌** Indica error o fallo

### Verificar logs en la consola del navegador:

1. Abrir DevTools (F12)
2. Ir a la pestaña Console
3. Buscar los logs con emojis para seguir el flujo de ejecución

## 🧪 Testing

### Cómo probar el manejo de errores:

1. **Presupuesto no aprobado:**
   - Intentar crear CDP/RP sin aprobar primero el presupuesto de la vigencia
   - Verificar que aparece el mensaje: "Debe aprobar el presupuesto..."

2. **Saldo insuficiente:**
   - Intentar crear un documento por un valor mayor al disponible
   - Verificar que aparece el mensaje: "No hay saldo suficiente..."

3. **Vigencia inválida:**
   - Intentar crear documento con vigencia incorrecta
   - Verificar que aparece el mensaje: "La vigencia especificada no es válida..."

## 🔄 Mantenimiento

### Agregar un nuevo tipo de error:

1. **Actualizar el tipo en `presupuestoErrorHandler.ts`:**
```typescript
export type TipoErrorPresupuestal = 
  | ''PRESUPUESTO_NO_APROBADO''
  | ''SALDO_INSUFICIENTE''
  | ''VIGENCIA_INVALIDA''
  | ''NUEVO_TIPO_ERROR''  // ← Agregar aquí
```

2. **Agregar detección en `analizarErrorPresupuestal`:**
```typescript
// Detectar [NUEVO_TIPO_ERROR]
if (mensajeError.includes(''palabra clave del backend'')) {
  return {
    tipo: ''NUEVO_TIPO_ERROR'',
    mensaje: mensajeError,
    detalle: response?.data?.detalle
  }
}
```

3. **Agregar formato en `formatearMensajeError`:**
```typescript
case ''NUEVO_TIPO_ERROR'':
  return {
    titulo: ''Título descriptivo'',
    descripcion: ''Descripción clara de qué hacer''
  }
```

## 📚 Recursos Adicionales

- [Documentación de Sonner (toast)](https://sonner.emilkowal.ski/)
- [Axios Error Handling](https://axios-http.com/docs/handling_errors)
- [React Query Error Handling](https://tanstack.com/query/latest/docs/react/guides/query-functions#handling-and-throwing-errors)

## ✅ Checklist de Implementación

Al implementar el manejo de errores en un nuevo módulo, verificar:

- [ ] Importar `analizarErrorPresupuestal` y `formatearMensajeError`
- [ ] Importar `toast` de `sonner`
- [ ] Implementar try-catch en función de submit
- [ ] Llamar a `analizarErrorPresupuestal` en el catch
- [ ] Verificar si hay error presupuestal
- [ ] Formatear mensaje con `formatearMensajeError`
- [ ] Mostrar toast con duration 6000ms
- [ ] Incluir logging para debugging
- [ ] Probar los 3 tipos de errores presupuestales
- [ ] Verificar que los mensajes son claros para el usuario

## 🐛 Problemas Comunes

### El toast no aparece
- **Causa:** Toast provider no configurado en el componente padre
- **Solución:** Verificar que `<Toaster />` esté en el layout principal

### Los mensajes no se formatean correctamente
- **Causa:** Error no es instancia de AxiosError
- **Solución:** Verificar que el servicio usa Axios y retorna AxiosError

### Los logs no aparecen
- **Causa:** Console filtrado en DevTools
- **Solución:** Verificar filtros en la consola del navegador

## 📞 Soporte

Si encuentras problemas al implementar el sistema de manejo de errores:

1. Revisar esta guía completa
2. Verificar los ejemplos de CDP y RP ya implementados
3. Revisar los logs en la consola del navegador
4. Consultar con el equipo de desarrollo

---

**Última actualización:** Diciembre 14, 2025
**Versión:** 1.0.0
**Módulos implementados:** CDP, RP
**Próximos módulos:** Obligaciones, Órdenes de Pago
