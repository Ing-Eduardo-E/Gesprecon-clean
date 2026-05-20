# Módulo de Catálogos - SuperAdmin y Empresas

## 📋 Descripción General

Este módulo gestiona los catálogos presupuestales y contables del sistema GESPRECON.

**IMPORTANTE**: Este módulo tiene DOS contextos de uso completamente separados:

### 🔴 **Contexto 1: SuperAdmin** (Gestión de Catálogos Maestros del Estado)
- **Usuario**: Solo SuperAdministrador
- **Función**: Crear y mantener los catálogos maestros oficiales del Estado
- **Alcance**: 
  - 4 catálogos presupuestales (CCPET/EICE Ingresos/Gastos)
  - 2 catálogos contables CGN (Públicas/EICE)
- **Operaciones**: CRUD completo, importación CSV, gestión de estado
- **Página**: `GestionCatalogosMaestros.tsx`

### � **Contexto 2: Empresas** (Selección y Homologación)

- **Usuario**: Administradores de empresa
- **Función**: Seleccionar rubros de los catálogos maestros y homologarlos
- **Alcance**: Solo los catálogos que la empresa necesita
- **Operaciones**: Selección, homologación automática, corrección manual
- **Página**: `GestionCatalogos.tsx` (futuro módulo separado)

---

## 🗂️ Estructura Actual del Módulo

### ✅ Archivos SuperAdmin (Activos)

```
catalogos/
├── pages/
│   └── GestionCatalogosMaestros.tsx ✅ Página principal SuperAdmin
│
├── components/
│   ├── CatalogosMaestrosTable.tsx ✅ Tabla de catálogos maestros
│   ├── EstadisticasCatalogoMaestro.tsx ✅ Stats catálogos maestros
│   ├── CrearEditarRubroModal.tsx ✅ Modal crear/editar rubros presupuestales
│   └── ImportarCatalogosModal.tsx ✅ Modal importar CSV
│
├── services/
│   └── catalogosMaestrosService.ts ✅ API catálogos maestros
│
└── hooks/
    └── useCatalogosMaestros.ts ✅ React Query catálogos maestros
```

### 🔄 Archivos Empresas (Para Mover a Módulo Futuro)

```
catalogos/
├── pages/
│   └── GestionCatalogos.tsx 🔄 Mover a módulo empresas
│
├── components/
│   ├── CatalogoTable.tsx 🔄 Homologación empresas
│   ├── EstadisticasCard.tsx 🔄 Stats homologación empresas
│   ├── HomologacionModal.tsx 🔄 Homologación automática
│   ├── CorreccionModal.tsx 🔄 Corrección manual
│   └── OpcionesHomologacion.tsx 🔄 Opciones homologación
│
├── services/
│   ├── catalogosService.ts 🔄 API homologación
│   └── homologacionesService.ts 🔄 Servicio homologación
│
└── hooks/
    ├── useCatalogos.ts 🔄 Hook catálogos con homologación
    └── useHomologacion.ts 🔄 Hook homologación
```

### ⏳ Archivos Faltantes (Por Implementar)

```
catalogos/
├── components/
│   └── CrearEditarCuentaModal.tsx ⏳ Modal para catálogos contables CGN
│
├── services/
│   └── catalogosMaestrosContablesService.ts ⏳ API catálogos contables
│
└── hooks/
    └── useCatalogosMaestrosContables.ts ⏳ Hook catálogos contables
```

---

## ✅ Implementación Completada (SuperAdmin)

### Backend:
- ✅ Use Case con 3 modos de importación (REEMPLAZAR, AGREGAR, AGREGAR_NUEVOS)
- ✅ Endpoint descargar plantilla CSV con UTF-8 BOM
- ✅ ViewSet SuperAdmin completo
- ✅ Validaciones jerárquicas y seguridad
- ✅ Soft delete con validación de dependencias

### Frontend:
- ✅ Página GestionCatalogosMaestros.tsx funcional
- ✅ Servicio TypeScript con cliente API tipado
- ✅ Hooks React Query para estado y mutaciones
- ✅ 4 componentes principales creados
- ✅ Diseño GESPRECON aplicado
- ✅ Validaciones en tiempo real

---

## 🚀 Cómo Usar (SuperAdmin)

1. **Acceder** al módulo desde el menú SuperAdmin
2. **Seleccionar** tipo de catálogo:
   - CCPET Ingresos
   - CCPET Gastos
   - EICE Ingresos
   - EICE Gastos
   - CGN Entidades Públicas (próximamente)
   - CGN EICE (próximamente)
3. **Ver** estadísticas en tiempo real del catálogo
4. **Descargar** plantilla CSV con formato correcto
5. **Importar** rubros masivamente con 3 modos:
   - **REEMPLAZAR**: Desactiva todos + agrega nuevos
   - **AGREGAR**: Actualiza existentes + agrega nuevos
   - **AGREGAR_NUEVOS**: Solo importa los que NO existen (comparación inteligente)
6. **Crear** rubros individuales con el botón "Nuevo Rubro"
7. **Editar** rubros existentes (botón ✏️ en tabla)
8. **Eliminar** rubros con validación de jerarquía (botón 🗑️)
9. **Filtrar** por búsqueda, nivel, tipo
10. **Paginar** resultados (50 por página)

---

## 📝 Formatos CSV

### Catálogos Presupuestales

```csv
codigo_completo,nombre_cuenta,nivel,tipo
1,INGRESOS,1,A
1.1,INGRESOS CORRIENTES,2,A
1.1.1,INGRESOS TRIBUTARIOS,3,C
1.1.1.1,IMPUESTOS DIRECTOS,4,C
```

**Campos**:
- `codigo_completo`: Código jerárquico (ej: 1.1.1.1)
- `nombre_cuenta`: Nombre del rubro
- `nivel`: Nivel jerárquico (auto-calculado según partes del código)
- `tipo`: `A` = Auxiliar, `C` = Cuenta Final

### Catálogos Contables CGN (Próximamente)

```csv
codigo,nombre,nivel,clase,naturaleza,activa
1,ACTIVO,1,1,DEBITO,true
1.1,ACTIVO CORRIENTE,2,1,DEBITO,true
1.1.1,EFECTIVO Y EQUIVALENTES,3,1,DEBITO,true
```

**Campos**:
- `codigo`: Código contable
- `nombre`: Nombre de la cuenta
- `nivel`: Nivel jerárquico
- `clase`: Clase contable (1-9)
- `naturaleza`: DEBITO o CREDITO
- `activa`: Estado de la cuenta

---

## 🔍 Lógica de Importación

### Modo AGREGAR_NUEVOS (Comparación Inteligente)

```python
# Backend optimizado con set()
codigos_existentes = set(
    model.objects.values_list('codigo_completo', flat=True)
)

resultados = {
    'agregados': [],
    'omitidos': [],
    'errores': []
}

for rubro in csv_data:
    if rubro.codigo in codigos_existentes:
        # Ya existe, no importar
        resultados['omitidos'].append(rubro)
    else:
        # Nuevo, importar
        try:
            crear_rubro(rubro)
            resultados['agregados'].append(rubro)
        except ValidationError as e:
            resultados['errores'].append({
                'fila': rubro.fila,
                'error': str(e)
            })
```

---

## ✅ Validaciones

### Catálogos Presupuestales:
1. ✅ Código no vacío
2. ✅ Nivel coherente con estructura (1.2.3 = nivel 3)
3. ✅ Tipo válido (A o C)
4. ✅ Código padre existe (si nivel > 1)
5. ✅ Sin duplicados
6. ✅ Máximo 10MB para CSV

### Catálogos Contables:
1. ✅ Código no vacío
2. ✅ Clase válida (1-9)
3. ✅ Naturaleza válida (DEBITO/CREDITO)
4. ✅ Estado válido (true/false)

---

## 🔒 Seguridad

- ✅ Solo usuarios `is_staff=True` (SuperAdmin)
- ✅ Verificación en cada endpoint
- ✅ Operaciones atómicas (`transaction.atomic`)
- ✅ Soft delete (nunca eliminación física)
- ✅ Validación de jerarquía antes de eliminar

---

## 📌 Notas Importantes

### Diferencias Clave entre Catálogos:

| Aspecto | Presupuestales | Contables |
|---------|----------------|-----------|
| **Estado** | ❌ No tienen (siempre activos) | ✅ Sí (activo/inactivo) |
| **Origen** | Maestros del Estado | Plan CGN oficial |
| **Modificación** | Solo SuperAdmin | Solo SuperAdmin |
| **Empresas** | Seleccionan y homologan | Usan para homologación |

### Flujo de Uso:

1. **SuperAdmin** crea/actualiza catálogos maestros
2. **Empresas** seleccionan rubros que necesitan
3. **Empresas** homologan sus rubros con cuentas contables
4. **Sistema** usa homologación para registros contables automáticos

---

## 🔮 Próximos Pasos

### Inmediatos:
1. ✅ Implementar CrearEditarCuentaModal.tsx
2. ✅ Agregar soporte para catálogos contables CGN
3. ✅ Integrar selector de tipo de catálogo (presupuestal/contable)

### Futuros:
1. Separar módulo de homologación de empresas
2. Crear vista específica para selección de rubros
3. Implementar workflow de aprobación de homologaciones
4. Dashboard de cobertura de homologación por empresa

---

## 🎯 Endpoints API

### SuperAdmin - Catálogos Presupuestales:
```
GET    /api/presupuestal/superadmin/catalogos-maestros/
POST   /api/presupuestal/superadmin/catalogos-maestros/
PUT    /api/presupuestal/superadmin/catalogos-maestros/{id}/
DELETE /api/presupuestal/superadmin/catalogos-maestros/{id}/
GET    /api/presupuestal/superadmin/catalogos-maestros/estadisticas/
GET    /api/presupuestal/superadmin/catalogos-maestros/plantilla-csv/
POST   /api/presupuestal/superadmin/catalogos-maestros/importar/
```

### SuperAdmin - Catálogos Contables (Próximamente):
```
GET    /api/presupuestal/superadmin/catalogos-contables/
POST   /api/presupuestal/superadmin/catalogos-contables/
PUT    /api/presupuestal/superadmin/catalogos-contables/{id}/
DELETE /api/presupuestal/superadmin/catalogos-contables/{id}/
```

---

Ver documentación completa del sistema en `/docs`.

````
