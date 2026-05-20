# Documentación API - Módulo RP (Registros Presupuestales)

## 📋 Tabla de Contenidos

1. [Introducción](#introducción)
2. [Autenticación](#autenticación)
3. [Endpoints](#endpoints)
4. [Ejemplos de Uso](#ejemplos-de-uso)
5. [Códigos de Error](#códigos-de-error)
6. [Filtros y Búsqueda](#filtros-y-búsqueda)
7. [Paginación](#paginación)

---

## 🔧 Introducción

**Base URL**: `http://localhost:8000/api/presupuestal/registros-presupuestales/`

**Versión**: 1.0
**Norma**: Decreto 111 de 1996 (Arts. 76-80)

---

## 🔐 Autenticación

Todos los endpoints requieren autenticación JWT.

### Obtener Token

```bash
POST /api/auth/login/
Content-Type: application/json

{
  "email": "usuario@empresa.com",
  "password": "contraseña"
}
```

**Respuesta**:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Usar Token

```bash
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

---

## 📡 Endpoints

### 1. LISTAR RPs

```
GET /presupuestal/registros-presupuestales/
```

**Descripción**: Obtener lista de RPs con paginación y filtros

**Headers**:
```
Authorization: Bearer {token}
```

**Query Parameters**:
- `page`: Número de página (default: 1)
- `page_size`: Elementos por página (default: 20)
- `estado`: Filtrar por estado (BORRADOR, EXPEDIDO, ANULADO, EJECUTADO)
- `vigencia_fiscal`: Año fiscal
- `tipo_contrato`: Tipo de contrato
- `es_nómina`: true/false
- `search`: Búsqueda en número RP, contrato u objeto
- `ordering`: Campo de ordenamiento

**Respuesta** (200 OK):
```json
{
  "count": 45,
  "next": "http://localhost:8000/api/presupuestal/registros-presupuestales/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "numero_rp": "RP-2025-0001",
      "numero_contrato": "CONT-2025-001",
      "objeto_contrato": "Consultoría en sistemas de información",
      "tipo_contrato": "CONSULTORIA",
      "modalidad_seleccion": "CONTRATACION_DIRECTA",
      "valor_cdp_total": "5000000.00",
      "valor_contrato": "4500000.00",
      "valor_diferencia": "500000.00",
      "estado": "EXPEDIDO",
      "vigencia_fiscal": 2025,
      "fecha_inicio_contrato": "2025-01-15",
      "fecha_fin_contrato": "2025-02-14",
      "fecha_elaboracion": "2025-01-10",
      "fecha_expedicion": "2025-01-11",
      "empresa": 1,
      "empresa_nombre": "Alcaldía de Bogotá"
    }
  ]
}
```

---

### 2. CREAR RP

```
POST /presupuestal/registros-presupuestales/
```

**Descripción**: Crear un nuevo Registro Presupuestal

**Body**:
```json
{
  "numero_contrato": "CONT-2025-NEW",
  "objeto_contrato": "Suministro de equipos de cómputo",
  "tipo_contrato": "SUMINISTRO",
  "modalidad_seleccion": "SELECCION_ABREVIADA",
  "valor_contrato": "3500000.00",
  "cdp_ids": [1, 2],
  "beneficiario_id": 15,
  "tipo_pago": "C5",
  "fuente_financiacion": "FF1",
  "fecha_inicio_contrato": "2025-02-01",
  "fecha_fin_contrato": "2025-04-30",
  "es_nómina": false,
  "tiene_cronograma": true,
  "observaciones": "Contrato para renovación de equipos",
  "detalles_rubro": [
    {
      "rubro_id": 10,
      "valor": "2000000.00"
    },
    {
      "rubro_id": 11,
      "valor": "1500000.00"
    }
  ]
}
```

**Respuesta** (201 Created):
```json
{
  "id": 1,
  "numero_rp": "RP-2025-0001",
  "numero_contrato": "CONT-2025-NEW",
  "objeto_contrato": "Suministro de equipos de cómputo",
  "tipo_contrato": "SUMINISTRO",
  "modalidad_seleccion": "SELECCION_ABREVIADA",
  "valor_cdp_total": "5000000.00",
  "valor_contrato": "3500000.00",
  "valor_diferencia": "1500000.00",
  "estado": "BORRADOR",
  "beneficiario": 15,
  "beneficiario_info": {
    "id": 15,
    "nombre_completo": "Proveedor XYZ SAS",
    "numero_identificacion": "900123456",
    "tipo_beneficiario": "PROVEEDOR",
    "email": "contacto@proveedor.com"
  },
  "cdps": [
    {
      "id": 1,
      "cdp": 1,
      "cdp_numero": "CDP-2025-0001",
      "valor_comprometido": "2500000.00"
    },
    {
      "id": 2,
      "cdp": 2,
      "cdp_numero": "CDP-2025-0002",
      "valor_comprometido": "2500000.00"
    }
  ],
  "detalles_rubro": [
    {
      "id": 1,
      "rubro_presupuestal": 10,
      "rubro_codigo": "1.1.1.001",
      "valor": "2000000.00",
      "porcentaje": "57.14"
    },
    {
      "id": 2,
      "rubro_presupuestal": 11,
      "rubro_codigo": "1.1.2.001",
      "valor": "1500000.00",
      "porcentaje": "42.86"
    }
  ],
  "puede_editarse": true,
  "puede_expedirse": false,
  "puede_anularse": true,
  "created_at": "2025-01-15T10:30:00Z",
  "created_by": 1
}
```

---

### 3. OBTENER DETALLE RP

```
GET /presupuestal/registros-presupuestales/{id}/
```

**Descripción**: Obtener detalles completos de un RP

**Parámetro**: `id` (ID del RP)

**Respuesta** (200 OK): [Mismo formato que crear]

---

### 4. ACTUALIZAR RP

```
PATCH /presupuestal/registros-presupuestales/{id}/
```

**Nota**: Solo se pueden editar RPs en estado BORRADOR

**Body**:
```json
{
  "objeto_contrato": "Suministro de equipos de cómputo (actualizado)",
  "observaciones": "Cambio en objeto del contrato",
  "valor_contrato": "3400000.00"
}
```

**Respuesta** (200 OK): [RP actualizado]

---

### 5. ANULAR RP

```
DELETE /presupuestal/registros-presupuestales/{id}/
```

**Body**:
```json
{
  "motivo": "El proveedor se retiró del proceso de selección"
}
```

**Respuesta** (200 OK):
```json
{
  "mensaje": "RP RP-2025-0001 anulado correctamente"
}
```

---

### 6. EXPEDIR RP

```
POST /presupuestal/registros-presupuestales/{id}/expedir/
```

**Descripción**: Cambiar estado de BORRADOR a EXPEDIDO

**Respuesta** (200 OK):
```json
{
  "mensaje": "RP RP-2025-0001 expedido correctamente",
  "data": {
    "id": 1,
    "numero_rp": "RP-2025-0001",
    "estado": "EXPEDIDO",
    "fecha_expedicion": "2025-01-15"
  }
}
```

---

### 7. LIBERAR DIFERENCIAS

```
POST /presupuestal/registros-presupuestales/{id}/liberar_diferencias/
```

**Descripción**: Liberar diferencias CDP - Contrato al presupuesto

**Respuesta** (200 OK):
```json
{
  "mensaje": "Diferencias de $500000.00 liberadas",
  "data": {
    "numero_rp": "RP-2025-0001",
    "valor_diferencia": "0.00",
    "estado": "EXPEDIDO"
  }
}
```

---

### 8. OBTENER CDPs DISPONIBLES

```
GET /presupuestal/registros-presupuestales/obtener_cdps_disponibles/?vigencia=2025
```

**Descripción**: Listar CDPs disponibles para crear nuevo RP

**Respuesta** (200 OK):
```json
{
  "count": 5,
  "results": [
    {
      "id": 1,
      "numero_cdp": "CDP-2025-0001",
      "objeto_gasto": "Servicios de consultoría",
      "valor_total": "5000000.00",
      "disponible": "5000000.00"
    },
    {
      "id": 2,
      "numero_cdp": "CDP-2025-0002",
      "objeto_gasto": "Suministro de equipos",
      "valor_total": "3000000.00",
      "disponible": "3000000.00"
    }
  ]
}
```

---

### 9. PRÓXIMO NÚMERO RP

```
GET /presupuestal/registros-presupuestales/proximo_numero/?vigencia=2025
```

**Respuesta** (200 OK):
```json
{
  "proximo_numero": "RP-2025-0045",
  "vigencia": 2025,
  "secuencia": 45
}
```

---

### 10. VALIDAR DISPONIBILIDAD

```
POST /presupuestal/registros-presupuestales/validar_disponibilidad/
```

**Body**:
```json
{
  "cdp_ids": [1, 2],
  "valor_contrato": "4500000.00"
}
```

**Respuesta** (200 OK):
```json
{
  "disponible": true,
  "valor_solicitado": 4500000.00,
  "valor_disponible": 5000000.00,
  "diferencia": 500000.00
}
```

---

### 11. OBTENER CRONOGRAMA

```
GET /presupuestal/registros-presupuestales/{id}/cronograma/
```

**Respuesta** (200 OK):
```json
{
  "rp": "RP-2025-0001",
  "tiene_cronograma": true,
  "cuotas": [
    {
      "id": 1,
      "numero_cuota": 1,
      "valor_cuota": "350000.00",
      "porcentaje_cuota": "10.00",
      "descripcion": "Adelanto 10%",
      "fecha_pago_programada": "2025-02-15",
      "estado": "PLANIFICADO",
      "esta_vencida": false,
      "dias_hasta_pago": 25
    }
  ]
}
```

---

### 12. ESTADÍSTICAS

```
GET /presupuestal/registros-presupuestales/estadisticas/?vigencia=2025
```

**Respuesta** (200 OK):
```json
{
  "vigencia": 2025,
  "total_rps": 45,
  "valor_total_rps": 125000000.00,
  "valor_diferencias_pendientes": 3500000.00,
  "por_estado": {
    "BORRADOR": {"cantidad": 5, "valor": 15000000.00},
    "EXPEDIDO": {"cantidad": 35, "valor": 105000000.00},
    "ANULADO": {"cantidad": 2, "valor": 2000000.00},
    "EJECUTADO": {"cantidad": 3, "valor": 3000000.00}
  }
}
```

---

## 📚 Ejemplos de Uso

### Ejemplo 1: Crear RP Completo

```bash
# 1. Obtener CDPs disponibles
curl -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/obtener_cdps_disponibles/?vigencia=2025"

# 2. Crear RP
curl -X POST \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_contrato": "CONT-2025-001",
    "objeto_contrato": "Consultoría en sistemas",
    "tipo_contrato": "CONSULTORIA",
    "modalidad_seleccion": "CONTRATACION_DIRECTA",
    "valor_contrato": "4500000.00",
    "cdp_ids": [1],
    "beneficiario_id": 15,
    "tipo_pago": "C2",
    "fuente_financiacion": "FF1",
    "fecha_inicio_contrato": "2025-02-01",
    "fecha_fin_contrato": "2025-04-30",
    "tiene_cronograma": true
  }' \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/"

# 3. Expedir RP
curl -X POST \
  -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/1/expedir/"
```

### Ejemplo 2: Filtrar RPs por Estado

```bash
# Obtener solo RPs EXPEDIDOS
curl -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/?estado=EXPEDIDO"

# Obtener RPs de nómina
curl -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/?es_nómina=true"
```

### Ejemplo 3: Búsqueda

```bash
# Buscar por número de contrato
curl -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/?search=CONT-2025-001"

# Buscar por objeto
curl -H "Authorization: Bearer {token}" \
  "http://localhost:8000/api/presupuestal/registros-presupuestales/?search=consultoría"
```

---

## ⚠️ Códigos de Error

| Código | Significado | Respuesta |
|--------|-------------|-----------|
| 200 | OK | Operación exitosa |
| 201 | Created | Recurso creado |
| 400 | Bad Request | Datos inválidos o error de negocio |
| 401 | Unauthorized | Token no válido o expirado |
| 403 | Forbidden | Acceso denegado |
| 404 | Not Found | Recurso no encontrado |
| 500 | Server Error | Error del servidor |

### Ejemplo de Error

```json
{
  "error": "El valor del contrato no puede exceder la suma de CDPs",
  "valor_contrato": 5000000.00,
  "valor_cdp_total": 4500000.00
}
```

---

## 🔍 Filtros y Búsqueda

### Filtros Disponibles

```
?estado=BORRADOR
?vigencia_fiscal=2025
?tipo_contrato=CONSULTORIA
?es_nómina=true
?modalidad_seleccion=LICITACION_PUBLICA
```

### Búsqueda

La búsqueda se realiza en:
- `numero_rp`
- `numero_contrato`
- `objeto_contrato`
- `beneficiario.nombre_completo`

```
?search=texto_a_buscar
```

### Ordenamiento

```
?ordering=numero_rp              # Ascendente
?ordering=-fecha_elaboracion     # Descendente
```

**Campos ordenables**:
- `numero_rp`
- `fecha_elaboracion`
- `valor_contrato`
- `estado`

---

## 📄 Paginación

### Parámetros

```
?page=1              # Página (default: 1)
?page_size=50        # Elementos por página (default: 20)
```

### Respuesta con Paginación

```json
{
  "count": 100,
  "next": "http://localhost:8000/api/../?page=2",
  "previous": null,
  "results": [...]
}
```

---

## 🎯 Reglas de Negocio

### Estados del RP

```
BORRADOR
  └─ Editable
  └─ Puede pasar a EXPEDIDO
  └─ Puede anularse

EXPEDIDO
  └─ No editable
  └─ Puede cambiar a EJECUTADO
  └─ Puede anularse

EJECUTADO
  └─ Final
  └─ No se puede anular

ANULADO
  └─ Final (no reversible)
```

### Validaciones

- ✅ CDPs deben estar CERTIFICADOS
- ✅ Valor contrato ≤ suma CDPs
- ✅ Beneficiario debe estar ACTIVO
- ✅ Fechas: fin > inicio
- ✅ Solo editar en BORRADOR
- ✅ No se puede anular si tiene OPs

---

## 🔐 Seguridad

- **Multi-tenant**: Cada usuario solo ve sus propios RPs
- **Auditoría**: Todos los cambios se registran
- **Validación**: Todas las operaciones se validan
- **Transacciones**: Operaciones atómicas (crear con detalles)

---

**Versión**: 1.0
**Última actualización**: 27 de noviembre de 2025
