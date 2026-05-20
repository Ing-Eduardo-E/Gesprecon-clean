# Solución: Problemas con Beneficiario en RPs

## 📋 Resumen de Problemas Solucionados

### 1. Botón "Guardar Cambios" Deshabilitado en Edición de RP
✅ **SOLUCIONADO** - El schema de validación era muy estricto con el `beneficiario_id`

### 2. Beneficiario No Aparece en Formulario de Edición
✅ **SOLUCIONADO** - El componente no pre-cargaba el beneficiario existente del RP

### 3. Importación Excel - Beneficiario No Se Carga
⚠️ **REQUIERE VERIFICACIÓN** - El código de importación SÍ busca el beneficiario

---

## 🔍 Problema 1: Botón Deshabilitado

### Causa
El schema de Zod requería `beneficiario_id >= 1`, pero cuando un RP no tenía beneficiario, el valor era `0`, haciendo que `isValid` siempre fuera `false`.

### Solución Implementada
```typescript
// EditarRPForm.tsx:68
// Antes:
beneficiario_id: z.number().min(1, 'Debe seleccionar un beneficiario')

// Después:
beneficiario_id: z.number().min(0).optional()
```

**Validación manual** en el submit (línea 209-216):
```typescript
if (!data.beneficiario_id || data.beneficiario_id <= 0) {
  toast.error('Beneficiario requerido', {
    description: 'Debe seleccionar un beneficiario válido...'
  })
  return
}
```

**Feedback visual mejorado** (líneas 836-878):
- Muestra exactamente por qué el botón está deshabilitado
- Lista todos los errores de validación
- Indica problemas con rubros presupuestales

---

## 🔍 Problema 2: Beneficiario No Aparece al Editar

### Causa
El componente `BeneficiarySelectionSection` no recibía ni mostraba el beneficiario actual del RP.

### Solución Implementada

#### 1. **EditarRPForm.tsx** - Pasar beneficiario inicial
```typescript
// Línea 103: Crear referencia al beneficiario del RP
const beneficiarioInicial = React.useMemo(() => rp.beneficiario, [rp.beneficiario])

// Líneas 508-514: Pasar al componente
<BeneficiarySelectionSection
  control={control as any}
  watch={watch as any}
  setValue={setValue as any}
  errors={errors as any}
  initialBeneficiario={beneficiarioInicial}  // ← NUEVO
/>
```

#### 2. **BeneficiarySelectionSection.tsx** - Recibir y mostrar beneficiario

**Nueva prop** (línea 23):
```typescript
interface BeneficiarySelectionSectionProps {
  control: Control<CrearRPData>
  watch: UseFormWatch<CrearRPData>
  setValue?: UseFormSetValue<CrearRPData>
  errors?: FieldErrors<CrearRPData>
  initialBeneficiario?: Beneficiario | null  // ← NUEVO
}
```

**Inicializar campo de búsqueda** (líneas 45-52):
```typescript
const [busquedaBeneficiario, setBusquedaBeneficiario] = useState(() => {
  if (initialBeneficiario) {
    const nombre = obtenerNombreCompletoHelper(initialBeneficiario)
    const documento = initialBeneficiario.numero_identificacion || ''
    return `${nombre} - ${documento}`
  }
  return ''
})
```

**Establecer ID en formulario** (líneas 64-68):
```typescript
useEffect(() => {
  if (initialBeneficiario && setValue && !beneficiarioSeleccionadoId) {
    setValue('beneficiario_id', initialBeneficiario.id, { shouldValidate: true })
  }
}, [initialBeneficiario, setValue, beneficiarioSeleccionadoId])
```

**Priorizar beneficiario inicial** (líneas 85-95):
```typescript
const beneficiarioSeleccionado = useMemo(() => {
  if (!beneficiarioSeleccionadoId) return null

  // Si hay un beneficiario inicial y coincide con el ID seleccionado, usarlo
  if (initialBeneficiario && initialBeneficiario.id === Number(beneficiarioSeleccionadoId)) {
    return initialBeneficiario
  }

  // Buscar en la lista de beneficiarios cargados
  return beneficiarios.find((b: Beneficiario) => b.id === Number(beneficiarioSeleccionadoId)) || null
}, [beneficiarios, beneficiarioSeleccionadoId, initialBeneficiario])
```

---

## 🔍 Problema 3: Importación Excel - Beneficiario

### Estado Actual
El código de importación en el backend **SÍ está buscando correctamente** el beneficiario:

```python
# backend/apps/presupuestal/presentation/api/rp/views.py:1117-1122
beneficiario_id = str(datos['beneficiario_identificacion']).strip()
beneficiario = Beneficiario.objects.get(
    empresa=user_empresa,
    numero_identificacion=beneficiario_id
)
```

### Columna en Excel
La columna debe llamarse: **`beneficiario_identificacion`**

### Posibles Causas del Problema

#### ✅ **Verificar antes de reportar error:**

1. **Beneficiario no existe en la base de datos**
   ```sql
   -- Verificar si el beneficiario existe
   SELECT id, numero_identificacion,
          COALESCE(razon_social, nombre_completo) as nombre,
          estado
   FROM beneficiarios_beneficiario
   WHERE empresa_id = <id_empresa>
     AND numero_identificacion = '<numero_del_excel>';
   ```

2. **Beneficiario está INACTIVO**
   ```python
   # El código valida (línea 1123):
   if beneficiario.estado != 'ACTIVO':
       error_msg = f'El beneficiario {beneficiario_id} no está activo'
   ```

   **Solución:** Activar el beneficiario antes de importar
   ```sql
   UPDATE beneficiarios_beneficiario
   SET estado = 'ACTIVO'
   WHERE numero_identificacion = '<numero>'
     AND empresa_id = <id_empresa>;
   ```

3. **Número de identificación no coincide exactamente**
   - Espacios en blanco al inicio/final
   - Guiones o puntos diferentes (`1.234.567-8` vs `12345678`)
   - Letras en mayúscula/minúscula (NIT123 vs nit123)

   **Verificar formato:**
   ```sql
   -- Ver todos los beneficiarios y sus documentos
   SELECT id, numero_identificacion, tipo_identificacion,
          COALESCE(razon_social, nombre_completo) as nombre
   FROM beneficiarios_beneficiario
   WHERE empresa_id = <id_empresa>
   ORDER BY numero_identificacion;
   ```

4. **Empresa diferente**
   El beneficiario debe pertenecer a la misma empresa del usuario que importa.

### 🔧 Solución Paso a Paso

#### Paso 1: Descargar la plantilla Excel
```bash
# En el frontend, clic en "Descargar Plantilla"
# O hacer una petición GET:
GET /api/v1/registros-presupuestales/descargar_plantilla/?vigencia_fiscal=2025
```

#### Paso 2: Revisar columnas requeridas
La plantilla incluye estas columnas:
```
cdp_numero | beneficiario_identificacion | tipo_pago | fuente_financiacion | objeto_contrato | valor_contrato | [campos contractuales si aplica]
```

#### Paso 3: Verificar que los beneficiarios existan
```python
# Script de verificación (ejecutar en Django shell)
from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

empresa = Empresa.objects.get(id=<id_empresa>)

# Lista de documentos del Excel
documentos_excel = [
    '12345678',
    '87654321',
    # ... agregar todos los del Excel
]

for doc in documentos_excel:
    try:
        ben = Beneficiario.objects.get(
            empresa=empresa,
            numero_identificacion=doc
        )
        print(f"✅ {doc}: {ben.nombre_completo or ben.razon_social} - Estado: {ben.estado}")
    except Beneficiario.DoesNotExist:
        print(f"❌ {doc}: NO EXISTE en la base de datos")
```

#### Paso 4: Crear beneficiarios faltantes
Si faltan beneficiarios, crearlos primero:
```python
# Opción 1: Importar beneficiarios desde Excel
POST /api/v1/beneficiarios/importar_excel/
Body: { file: beneficiarios.xlsx }

# Opción 2: Crear manualmente
POST /api/v1/beneficiarios/
Body: {
  "tipo_identificacion": "CC",
  "numero_identificacion": "12345678",
  "nombre_completo": "Juan Pérez",  # Para personas naturales
  # O
  "razon_social": "Empresa XYZ SAS",  # Para personas jurídicas
  "tipo_beneficiario": "PROVEEDOR",
  "estado": "ACTIVO"
}
```

#### Paso 5: Verificar datos del Excel
Antes de importar, revisar:
- ✅ Columna `beneficiario_identificacion` tiene valores
- ✅ Los números coinciden EXACTAMENTE con la base de datos
- ✅ No hay espacios en blanco extras
- ✅ El formato es consistente (con o sin guiones, puntos, etc.)

#### Paso 6: Importar con logs detallados
La importación retorna información detallada:
```json
{
  "total": 10,
  "exitosos": 8,
  "errores": 2,
  "omitidos": 0,
  "detalles": [
    {
      "fila": 5,
      "estado": "error",
      "mensaje": "Beneficiario con número de identificación '12345678' no encontrado",
      "numero_rp": null
    },
    {
      "fila": 7,
      "estado": "error",
      "mensaje": "El beneficiario 87654321 no está activo",
      "numero_rp": null
    },
    ...
  ]
}
```

### 📝 Ejemplo de Fila Correcta en Excel

| cdp_numero | beneficiario_identificacion | tipo_pago | fuente_financiacion | objeto_contrato | valor_contrato | tipo_contrato | modalidad_seleccion | numero_contrato | fecha_inicio_contrato | fecha_fin_contrato |
|------------|----------------------------|-----------|---------------------|-----------------|----------------|---------------|--------------------|-----------------|-----------------------|--------------------|
| CDP-2025-001 | 12345678 | C1 | FF1 | Prestación de servicios de aseo | 5000000 | PRESTACION_SERVICIOS | CONTRATACION_DIRECTA | CT-2025-001 | 2025-01-15 | 2025-12-31 |

**IMPORTANTE:** El número `12345678` debe existir exactamente así en la tabla de beneficiarios.

---

## ✅ Resultado Final

### Edición de RP
1. ✅ El botón "Guardar Cambios" se habilita correctamente
2. ✅ El beneficiario del RP aparece pre-seleccionado
3. ✅ Se puede cambiar el beneficiario si es necesario
4. ✅ Muestra mensajes claros cuando hay errores de validación

### Importación Excel
1. ✅ El código busca correctamente por `numero_identificacion`
2. ⚠️ **Debe verificar:**
   - Los beneficiarios existen en la BD
   - Los beneficiarios están ACTIVOS
   - Los números coinciden exactamente (sin espacios, mismo formato)
   - Pertenecen a la misma empresa

---

## 🧪 Pruebas Recomendadas

### Test 1: Editar RP con Beneficiario
```
1. Ir a lista de RPs
2. Seleccionar un RP con beneficiario asignado
3. Clic en "Editar"
4. Verificar:
   - ✅ Campo de búsqueda muestra: "Nombre Beneficiario - Documento"
   - ✅ Card azul muestra la información del beneficiario
   - ✅ Botón "Guardar Cambios" está HABILITADO
5. Modificar algún campo (ej: observaciones)
6. Clic en "Guardar Cambios"
7. Verificar que se guardó correctamente
```

### Test 2: Editar RP sin Beneficiario
```
1. Ir a lista de RPs
2. Seleccionar un RP SIN beneficiario (si existe)
3. Clic en "Editar"
4. Verificar:
   - ⚠️ Campo de búsqueda está vacío
   - ⚠️ Botón "Guardar Cambios" está DESHABILITADO
   - ⚠️ Mensaje: "Beneficiario requerido: Debe seleccionar un beneficiario válido"
5. Buscar y seleccionar un beneficiario
6. Verificar que el botón se habilita
7. Guardar cambios
```

### Test 3: Importar RPs desde Excel
```
1. Descargar plantilla de importación
2. Llenar con datos de prueba
3. ANTES de importar, verificar en BD:
   ```sql
   SELECT numero_identificacion, nombre_completo, razon_social, estado
   FROM beneficiarios_beneficiario
   WHERE numero_identificacion IN ('doc1', 'doc2', ...);
   ```
4. Importar el archivo
5. Revisar los detalles de importación
6. Si hay errores con beneficiarios:
   - Verificar que existen en la BD
   - Verificar que están ACTIVOS
   - Corregir el Excel y volver a importar
```

---

## 📞 Soporte Adicional

Si después de seguir estos pasos el problema persiste:

1. **Exportar logs detallados:**
   - Captura de pantalla del error de importación
   - Fila del Excel que está fallando
   - Resultado de la query SQL verificando el beneficiario

2. **Información del entorno:**
   - Versión del frontend (revisar package.json)
   - Versión del backend (revisar requirements.txt)
   - Navegador y versión

3. **Datos de prueba:**
   - Archivo Excel de prueba (con datos de ejemplo, sin información sensible)
   - IDs de RPs problemáticos
   - Números de identificación de beneficiarios que fallan
