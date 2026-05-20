# Módulo Beneficiarios — Referencia de API REST

> Base URL: `/api/beneficiarios/beneficiarios/`
> Autenticación: JWT (cookie `access_token` o `Authorization: Bearer …`).
> Multi-tenant: el queryset filtra automáticamente por `request.user.empresa`.
> Headers comunes: `X-Tenant-ID`, `X-Vigencia-Id` (inyectados por el frontend).
> Eventos: cada acción de escritura emite un evento al outbox central
> (`apps.comun.services.outbox`). Ver [`README.md §5`](./README.md#5-eventos-emitidos-f365).

Todos los endpoints devuelven `application/json` salvo los de
plantilla/exportar, que devuelven un archivo `.xlsx`.

---

## 1. Listar beneficiarios

```
GET /api/beneficiarios/beneficiarios/
```

### Query params

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `search` | string | Búsqueda libre en nombres, identificación, email, dirección |
| `tipo_beneficiario` | string | `EMPLEADO`, `PENSIONADO`, `APRENDIZ`, `CONTRATISTA`, `CONSORCIO_UNION_TEMPORAL`, `ESAL`, `INTERVENTOR`, `PROVEEDOR`, `PERSONA_NATURAL_INDEPENDIENTE`, `ENTIDAD_PUBLICA`, `ENTIDAD_SEGURIDAD_SOCIAL`, `ENTIDAD_FINANCIERA`, `BENEFICIARIO_TRANSFERENCIA`, `TERCERO`, `OTRO` |
| `tipos` | csv | Lista separada por comas: `?tipos=EMPLEADO,PENSIONADO` |
| `tipo_persona` | string | `NATURAL` \| `JURIDICA` |
| `tipo_identificacion` | string | `CC` \| `NIT` \| `CE` \| `PASAPORTE` \| `TI` |
| `estado` | string | `ACTIVO` \| `INACTIVO` |
| `ciudad` | string | `icontains` |
| `departamento` | string | `icontains` |
| `banco` | int | FK a `CatalogoEntidad` |
| `creado_desde` | date | `YYYY-MM-DD` |
| `creado_hasta` | date | `YYYY-MM-DD` |
| `responsable` | bool | `true` → solo EMPLEADO + ACTIVO |
| `solo_responsables` | bool (legacy) | mismo efecto que `responsable=true` |
| `ordering` | string | `primer_apellido`, `razon_social`, `created_at`, `updated_at` (prefijo `-` para descendente) |
| `page` / `page_size` | int | Paginación (`page_size` máx. 1000) |

### Ejemplo

```http
GET /api/beneficiarios/beneficiarios/?tipo_beneficiario=PROVEEDOR&estado=ACTIVO&search=acme&page_size=20
Authorization: Bearer eyJhbGci…
```

### Respuesta 200

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "tipo_beneficiario": "PROVEEDOR",
      "tipo_persona": "JURIDICA",
      "tipo_identificacion": "NIT",
      "numero_identificacion": "900123456-7",
      "razon_social": "ACME CORPORATION S.A.S.",
      "direccion": "CALLE 123 #45-67",
      "ciudad": "Bogotá",
      "departamento": "Cundinamarca",
      "telefono": "6012345678",
      "email": "contacto@acme.com",
      "estado": "ACTIVO",
      "nombre_completo": "ACME CORPORATION S.A.S.",
      "puede_ser_responsable": false,
      "en_nomina": false,
      "created_at": "2026-04-12T10:31:00-05:00",
      "updated_at": "2026-04-12T10:31:00-05:00"
    }
  ]
}
```

---

## 2. Listar solo activos

```
GET /api/beneficiarios/beneficiarios/activos/
```

Equivalente a `?estado=ACTIVO` pero sin paginar (devuelve lista plana).

---

## 3. Listar responsables

```
GET /api/beneficiarios/beneficiarios/responsables/
```

Devuelve solo beneficiarios `EMPLEADO` o `CONTRATISTA` con `estado=ACTIVO`,
útil para selects de "Responsable" en CDP / RP / OP / PP / contratos.

---

## 4. Obtener detalle

```
GET /api/beneficiarios/beneficiarios/{id}/
```

Devuelve además campos extendidos (banco, cuenta, snapshot de empleado
vinculado en nómina, fecha_nacimiento, clase_empleado, etc.).

---

## 5. Crear beneficiario

```
POST /api/beneficiarios/beneficiarios/
Content-Type: application/json
```

### Persona natural

```json
{
  "tipo_beneficiario": "EMPLEADO",
  "tipo_persona": "NATURAL",
  "tipo_identificacion": "CC",
  "numero_identificacion": "1234567890",
  "primer_nombre": "Juan",
  "primer_apellido": "Pérez",
  "segundo_apellido": "García",
  "direccion": "Carrera 7 # 12-34",
  "ciudad": "Bogotá",
  "departamento": "Cundinamarca",
  "telefono": "3001234567",
  "email": "juan.perez@entidad.gov.co",
  "cargo": "Jefe de Presupuesto",
  "clase_empleado": "CARRERA_ADMINISTRATIVA",
  "estado": "ACTIVO"
}
```

### Persona jurídica

```json
{
  "tipo_beneficiario": "PROVEEDOR",
  "tipo_persona": "JURIDICA",
  "tipo_identificacion": "NIT",
  "numero_identificacion": "900123456-7",
  "razon_social": "ACME Corporation S.A.S.",
  "direccion": "Calle 123 # 45-67",
  "telefono": "6012345678",
  "email": "contacto@acme.com",
  "estado": "ACTIVO"
}
```

### Validaciones aplicadas

- `direccion` obligatoria, mínimo 10 caracteres.
- `NATURAL` requiere `primer_nombre` y `primer_apellido`.
- `JURIDICA` requiere `razon_social`.
- `NIT` debe traer dígito de verificación correcto (DIAN).
- `EMPLEADO` requiere `clase_empleado` (F3.6.3 B).
- `CONSORCIO_UNION_TEMPORAL` requiere `razon_social` aunque sea natural.
- `numero_identificacion` único por empresa.
- `email` con formato válido si se envía.

### Respuesta 201

```json
{ "id": 87, "tipo_beneficiario": "EMPLEADO", "...": "..." }
```

Emite `beneficiarios.creado.v1`.

### Errores comunes

| Código | Causa |
|--------|-------|
| 400 | Validación fallida (ver `detail` con campo → mensaje) |
| 409 | `numero_identificacion` duplicado dentro de la empresa |
| 401 | Token JWT ausente o expirado |
| 403 | Usuario sin `empresa` asociada |

---

## 6. Actualizar (PUT / PATCH)

```
PUT   /api/beneficiarios/beneficiarios/{id}/
PATCH /api/beneficiarios/beneficiarios/{id}/
```

`PATCH` permite actualización parcial. Si el cambio toca campos
sincronizables con nómina (`tipo_cuenta`, `numero_cuenta`), se replica
al `apps.nomina.Empleado` vinculado.

### Bloqueo de cambio de tipo (F3.6.3 C)

Si el beneficiario tiene vínculos activos (contrato vigente, RP/CDP/OP
no anulados, supervisión activa, etc.), no se permite cambiar
`tipo_beneficiario` a un tipo incompatible. Respuesta:

```json
{
  "error": "No es posible cambiar el tipo de beneficiario.",
  "detalle": "Tiene 2 contratos activos como CONTRATISTA.",
  "tipo_actual": "CONTRATISTA",
  "tipo_solicitado": "PROVEEDOR"
}
```

Emite `beneficiarios.actualizado.v1` **solo si** hay cambios reales en
los `CAMPOS_OBSERVABLES`.

---

## 7. Eliminar

```
DELETE /api/beneficiarios/beneficiarios/{id}/
```

### Eliminación protegida

Si el beneficiario está referenciado por nómina, presupuesto,
contabilidad, contratación, deudores, comercial, configuración o
viáticos, la respuesta es 400:

```json
{
  "error": "No es posible eliminar el beneficiario.",
  "detalle": "Tiene registros relacionados en otros módulos.",
  "relaciones": {
    "rps_beneficiario": 3,
    "contratos": 1,
    "empleado_nomina": 1
  }
}
```

Si no hay relaciones → 204 No Content. Emite `beneficiarios.eliminado.v1`.

---

## 8. Activar / Inactivar

```
POST /api/beneficiarios/beneficiarios/{id}/activar/
POST /api/beneficiarios/beneficiarios/{id}/inactivar/
```

Body vacío. Devuelve el beneficiario actualizado. Emite
`beneficiarios.activado.v1` o `beneficiarios.inactivado.v1` **solo** si
hubo transición real de estado.

---

## 9. Plantilla Excel

```
GET /api/beneficiarios/beneficiarios/descargar_plantilla/
```

Respuesta: `200 OK` con
`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
y header `Content-Disposition: attachment; filename=plantilla_beneficiarios_YYYYMMDD.xlsx`.

Ver [`EXCEL.md`](./EXCEL.md) para estructura.

---

## 10. Importar Excel

```
POST /api/beneficiarios/beneficiarios/importar_excel/?strict=true
Content-Type: multipart/form-data

file: <archivo .xlsx>
```

### Query params

| Parámetro | Default | Descripción |
|-----------|---------|-------------|
| `strict` | `true` | `true` → rollback total si cualquier fila falla; `false` → omite filas con error y persiste las válidas |

### Respuesta 200

```json
{
  "total": 25,
  "creados": 22,
  "omitidos": 2,
  "errores": 1,
  "rolled_back": false,
  "detalles": [
    { "fila": 4, "identificacion": "12345678", "status": "creado" },
    { "fila": 5, "identificacion": "900111222-3", "status": "omitido", "mensaje": "Ya existe en la empresa" },
    { "fila": 7, "identificacion": "987654321", "status": "error", "mensaje": "NIT con DV inválido" }
  ]
}
```

Emite `beneficiarios.importacion_masiva.v1`.

### Errores comunes

| Código | Causa |
|--------|-------|
| 400 | Archivo ausente, hoja `Beneficiarios` faltante, encabezados incompletos |
| 400 | `strict=true` + ≥1 fila inválida → `rolled_back=true`, `creados=0` |

---

## 11. Exportar Excel

```
GET /api/beneficiarios/beneficiarios/exportar/?<filtros>&solo=<subset>
```

### Query params

Acepta todos los filtros de [§1](#1-listar-beneficiarios) más:

| Parámetro | Descripción |
|-----------|-------------|
| `solo=responsables` | Exporta sólo EMPLEADO+CONTRATISTA activos |
| `solo=activos` | Exporta sólo `estado=ACTIVO` |

Respuesta: archivo `.xlsx` re-importable (mismos encabezados que la
plantilla). Header: `attachment; filename=beneficiarios_<sufijo>_YYYYMMDD.xlsx`.

---

## 12. Códigos de error globales

| HTTP | Significado | Cuándo ocurre |
|------|-------------|---------------|
| 400 | Validación / regla de negocio | Campo inválido, DV NIT, cambio de tipo bloqueado, archivo Excel inválido |
| 401 | No autenticado | Token ausente, expirado o inválido |
| 403 | No autorizado | Usuario sin empresa o sin permiso del módulo |
| 404 | No encontrado | ID inexistente para la empresa del usuario |
| 409 | Conflicto | `numero_identificacion` duplicado |
| 500 | Error interno | Bug del servidor — reportar con `request_id` |

---

## 13. Notas de integración para el frontend

1. **Cookies HttpOnly + `withCredentials: true`** en Axios.
2. Headers `X-Tenant-ID` y `X-Vigencia-Id` los inyecta el interceptor.
3. Catálogos (`tipos`, `tipo_persona`, etc.) son constantes — no
   pedirlos al backend.
4. La descarga de plantilla y exportar deben hacerse con
   `responseType: 'blob'`.
5. La importación es `multipart/form-data` con clave `file`.
6. Mostrar siempre el campo `detalles[]` del reporte de importación
   (no solo el resumen).
