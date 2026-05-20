# Módulo de Beneficiarios - Backend API

Sistema de gestión de beneficiarios de recursos públicos para entidades colombianas.

## 📋 Descripción

Este módulo gestiona todos los terceros (personas naturales o jurídicas) que interactúan con la entidad:

- **Proveedores**: Empresas que suministran bienes o servicios
- **Contratistas**: Personas o empresas contratadas
- **Empleados**: Personal de planta de la entidad
- **Funcionarios Públicos**: Servidores públicos
- **Pensionados**: Beneficiarios de pensiones
- **Beneficiarios Sociales**: Personas que reciben ayudas
- **Entidades**: Otras instituciones públicas o privadas
- **Honorarios**: Personas contratadas por honorarios
- **Responsables**: Empleados/funcionarios que firman documentos presupuestales

## 🏗️ Arquitectura

```
apps/beneficiarios/
├── models/
│   ├── __init__.py
│   └── beneficiario.py         ← Modelo principal
├── serializers/
│   ├── __init__.py
│   └── beneficiario_serializers.py
├── views/
│   ├── __init__.py
│   └── beneficiario_views.py
├── urls.py
├── admin.py
└── README.md
```

## 🔗 Endpoints Disponibles

Base URL: `/api/beneficiarios/`

### 1. Listar Beneficiarios

```http
GET /api/beneficiarios/beneficiarios/
```

**Query Parameters:**
- `search` (string): Búsqueda por nombre, identificación, email, dirección
- `tipo_beneficiario` (string): Filtrar por tipo (PROVEEDOR, EMPLEADO, etc.)
- `tipo_persona` (string): NATURAL o JURIDICA
- `estado` (string): ACTIVO o INACTIVO
- `solo_responsables` (boolean): Solo empleados/funcionarios activos

**Ejemplo:**
```bash
# Listar proveedores activos
GET /api/beneficiarios/beneficiarios/?tipo_beneficiario=PROVEEDOR&estado=ACTIVO

# Buscar por nombre
GET /api/beneficiarios/beneficiarios/?search=Juan

# Solo responsables de documentos
GET /api/beneficiarios/beneficiarios/?solo_responsables=true
```

**Response:**
```json
[
  {
    "id": 1,
    "tipo_beneficiario": "PROVEEDOR",
    "tipo_persona": "JURIDICA",
    "tipo_identificacion": "NIT",
    "numero_identificacion": "900123456-7",
    "primer_nombre": null,
    "segundo_nombre": null,
    "primer_apellido": null,
    "segundo_apellido": null,
    "razon_social": "ACME CORPORATION S.A.S.",
    "direccion": "CALLE 123 #45-67",
    "ciudad": "Bogotá",
    "departamento": "Cundinamarca",
    "telefono": "3001234567",
    "email": "contacto@acme.com",
    "cargo": null,
    "estado": "ACTIVO",
    "nombre_completo": "ACME CORPORATION S.A.S.",
    "puede_ser_responsable": false,
    "created_at": "2025-10-22T13:00:00Z",
    "updated_at": "2025-10-22T13:00:00Z",
    "created_by": "Admin",
    "updated_by": null,
    "empresa": 1
  }
]
```

### 2. Listar Solo Activos

```http
GET /api/beneficiarios/beneficiarios/activos/
```

Retorna solo beneficiarios con `estado=ACTIVO`.

### 3. Listar Responsables

```http
GET /api/beneficiarios/beneficiarios/responsables/
```

Retorna solo beneficiarios que pueden ser responsables de documentos:
- Tipo: EMPLEADO o FUNCIONARIO_PUBLICO
- Estado: ACTIVO

**Uso:** Seleccionar responsables para firmar CDPs, RPs, Obligaciones, etc.

### 4. Obtener Detalle

```http
GET /api/beneficiarios/beneficiarios/{id}/
```

**Response:**
```json
{
  "id": 1,
  "tipo_beneficiario": "EMPLEADO",
  "tipo_persona": "NATURAL",
  "tipo_identificacion": "CC",
  "numero_identificacion": "1234567890",
  "primer_nombre": "JUAN",
  "segundo_nombre": "CARLOS",
  "primer_apellido": "PÉREZ",
  "segundo_apellido": "GARCÍA",
  "razon_social": null,
  "direccion": "CARRERA 7 #12-34",
  "ciudad": "Bogotá",
  "departamento": "Cundinamarca",
  "telefono": "3001234567",
  "email": "juan.perez@entidad.gov.co",
  "cargo": "JEFE DE PRESUPUESTO",
  "estado": "ACTIVO",
  "nombre_completo": "JUAN CARLOS PÉREZ GARCÍA",
  "puede_ser_responsable": true,
  "created_at": "2025-10-22T13:00:00Z",
  "updated_at": "2025-10-22T13:00:00Z",
  "created_by": "Admin",
  "updated_by": "Admin",
  "empresa": 1
}
```

### 5. Crear Beneficiario

```http
POST /api/beneficiarios/beneficiarios/
```

**Request Body (Persona Natural):**
```json
{
  "tipo_beneficiario": "EMPLEADO",
  "tipo_persona": "NATURAL",
  "tipo_identificacion": "CC",
  "numero_identificacion": "1234567890",
  "primer_nombre": "Juan",
  "segundo_nombre": "Carlos",
  "primer_apellido": "Pérez",
  "segundo_apellido": "García",
  "direccion": "Carrera 7 #12-34",
  "ciudad": "Bogotá",
  "departamento": "Cundinamarca",
  "telefono": "3001234567",
  "email": "juan.perez@entidad.gov.co",
  "cargo": "Jefe de Presupuesto",
  "estado": "ACTIVO"
}
```

**Request Body (Persona Jurídica):**
```json
{
  "tipo_beneficiario": "PROVEEDOR",
  "tipo_persona": "JURIDICA",
  "tipo_identificacion": "NIT",
  "numero_identificacion": "900123456-7",
  "razon_social": "ACME Corporation S.A.S.",
  "direccion": "Calle 123 #45-67",
  "ciudad": "Bogotá",
  "departamento": "Cundinamarca",
  "telefono": "6012345678",
  "email": "contacto@acme.com",
  "estado": "ACTIVO"
}
```

**Validaciones:**
- `direccion` es OBLIGATORIO (mínimo 10 caracteres)
- Persona Natural requiere: `primer_nombre`, `primer_apellido`
- Persona Jurídica requiere: `razon_social`
- `numero_identificacion` debe ser único por empresa

**Response:** 201 Created con el beneficiario creado

### 6. Actualizar Beneficiario (PUT)

```http
PUT /api/beneficiarios/beneficiarios/{id}/
```

Actualización completa. Requiere enviar todos los campos.

### 7. Actualización Parcial (PATCH)

```http
PATCH /api/beneficiarios/beneficiarios/{id}/
```

Actualizar solo campos específicos.

**Ejemplo:**
```json
{
  "telefono": "3009876543",
  "email": "nuevo@email.com"
}
```

### 8. Activar Beneficiario

```http
POST /api/beneficiarios/beneficiarios/{id}/activar/
```

Cambia el estado a ACTIVO.

**Response:**
```json
{
  "id": 1,
  "estado": "ACTIVO",
  ...
}
```

### 9. Inactivar Beneficiario

```http
POST /api/beneficiarios/beneficiarios/{id}/inactivar/
```

Cambia el estado a INACTIVO.

### 10. Eliminar Beneficiario

```http
DELETE /api/beneficiarios/beneficiarios/{id}/
```

**Response:** 204 No Content

## 📊 Modelo de Datos

### Campos Principales

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `tipo_beneficiario` | Choice | ✅ | PROVEEDOR, CONTRATISTA, EMPLEADO, etc. |
| `tipo_persona` | Choice | ✅ | NATURAL o JURIDICA |
| `tipo_identificacion` | Choice | ✅ | CC, NIT, CE, TI, PAS, DNI, RUT, OTRO |
| `numero_identificacion` | String(50) | ✅ | Documento único |
| `direccion` | String(200) | ✅ | Dirección completa (mín. 10 caracteres) |
| `primer_nombre` | String(50) | ⚠️* | Requerido para persona natural |
| `primer_apellido` | String(50) | ⚠️* | Requerido para persona natural |
| `razon_social` | String(200) | ⚠️* | Requerido para persona jurídica |
| `email` | Email(100) | ❌ | Correo electrónico |
| `telefono` | String(20) | ❌ | Teléfono de contacto |
| `cargo` | String(100) | ❌ | Cargo del beneficiario |
| `ciudad` | String(100) | ❌ | Ciudad |
| `departamento` | String(100) | ❌ | Departamento |
| `estado` | Choice | ✅ | ACTIVO o INACTIVO (default: ACTIVO) |

### Propiedades Calculadas

- `nombre_completo`: String generado automáticamente
  - Persona Natural: "NOMBRE APELLIDO"
  - Persona Jurídica: Razón social
- `puede_ser_responsable`: Boolean
  - `true` si es EMPLEADO o FUNCIONARIO_PUBLICO activo
  - `false` en otros casos

## 🔐 Seguridad y Multi-tenant

### Autenticación

Todos los endpoints requieren autenticación JWT:

```http
Authorization: Bearer {access_token}
```

### Multi-tenant por Empresa

- Automático: El sistema filtra por `empresa` del usuario autenticado
- No es posible ver/editar beneficiarios de otras empresas
- El campo `empresa` se asigna automáticamente al crear

### Auditoría

Campos de auditoría gestionados automáticamente:
- `created_by`: Usuario que creó el registro
- `created_at`: Fecha de creación
- `updated_by`: Usuario que modificó el registro
- `updated_at`: Fecha de última modificación

## 🎯 Casos de Uso

### Caso 1: Seleccionar Responsable para CDP

```python
# En CDPViewSet
from apps.beneficiarios.models import Beneficiario

# Obtener responsables disponibles
responsables = Beneficiario.objects.filter(
    empresa=request.user.empresa,
    estado=EstadoBeneficiario.ACTIVO,
    tipo_beneficiario__in=['EMPLEADO', 'FUNCIONARIO_PUBLICO']
)

# Crear snapshot en CDP (inmutabilidad histórica)
cdp.responsable_presupuesto = responsable.nombre_completo
cdp.cargo_responsable = responsable.cargo
cdp.responsable_presupuesto_beneficiario = responsable  # FK opcional
cdp.save()
```

### Caso 2: Importar Beneficiarios desde Otros Módulos

```python
from apps.beneficiarios.models import Beneficiario, TipoBeneficiario

# En módulo Contable
tercero = Beneficiario.objects.get(
    numero_identificacion='900123456-7',
    empresa=request.user.empresa
)

# En módulo Contratación
proveedores = Beneficiario.objects.filter(
    tipo_beneficiario=TipoBeneficiario.PROVEEDOR,
    estado=EstadoBeneficiario.ACTIVO,
    empresa=request.user.empresa
)
```

## 📝 Validaciones Personalizadas

### Clean Method

```python
def clean(self):
    # Validar dirección obligatoria
    if not self.direccion or not self.direccion.strip():
        raise ValidationError({'direccion': 'La dirección es obligatoria'})

    if len(self.direccion.strip()) < 10:
        raise ValidationError({
            'direccion': 'La dirección debe tener al menos 10 caracteres'
        })
```

### Serializer Validation

```python
def validate_direccion(self, value):
    if not value or not value.strip():
        raise serializers.ValidationError("La dirección es obligatoria")
    if len(value.strip()) < 10:
        raise serializers.ValidationError(
            "La dirección debe tener al menos 10 caracteres"
        )
    return value.strip().upper()  # Convertir a mayúsculas
```

## 🧪 Tests

```bash
# Ejecutar tests del módulo
python manage.py test apps.beneficiarios

# Con coverage
coverage run --source='apps.beneficiarios' manage.py test apps.beneficiarios
coverage report
```

## 📞 Soporte

Para preguntas o issues:
- Frontend: `frontend/src/modules/beneficiarios/README.md`
- Endpoints en Swagger: `/api/docs/`
- Código fuente: `backend/apps/beneficiarios/`
