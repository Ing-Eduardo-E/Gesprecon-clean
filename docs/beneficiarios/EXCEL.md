# Módulo Beneficiarios — Plantilla, Importación y Exportación Excel

> Servicios implementados en `apps/beneficiarios/domain/services/excel/`
> (`template.py`, `importer.py`, `exporter.py`).
> Endpoints: ver [`API.md §9-§11`](./API.md#9-plantilla-excel).

---

## 1. Estructura de la plantilla

El archivo `.xlsx` generado tiene **3 hojas**:

### Hoja 1 — `Beneficiarios`

Contiene los datos reales. Fila 1 = encabezados. Filas 2+ = datos.

#### Encabezados (17 columnas)

| # | Columna | Obligatorio | Notas |
|---|---------|-------------|-------|
| 1 | `tipo_beneficiario` | Sí | Lista desplegable |
| 2 | `tipo_persona` | Sí | `NATURAL` \| `JURIDICA` |
| 3 | `tipo_identificacion` | Sí | `CC`, `NIT`, `CE`, `PASAPORTE`, `TI` |
| 4 | `numero_identificacion` | Sí | Único por empresa. NIT con DV (`900123456-7`) |
| 5 | `primer_nombre` | Sí si NATURAL | |
| 6 | `segundo_nombre` | No | |
| 7 | `primer_apellido` | Sí si NATURAL | |
| 8 | `segundo_apellido` | No | |
| 9 | `razon_social` | Sí si JURIDICA o CONSORCIO | |
| 10 | `direccion` | Sí | Mínimo 10 caracteres |
| 11 | `ciudad` | No | |
| 12 | `departamento` | No | |
| 13 | `telefono` | No | Se normaliza (quita espacios y guiones) |
| 14 | `email` | No | Validación de formato si se envía |
| 15 | `cargo` | No | Recomendado para EMPLEADO |
| 16 | `clase_empleado` | Sí si EMPLEADO | Lista desplegable |
| 17 | `fecha_nacimiento` | No | `YYYY-MM-DD` o fecha Excel |

### Hoja 2 — `Instrucciones`

Texto explicativo con reglas de llenado, ejemplos y descripción de cada
columna. Es informativa: el importador la ignora.

### Hoja 3 — `Tipos_Validos`

Catálogo de valores aceptados para los campos con lista. Sirve como
fuente de las `DataValidation` de la hoja 1.

---

## 2. Codificación visual

La hoja 1 colorea encabezados según el contexto del campo:

| Color | Hex | Significado |
|-------|-----|-------------|
| Azul | `D9E1F2` | Campos de nómina (cargo, clase_empleado, fecha_nacimiento) |
| Verde | `E2EFDA` | Campos de contratación (razon_social cuando es CONSORCIO, etc.) |
| Naranja | `FCE4D6` | Campos generales obligatorios |

---

## 3. Validaciones de celda (`DataValidation`)

| Campo | Tipo de validación |
|-------|--------------------|
| `tipo_beneficiario` | Lista desplegable con los 15 tipos válidos |
| `tipo_persona` | `NATURAL`, `JURIDICA` |
| `tipo_identificacion` | `CC`, `NIT`, `CE`, `PASAPORTE`, `TI` |
| `estado` | `ACTIVO`, `INACTIVO` |
| `clase_empleado` | `CARRERA_ADMINISTRATIVA`, `LIBRE_NOMBRAMIENTO`, `PROVISIONAL`, `TRABAJADOR_OFICIAL`, etc. |

Las validaciones son **soft**: Excel muestra el desplegable pero no
bloquea valores manuales. El backend re-valida en el importador.

---

## 4. Reglas de normalización (importación)

Antes de validar, el importador aplica:

| Campo | Transformación |
|-------|----------------|
| `numero_identificacion` | `strip()`, mayúsculas, elimina espacios internos. Para NIT conserva el guion del DV |
| `telefono` | Elimina espacios, guiones y paréntesis |
| `email` | `strip().lower()` |
| Todos los textos | `strip()` y colapso de espacios múltiples |
| `fecha_nacimiento` | Acepta `date` de Excel, `YYYY-MM-DD`, `DD/MM/YYYY` |

---

## 5. Pipeline de importación

`importar_beneficiarios_xlsx(file_obj, empresa, request, created_by, strict_atomic=True)`

1. Abre el `.xlsx` con `openpyxl`.
2. Verifica que existe la hoja `Beneficiarios` y que los encabezados
   coinciden con los 17 esperados (case-insensitive, espacios
   tolerados).
3. Itera filas desde la 2:
   1. Normaliza valores.
   2. Detecta duplicados intra-archivo y contra BD (por
      `numero_identificacion` + `empresa`).
   3. Valida vía `BeneficiarioSerializer` (reglas de negocio
      completas).
   4. Si pasa → marca como **creado**.
   5. Si es duplicado → marca como **omitido**.
   6. Si falla → marca como **error**.
4. Si `strict_atomic=True` y hay ≥1 error → `transaction.set_rollback(True)`
   → la BD queda intacta, el reporte trae `rolled_back=true` y
   `creados=0`.
5. Emite evento `beneficiarios.importacion_masiva.v1` con el resumen.

### Modo `strict=true` (default)

> "Todo o nada". Útil para cargas de migración donde se quiere
> garantizar consistencia.

- Cualquier fila inválida hace rollback total.
- Reporte incluye `rolled_back: true`.
- `creados` será 0 aunque hayan pasado N validaciones.

### Modo `strict=false`

> "Best effort". Útil para cargas masivas tolerantes a errores.

- Las filas válidas se persisten.
- Las filas con error o duplicado quedan en el reporte pero NO se
  insertan.
- `rolled_back: false`.

---

## 6. Formato del reporte de importación

```json
{
  "total": 25,
  "creados": 22,
  "omitidos": 2,
  "errores": 1,
  "rolled_back": false,
  "detalles": [
    {
      "fila": 4,
      "identificacion": "12345678",
      "status": "creado"
    },
    {
      "fila": 5,
      "identificacion": "900111222-3",
      "status": "omitido",
      "mensaje": "Ya existe en la empresa"
    },
    {
      "fila": 7,
      "identificacion": "987654321",
      "status": "error",
      "mensaje": "NIT con dígito de verificación inválido"
    }
  ]
}
```

### Campos por entrada

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `fila` | int | Número de fila en Excel (1-indexed, 2 = primera fila de datos) |
| `identificacion` | string | Identificación normalizada |
| `status` | `creado` \| `omitido` \| `error` | Resultado de la fila |
| `mensaje` | string | Solo en `omitido` y `error` |

---

## 7. Errores comunes y cómo resolverlos

| Mensaje | Causa | Solución |
|---------|-------|----------|
| `Archivo no es un .xlsx válido` | El archivo está corrupto o es `.xls` antiguo | Re-guardar como Excel 2007+ (`.xlsx`) |
| `Hoja "Beneficiarios" no encontrada` | Se renombró la hoja principal | Usar la plantilla descargada sin renombrar |
| `Encabezados incompletos` | Falta una columna de las 17 | Descargar plantilla fresca |
| `NIT con DV inválido` | Dígito de verificación calculado ≠ enviado | Verificar con calculadora DIAN |
| `Identificación duplicada` | Existe otro beneficiario con la misma cédula/NIT en la misma empresa | Buscar y reactivar el existente, o eliminar duplicado del Excel |
| `EMPLEADO requiere clase_empleado` | Columna 16 vacía para un EMPLEADO | Llenar con un valor válido del catálogo |
| `Dirección debe tener al menos 10 caracteres` | Texto demasiado corto | Completar dirección |

---

## 8. Exportación

`exportar_beneficiarios_xlsx(queryset, *, solo=None)`

Genera un archivo con los mismos 17 encabezados de la plantilla,
poblando filas con el contenido del queryset. El resultado es
**re-importable**: se puede descargar, editar y volver a importar.

### Subsets

| `?solo=` | Equivalente |
|----------|-------------|
| (sin param) | Todos los filtros aplicados |
| `responsables` | `tipo_beneficiario in (EMPLEADO, CONTRATISTA) AND estado=ACTIVO` |
| `activos` | `estado=ACTIVO` |

### Sufijo del archivo

| Subset | Filename |
|--------|----------|
| (default) | `beneficiarios_YYYYMMDD.xlsx` |
| responsables | `beneficiarios_responsables_YYYYMMDD.xlsx` |
| activos | `beneficiarios_activos_YYYYMMDD.xlsx` |

---

## 9. Buenas prácticas

- **No editar encabezados** ni reordenar columnas.
- **Conservar la hoja `Beneficiarios`** como primera hoja.
- **Probar primero con `strict=false`** en archivos grandes para ver
  todos los errores antes de corregir y reintentar con `strict=true`.
- **Hacer respaldos de BD** antes de cargas masivas (>500 filas).
- **No mezclar tipos** en una misma carga si es posible — facilita el
  diagnóstico.
