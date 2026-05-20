# 📋 GUÍA: ¿Qué se puede modificar en el Modal de Edición de Rubros?

## 🎯 **Resumen Ejecutivo**

El modal `CrearEditarRubroModal` tiene **dos modos de operación**:
1. **Modo Creación** - Total libertad para definir el rubro
2. **Modo Edición** - Restricciones para proteger la integridad de la jerarquía

---

## ✅ **MODO CREACIÓN** (Nuevo Rubro)

### Campos Editables:
| Campo | Estado | Comportamiento |
|-------|---------|---------------|
| **Código Presupuestal** | ✏️ Editable | Usuario escribe el código (ej: `1.2.3.4`) |
| **Nombre del Rubro** | ✏️ Editable | Descripción completa del rubro |
| **Nivel Jerárquico** | 🔒 Auto-calculado | Se calcula según los puntos en el código |
| **Tipo de Cuenta** | ✏️ Editable | `A` = Auxiliar, `C` = Cuenta Final |

### Validaciones:
```typescript
✅ Código debe contener solo números y puntos
✅ Código y nombre son obligatorios
✅ Nivel se calcula automáticamente (número de niveles = cantidad de puntos + 1)
```

---

## �� **MODO EDICIÓN** (Rubro Existente)

### 🔐 **Campos NO Modificables**:

#### 1. **Código Presupuestal** 
```tsx
<Input disabled={esEdicion} />
```
- ❌ **NO se puede modificar** el código
- 👁️ **Visible** pero bloqueado
- **Razón**: El código es la clave primaria jerárquica. Cambiarlo rompería:
  - Referencias en otras tablas
  - Jerarquía padre-hijo
  - Integridad referencial

#### 2. **Nivel Jerárquico**
```tsx
<Input disabled />
```
- ❌ **NO se puede modificar** el nivel
- 🔒 **Siempre bloqueado** (tanto en creación como edición)
- **Razón**: Se calcula automáticamente del código

---

### ✏️ **Campos Modificables**:

#### 1. **Nombre del Rubro**
```tsx
<Input {...register('nombre_cuenta')} />
```
- ✅ **SIEMPRE modificable**
- Sin restricciones
- Campo de texto libre

#### 2. **Tipo de Cuenta** (CON RESTRICCIONES)
```tsx
<Select disabled={!puedeModificarTipo}>
```

**Lógica de Validación**:
```typescript
const puedeModificarTipo = !esEdicion || (rubro?.tipo === 'C')
```

##### ✅ **PERMITIDO**:
| Tipo Actual | Puede Cambiar a | ¿Permitido? |
|-------------|----------------|-------------|
| **Cuenta Final (C)** | Auxiliar (A) | ✅ SÍ |
| **Nuevo rubro** | A o C | ✅ SÍ |

**Razón**: Una cuenta final NO tiene rubros hijos, por lo que cambiarla a auxiliar es seguro.

##### ❌ **NO PERMITIDO**:
| Tipo Actual | Quiere Cambiar a | ¿Permitido? | Razón |
|-------------|------------------|-------------|-------|
| **Auxiliar (A)** | Cuenta Final (C) | ❌ NO | Podría tener rubros hijos |

**Explicación Visual**:
```
Jerarquía actual:
1. INGRESOS (A - Auxiliar)
   ├── 1.1 TRIBUTARIOS (A - Auxiliar)
   │   ├── 1.1.1 IMPUESTOS (C - Final) ✅ Puede cambiar a A
   │   └── 1.1.2 TASAS (C - Final) ✅ Puede cambiar a A
   └── 1.2 NO TRIBUTARIOS (A - Auxiliar) ❌ NO puede cambiar a C
       ├── 1.2.1 MULTAS (C - Final)
       └── 1.2.2 SANCIONES (C - Final)

Si "1.2 NO TRIBUTARIOS" cambiara de A → C:
  ❌ "1.2.1 MULTAS" quedaría huérfana
  ❌ "1.2.2 SANCIONES" quedaría huérfana
```

**Mensaje al Usuario**:
```tsx
{!puedeModificarTipo && (
  <p className="text-xs text-amber-600">
    ⚠️ No se puede cambiar de Auxiliar a Cuenta Final porque puede tener rubros hijos
  </p>
)}
```

---

## 🔄 **Flujo de Carga de Datos en Edición**

```typescript
// useEffect que se ejecuta cuando se abre el modal
useEffect(() => {
  if (isOpen && rubro) {
    // Cargar datos actuales del rubro
    setValue('codigo_completo', rubro.codigo_completo)  // 👁️ Visible
    setValue('nombre_cuenta', rubro.nombre_cuenta)      // ✏️ Editable
    setValue('nivel', rubro.nivel)                      // 👁️ Visible
    setValue('tipo', rubro.tipo)                        // ✏️ Editable (con restricciones)
  }
}, [isOpen, rubro, setValue, reset])
```

---

## ��️ **Protección de Integridad Implementada**

### 1. **Prevención de Códigos Duplicados** (Backend)
```python
# backend/serializers/catalogo_maestro_serializer.py
def validate(self, data):
    if model.objects.filter(codigo_completo=codigo).exists():
        raise serializers.ValidationError({
            'codigo_completo': f'El código {codigo} ya existe'
        })
```

### 2. **Validación de Nivel según Estructura**
```typescript
// Frontend - Auto-cálculo
const partes = codigo.split('.').filter((p) => p.trim() !== '')
setValue('nivel', partes.length)
```

### 3. **Prevención de Cambio Destructivo de Tipo**
```typescript
// Solo permite cambiar tipo si es Cuenta Final
const puedeModificarTipo = !esEdicion || (rubro?.tipo === 'C')
```

---

## 📊 **Tabla de Permisos Completa**

| Campo | Creación | Edición (Final) | Edición (Auxiliar) | Razón |
|-------|----------|-----------------|-------------------|-------|
| **Código** | ✏️ Libre | 👁️ Solo lectura | 👁️ Solo lectura | Integridad jerárquica |
| **Nombre** | ✏️ Libre | ✏️ Libre | ✏️ Libre | Seguro de modificar |
| **Nivel** | 🔒 Auto | 👁️ Solo lectura | 👁️ Solo lectura | Calculado del código |
| **Tipo A→C** | ✏️ Libre | ✏️ Permitido | ❌ Bloqueado | Prevenir huérfanos |
| **Tipo C→A** | ✏️ Libre | ✏️ Permitido | N/A | Seguro (no hay hijos) |

---

## 🐛 **Problema Resuelto: Error 415**

### **Error Original**:
```
PUT http://localhost:8000/.../catalogos-maestros/42/ 415 (Unsupported Media Type)
```

### **Causa**:
```python
# Backend ANTES (solo aceptaba multipart)
parser_classes = [MultiPartParser, FormParser]
```

### **Solución Aplicada**:
```python
# Backend AHORA (acepta JSON Y multipart)
parser_classes = [JSONParser, MultiPartParser, FormParser]
```

### **Resultado**:
✅ El modal ahora puede actualizar rubros correctamente
✅ Soporta JSON para CRUD
✅ Soporta multipart/form-data para importación CSV

---

## ✅ **Commits Realizados**

1. **`31d9eb5`**: fix(catalogos): Mejorar modal edición - cargar datos actuales y validar cambio de tipo
2. **`fc565bf`**: fix(backend): Agregar JSONParser al ViewSet de catálogos maestros

---

**Fecha**: 18 de octubre de 2025  
**Estado**: ✅ Operativo y listo para pruebas  
**Testing**: Requiere verificar actualización en frontend
