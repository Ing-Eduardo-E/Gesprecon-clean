# 🎯 Ubicación del Botón "Nuevo Rubro" en el SuperAdmin

## 📍 **Localización en la Interfaz**

El botón **"Nuevo Rubro"** está ubicado en la página `GestionCatalogosMaestros.tsx`:

```
┌─────────────────────────────────────────────────────────────────┐
│  🛡️ Gestión de Catálogos Maestros                        [X]   │
│  Administración de catálogos presupuestales del Estado           │
├─────────────────────────────────────────────────────────────────┤
│  ℹ️ Módulo SuperAdministrador                                    │
│  Gestiona los catálogos maestros presupuestales del Estado...   │
├─────────────────────────────────────────────────────────────────┤
│  📊 Seleccionar Catálogo                                         │
│  ┌────────────────────────┬──────────────────────────────────┐  │
│  │ Tipo de Catálogo       │ Acciones                         │  │
│  │ [CCPET Ingresos ▼]     │ [📥 Plantilla CSV]              │  │
│  │                        │ [📤 Importar CSV]               │  │
│  │                        │ [➕ Nuevo Rubro] ← AQUÍ ESTÁ    │  │
│  └────────────────────────┴──────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 💻 **Implementación del Botón**

### Ubicación en el Código:
**Archivo**: `frontend/src/modules/presupuestal/catalogos/pages/GestionCatalogosMaestros.tsx`  
**Líneas**: 241-248

```tsx
<Button
  onClick={handleCrearNuevo}
  size="sm"
  className="flex-1 bg-gradient-to-r from-purple-500 to-purple-600 hover:from-purple-600 hover:to-purple-700"
>
  <Plus className="w-4 h-4 mr-2" />
  Nuevo Rubro
</Button>
```

---

## 🔄 **Flujo de Apertura del Modal**

### 1. **Usuario hace clic** en el botón "Nuevo Rubro"

### 2. **Se ejecuta el handler**:
```tsx
// Línea 92 en GestionCatalogosMaestros.tsx
const handleCrearNuevo = () => {
  setModalCrearEditar({ isOpen: true })
  // NO pasa `rubro`, por lo tanto es MODO CREACIÓN
}
```

### 3. **Se abre el modal** `CrearEditarRubroModal`:
```tsx
// Línea 285-291
<CrearEditarRubroModal
  isOpen={modalCrearEditar.isOpen}
  onClose={() => setModalCrearEditar({ isOpen: false })}
  tipoCatalogo={tipoCatalogoSeleccionado}
  rubro={modalCrearEditar.rubro} // ← undefined en modo creación
/>
```

### 4. **El modal detecta modo creación**:
```tsx
// En CrearEditarRubroModal.tsx línea 50
const esEdicion = !!rubro  // false porque rubro es undefined
```

### 5. **Formulario se configura para creación**:
```tsx
// useEffect línea 83-90
if (isOpen && !rubro) {
  // Limpiar formulario en modo creación
  reset({
    codigo_completo: '',
    nombre_cuenta: '',
    nivel: 1,
    tipo: 'A',
  })
}
```

---

## ✅ **Campos Disponibles en Modo Creación**

| Campo | Estado | Comportamiento |
|-------|---------|---------------|
| **Código Presupuestal** | ✏️ EDITABLE | Usuario escribe código (ej: `1.2.3.4`) |
| **Nombre del Rubro** | ✏️ EDITABLE | Descripción del rubro |
| **Nivel Jerárquico** | 🔒 AUTO | Se calcula según puntos en código |
| **Tipo de Cuenta** | ✏️ EDITABLE | `A` = Auxiliar, `C` = Cuenta Final |

---

## 🎨 **Diseño Visual del Botón**

```tsx
// Características visuales:
- Color: Gradiente morado (from-purple-500 to-purple-600)
- Hover: Gradiente más oscuro (from-purple-600 to-purple-700)
- Icono: Plus (➕) a la izquierda
- Tamaño: Small (sm)
- Ancho: flex-1 (ocupa 1/3 del espacio junto a otros 2 botones)
```

---

## 🔍 **Otros Botones en el Mismo Grupo**

El botón "Nuevo Rubro" está agrupado con otros dos botones de acción:

```tsx
<div className="flex items-end gap-2">
  {/* 1. Descargar Plantilla CSV */}
  <Button onClick={handleDescargarPlantilla} variant="outline">
    <Download className="w-4 h-4 mr-2" />
    Plantilla CSV
  </Button>
  
  {/* 2. Importar CSV */}
  <Button onClick={handleImportar} variant="outline">
    <Upload className="w-4 h-4 mr-2" />
    Importar CSV
  </Button>
  
  {/* 3. Crear Nuevo Rubro */}
  <Button onClick={handleCrearNuevo} className="bg-gradient...">
    <Plus className="w-4 h-4 mr-2" />
    Nuevo Rubro
  </Button>
</div>
```

---

## 📸 **Vista Completa de la Sección de Acciones**

```
┌────────────────────────────────────────────────────────────┐
│  Tipo de Catálogo                                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ CCPET - Clasificación de Ingresos              [▼]  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │ 📥 Plantilla │  │ 📤 Importar  │  │ ➕ Nuevo Rubro  │ │
│  │    CSV       │  │    CSV       │  │                  │ │
│  └──────────────┘  └──────────────┘  └──────────────────┘ │
│   (outline)         (outline)          (purple gradient)  │
└────────────────────────────────────────────────────────────┘
```

---

## ✅ **Confirmación de Funcionalidad**

**Estado**: ✅ **IMPLEMENTADO Y OPERATIVO**

- [x] Botón "Nuevo Rubro" visible en la interfaz
- [x] Handler `handleCrearNuevo` configurado
- [x] Modal `CrearEditarRubroModal` se abre correctamente
- [x] Modo creación detectado automáticamente
- [x] Formulario limpio con valores por defecto
- [x] Todos los campos configurados para creación

---

## 🎯 **Conclusión**

**SÍ existe una acción para ver el formulario de creación**: el botón **"Nuevo Rubro"** ubicado en la sección de acciones junto a "Plantilla CSV" e "Importar CSV".

Al hacer clic en este botón:
1. Se abre el modal `CrearEditarRubroModal`
2. En modo CREACIÓN (sin datos previos)
3. Con todos los campos editables (excepto nivel que es auto-calculado)
4. Listo para crear un nuevo rubro presupuestal

