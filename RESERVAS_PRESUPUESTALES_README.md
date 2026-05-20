# 📚 Módulo de Reservas Presupuestales y Cuentas por Pagar

## Sistema de Gestión Presupuestal - GESPRECON

**Fecha de Implementación:** 25 de enero de 2026  
**Basado en:** Artículo 89 del Decreto 111 de 1996 (Estatuto Orgánico del Presupuesto)  
**Estado:** ✅ Producción

---

## 📋 Tabla de Contenidos

1. [Marco Legal](#1-marco-legal)
2. [Conceptos Clave](#2-conceptos-clave)
3. [Arquitectura del Módulo](#3-arquitectura-del-módulo)
4. [Modelos de Datos](#4-modelos-de-datos)
5. [API Endpoints](#5-api-endpoints)
6. [Flujos de Trabajo](#6-flujos-de-trabajo)
7. [Validaciones](#7-validaciones)
8. [Ejemplos de Uso](#8-ejemplos-de-uso)

---

## 1. Marco Legal

### 1.1 Artículo 89 - Decreto 111 de 1996

> "Al cierre de la vigencia fiscal cada órgano constituirá las **reservas presupuestales** con los compromisos que al 31 de diciembre no se hayan cumplido, siempre y cuando estén legalmente contraídos y desarrollen el objeto de la apropiación. Las reservas presupuestales sólo podrán utilizarse para cancelar los compromisos que les dieron origen.
> 
> Igualmente, cada órgano constituirá al 31 de diciembre del año **cuentas por pagar** con las obligaciones correspondientes a los anticipos pactados en los contratos y a la entrega de bienes y servicios."

### 1.2 Artículo 78 - Límites de Reservas

| Tipo de Gasto | Límite Máximo |
|---------------|---------------|
| Funcionamiento | 2% del presupuesto anterior |
| Inversión | 15% del presupuesto de inversión anterior |
| Servicio de la Deuda | Sin límite explícito |

---

## 2. Conceptos Clave

### 2.1 Reserva Presupuestal (RESERVA)

**Definición:** Compromisos legalmente contraídos (RP expedidos) que al 31 de diciembre NO se han cumplido (no se ha causado la obligación).

**Origen:** Registro Presupuestal (RP) con saldo pendiente de obligar.

**Ejemplo:** Se expidió RP para comprar computadores por $50M. Al 31/dic solo se recibieron $30M en equipos. Los $20M restantes se constituyen como RESERVA PRESUPUESTAL.

### 2.2 Cuenta por Pagar (CUENTA_PAGAR)

**Definición:** Obligaciones ya causadas (bienes recibidos, servicios prestados, o anticipos pactados) que al 31 de diciembre NO se han pagado.

**Origen:** Obligación Presupuestal (OP) causada con saldo pendiente de pago.

**Ejemplo:** Se recibieron los computadores y se causó OP por $30M. Al 31/dic solo se habían pagado $20M. Los $10M restantes se constituyen como CUENTA POR PAGAR.

### 2.3 Ciclo de Vida

```
CONSTITUIDA → EN_EJECUCION → EJECUTADA
     │                           │
     ├────────→ CANCELADA ←──────┤
     │                           │
     └────────→ FENECIDA ←───────┘
```

| Estado | Descripción |
|--------|-------------|
| CONSTITUIDA | Recién creada al cierre de vigencia (31/dic) |
| EN_EJECUCION | Tiene pagos parciales en la nueva vigencia |
| EJECUTADA | Se pagó totalmente el valor constituido |
| CANCELADA | Anulada por decisión administrativa |
| FENECIDA | Venció el plazo legal sin ejecutarse (saldo liberado) |

---

## 3. Arquitectura del Módulo

```
backend/apps/presupuestal/
├── infrastructure/
│   └── models/
│       └── reservas/
│           ├── __init__.py          # Exports
│           └── reserva_model.py     # Modelos principales
│
├── presentation/
│   ├── serializers/
│   │   └── reservas/
│   │       ├── __init__.py
│   │       └── reserva_serializers.py
│   │
│   ├── viewsets/
│   │   └── reservas/
│   │       ├── __init__.py
│   │       └── reserva_viewset.py
│   │
│   └── api/
│       └── reservas/
│           ├── __init__.py
│           └── urls.py
```

---

## 4. Modelos de Datos

### 4.1 ReservaPresupuestal

```python
class ReservaPresupuestal(models.Model):
    # Identificación
    numero_reserva    # RES-2025-0001 o CPP-2025-0001
    tipo_reserva      # RESERVA | CUENTA_PAGAR
    tipo_gasto        # FUNCIONAMIENTO | INVERSION | SERVICIO_DEUDA
    estado            # CONSTITUIDA | EN_EJECUCION | EJECUTADA | CANCELADA | FENECIDA
    
    # Relaciones
    empresa
    vigencia_origen      # Año que cierra (2025)
    vigencia_ejecucion   # Año siguiente (2026)
    rp_origen            # Solo para tipo RESERVA
    op_origen            # Solo para tipo CUENTA_PAGAR
    rubro
    
    # Valores
    valor_constituido    # Valor inicial al 31/dic
    valor_ejecutado      # Valor pagado
    valor_cancelado      # Valor anulado/fenecido
    
    # Fechas
    fecha_constitucion      # 31/dic del año que cierra
    fecha_limite_ejecucion  # Máximo 31/dic del año siguiente
    fecha_ejecucion         # Cuando se completa el pago
    fecha_cancelacion       # Cuando se cancela/fenece
```

### 4.2 MovimientoReserva

```python
class MovimientoReserva(models.Model):
    reserva
    tipo_movimiento  # EJECUCION | CANCELACION | FENECIMIENTO
    valor
    observacion
    pago_relacionado
    fecha
    usuario
```

### 4.3 Propiedades Calculadas

| Propiedad | Cálculo | Descripción |
|-----------|---------|-------------|
| `valor_pendiente` | constituido - ejecutado - cancelado | Saldo por ejecutar |
| `porcentaje_ejecucion` | (ejecutado / constituido) * 100 | % de avance |
| `esta_vencida` | fecha_actual > fecha_limite | Si venció el plazo |
| `dias_para_vencimiento` | fecha_limite - fecha_actual | Días restantes |

---

## 5. API Endpoints

### 5.1 Base URL

```
/api/v1/presupuestal/reservas/
```

### 5.2 Endpoints Disponibles

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/` | Listar reservas (con filtros) |
| GET | `/{id}/` | Detalle de reserva |
| POST | `/constituir/` | Proceso masivo de constitución |
| POST | `/{id}/ejecutar/` | Registrar pago de reserva |
| POST | `/{id}/cancelar/` | Cancelar reserva |
| POST | `/{id}/fenecer/` | Fenecer reserva vencida |
| POST | `/fenecer-vencidas/` | Proceso masivo de fenecimiento |
| GET | `/resumen/` | Resumen por vigencia |
| GET | `/validar-limites/` | Validar límites Art. 78 |

### 5.3 Parámetros de Filtrado

```
GET /api/v1/presupuestal/reservas/?tipo_reserva=RESERVA&estado=CONSTITUIDA&vigencia_ejecucion=2026&vencidas=true
```

| Parámetro | Valores | Descripción |
|-----------|---------|-------------|
| `tipo_reserva` | RESERVA, CUENTA_PAGAR | Tipo de rezago |
| `estado` | CONSTITUIDA, EN_EJECUCION, EJECUTADA, CANCELADA, FENECIDA | Estado actual |
| `vigencia_origen` | Año (ej: 2025) | Año de constitución |
| `vigencia_ejecucion` | Año (ej: 2026) | Año de ejecución |
| `tipo_gasto` | FUNCIONAMIENTO, INVERSION, SERVICIO_DEUDA | Clasificación |
| `vencidas` | true, false | Solo reservas vencidas |

---

## 6. Flujos de Trabajo

### 6.1 Constitución de Reservas (Cierre de Vigencia)

```mermaid
sequenceDiagram
    participant U as Usuario
    participant API as API Reservas
    participant RP as RPs
    participant OP as OPs
    participant DB as Base de Datos

    U->>API: POST /constituir/ {vigencia_cierre: 2025, vigencia_nueva: 2026}
    API->>RP: Buscar RPs con saldo pendiente
    API->>OP: Buscar OPs causadas con saldo pendiente
    
    loop Para cada RP con saldo
        API->>DB: Crear RESERVA_PRESUPUESTAL
    end
    
    loop Para cada OP con saldo
        API->>DB: Crear CUENTA_POR_PAGAR
    end
    
    API-->>U: Resumen: X reservas, Y cuentas por pagar
```

### 6.2 Ejecución de Reserva (Pago)

```mermaid
sequenceDiagram
    participant U as Usuario
    participant API as API Reservas
    participant R as Reserva
    participant M as Movimiento

    U->>API: POST /{id}/ejecutar/ {valor: 5000000}
    API->>R: Validar estado y saldo
    API->>R: Actualizar valor_ejecutado
    API->>R: Actualizar estado (EJECUTADA si saldo = 0)
    API->>M: Crear MovimientoReserva tipo EJECUCION
    API-->>U: Reserva actualizada
```

### 6.3 Fenecimiento Automático

```mermaid
sequenceDiagram
    participant S as Sistema/Scheduler
    participant API as API Reservas
    participant R as Reservas Vencidas
    participant Rubro as Rubros

    S->>API: POST /fenecer-vencidas/
    API->>R: Buscar reservas con fecha_limite < hoy
    
    loop Para cada reserva vencida
        API->>R: Marcar como FENECIDA
        API->>Rubro: Liberar saldo al disponible
    end
    
    API-->>S: Resumen: X fenecidas, $Y liberado
```

---

## 7. Validaciones

### 7.1 Validaciones de Negocio

| Validación | Descripción |
|------------|-------------|
| Vigencia ejecución > origen | La vigencia de ejecución debe ser posterior |
| Documento origen requerido | RESERVA requiere RP, CUENTA_PAGAR requiere OP |
| Fecha límite en vigencia ejecución | La fecha límite debe estar en el año de ejecución |
| Valor ejecución ≤ pendiente | No se puede ejecutar más del saldo disponible |
| Cancelación requiere justificación | Mínimo 10 caracteres de justificación |

### 7.2 Validación de Límites (Art. 78)

```python
# Endpoint: GET /validar-limites/?vigencia_origen=2025
{
    "funcionamiento": "15000000.00",
    "inversion": "45000000.00",
    "servicio_deuda": "0.00",
    "limite_funcionamiento": "20000000.00",  # 2% del presupuesto anterior
    "limite_inversion": "75000000.00",       # 15% del presupuesto inversión
    "cumple_limites": true
}
```

---

## 8. Ejemplos de Uso

### 8.1 Constituir Reservas al Cierre de Vigencia

```python
# Request
POST /api/v1/presupuestal/reservas/constituir/
Content-Type: application/json
Authorization: Bearer {token}

{
    "vigencia_cierre_id": 1,      # ID de vigencia 2025
    "vigencia_nueva_id": 2,        # ID de vigencia 2026
    "acto_administrativo_id": 5,   # Resolución de constitución
    "fecha_limite": "2026-12-31"   # Fecha límite de ejecución
}

# Response (201 Created)
{
    "mensaje": "Proceso de constitución completado",
    "resumen": {
        "reservas_creadas": 15,
        "cuentas_pagar_creadas": 8,
        "valor_reservas": "125000000.00",
        "valor_cuentas_pagar": "45000000.00",
        "valor_total": "170000000.00"
    },
    "reservas": [...],
    "cuentas_pagar": [...],
    "errores": []
}
```

### 8.2 Ejecutar una Reserva (Registrar Pago)

```python
# Request
POST /api/v1/presupuestal/reservas/42/ejecutar/
Content-Type: application/json
Authorization: Bearer {token}

{
    "valor": "5000000.00",
    "observacion": "Pago parcial factura 12345",
    "pago_id": 78  # ID del PagoPresupuestal relacionado
}

# Response (200 OK)
{
    "id": 42,
    "numero_reserva": "RES-2025-0042",
    "estado": "EN_EJECUCION",
    "valor_constituido": "15000000.00",
    "valor_ejecutado": "5000000.00",
    "valor_pendiente": "10000000.00",
    "porcentaje_ejecucion": "33.33"
}
```

### 8.3 Cancelar una Reserva

```python
# Request
POST /api/v1/presupuestal/reservas/42/cancelar/
Content-Type: application/json
Authorization: Bearer {token}

{
    "valor": "5000000.00",
    "justificacion": "El proveedor no cumplió con las especificaciones técnicas. Se inicia nuevo proceso de contratación."
}

# Response (200 OK)
{
    "id": 42,
    "numero_reserva": "RES-2025-0042",
    "estado": "CANCELADA",
    "valor_cancelado": "10000000.00",
    "valor_pendiente": "0.00"
}
```

### 8.4 Consultar Resumen de Reservas

```python
# Request
GET /api/v1/presupuestal/reservas/resumen/?vigencia_ejecucion=2026
Authorization: Bearer {token}

# Response (200 OK)
{
    "total_reservas": 45,
    "total_cuentas_pagar": 22,
    "valor_reservas": "350000000.00",
    "valor_cuentas_pagar": "125000000.00",
    "valor_total": "475000000.00",
    "constituidas": 40,
    "en_ejecucion": 15,
    "ejecutadas": 8,
    "canceladas": 2,
    "fenecidas": 2,
    "funcionamiento": "150000000.00",
    "inversion": "300000000.00",
    "servicio_deuda": "25000000.00"
}
```

---

## 📎 Referencias

- **Decreto 111 de 1996** - Estatuto Orgánico del Presupuesto
- **Decreto 115 de 1996** - Normas sobre elaboración del presupuesto
- **Resolución CGN 001 de 2022** - Marco normativo contable entidades gobierno
- [backend/apps/presupuestal/infrastructure/models/reservas/](backend/apps/presupuestal/infrastructure/models/reservas/) - Código fuente

---

*Documentación generada el 25 de enero de 2026 - GESPRECON v2.0*
