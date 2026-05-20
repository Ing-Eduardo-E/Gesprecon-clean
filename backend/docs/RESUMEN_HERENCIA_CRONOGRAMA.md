# Resumen Ejecutivo: Herencia de Cronogramas RP → OP

## Vista Rápida

Sistema de herencia automática de cronogramas de pagos desde Registros Presupuestales (RP) hacia Obligaciones Presupuestales (OP).

### Problema a Resolver
Actualmente, cuando se crea una OP desde un RP que tiene cronograma de pagos, no existe una forma automática de heredar el cronograma completo, lo que requiere configuración manual y puede generar inconsistencias.

### Solución
Implementar un sistema que replique automáticamente el cronograma del RP hacia la OP en el momento de su creación, manteniendo:
- ✅ Fechas de pago exactas
- ✅ Valores de cuotas precisos
- ✅ Descripciones y configuraciones
- ✅ Trazabilidad completa

---

## Componentes Principales

### 1. Nuevo Modelo: `CronogramaPagoOP`
```python
class CronogramaPagoOP(models.Model):
    op = ForeignKey(ObligacionPresupuestal)
    cuota_origen_rp = ForeignKey(CronogramaPago)  # Trazabilidad
    numero_cuota = PositiveIntegerField()
    valor_cuota = DecimalField()
    porcentaje_cuota = DecimalField()
    fecha_pago_programada = DateField()
    estado = CharField(choices=['PENDIENTE', 'PAGADA', 'VENCIDA', 'ANULADA'])
```

**Ubicación:** `backend/apps/presupuestal/infrastructure/models/op/cronograma_op_model.py`

### 2. Use Case: `HeredarCronogramaRPaOPUseCase`
```python
class HeredarCronogramaRPaOPUseCase:
    def ejecutar(self, input_dto: HeredarCronogramaInputDTO) -> HeredarCronogramaOutputDTO:
        # 1. Validar precondiciones
        # 2. Obtener cronograma del RP
        # 3. Crear cuotas heredadas
        # 4. Validar integridad
        # 5. Persistir cuotas
        # 6. Marcar OP como con cronograma heredado
```

**Ubicación:** `backend/apps/presupuestal/application/use_cases/obligaciones/heredar_cronograma_use_case.py`

### 3. API Endpoint
```http
POST /api/ops/cronogramas/heredar/
{
  "rp_id": 1,
  "op_id": 1,
  "heredar_fechas": true,
  "heredar_valores": true,
  "heredar_descripciones": true
}
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Cronograma heredado exitosamente: 12 cuotas",
  "data": {
    "op_id": 1,
    "total_cuotas": 12,
    "valor_total": "12000000.00",
    "cuotas": [...]
  }
}
```

---

## Validaciones Implementadas

| Regla | Descripción |
|-------|-------------|
| **R1** | El RP debe tener cronograma definido |
| **R2** | La OP no debe tener cronograma previo |
| **R3** | La OP debe pertenecer al RP |
| **R4** | La OP debe estar en estado ELABORADA |
| **R5** | Suma de cuotas = Valor total OP (±0.01) |
| **R6** | Números de cuota consecutivos desde 1 |
| **R7** | Fechas de pago cronológicas |
| **R8** | Valores de cuotas positivos |
| **R9** | Porcentajes suman 100% (±0.01) |
| **R10** | Cada cuota mantiene referencia a origen |

---

## Arquitectura (DDD)

```
┌─────────────────────────────────────────────────────────────┐
│                        DOMINIO                              │
├─────────────────────────────────────────────────────────────┤
│ • CronogramaPagoOPEntity                                    │
│ • ConfiguracionHerenciaCronograma (Value Object)           │
│ • CronogramaHerenciaValidator                              │
│ • ICronogramaPagoOPRepository (Interface)                  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      APLICACIÓN                             │
├─────────────────────────────────────────────────────────────┤
│ • HeredarCronogramaRPaOPUseCase                            │
│ • HeredarCronogramaInputDTO                                │
│ • HeredarCronogramaOutputDTO                               │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   INFRAESTRUCTURA                           │
├─────────────────────────────────────────────────────────────┤
│ • CronogramaPagoOP (Model)                                 │
│ • CronogramaPagoOPRepository                               │
│ • CronogramaPagoOPMapper                                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTACIÓN                             │
├─────────────────────────────────────────────────────────────┤
│ • CronogramaPagoOPSerializer                               │
│ • CronogramaPagoOPViewSet                                  │
│ • URLs: /api/ops/cronogramas/                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Frontend

### Componentes React

1. **`<TablaCronogramaOP />`**
   - Muestra cuotas heredadas en formato tabla
   - Indica estados (Pendiente, Pagada, Vencida)
   - Resalta cuotas vencidas

2. **`<ResumenCronogramaOP />`**
   - Tarjetas con estadísticas
   - Total cuotas, valor pagado, próxima cuota
   - Indicadores visuales

### Hook Custom
```typescript
const {
  cuotas,
  resumen,
  heredarCronograma,
  isHeredando
} = useCronogramaOP(opId);

// Heredar cronograma
heredarCronograma({ rp_id: 1, op_id: 1 });
```

---

## Base de Datos

### Nueva Tabla: `presupuestal_cronograma_pago_op`

```sql
CREATE TABLE presupuestal_cronograma_pago_op (
    id SERIAL PRIMARY KEY,
    op_id INT NOT NULL REFERENCES presupuestal_obligacion_presupuestal(id),
    cuota_origen_rp_id INT NOT NULL REFERENCES presupuestal_cronograma_pago(id),
    numero_cuota INT NOT NULL,
    valor_cuota DECIMAL(18,2) NOT NULL,
    porcentaje_cuota DECIMAL(5,2) NOT NULL,
    descripcion TEXT,
    fecha_pago_programada DATE NOT NULL,
    fecha_pago_real DATE,
    estado VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE',
    config_dias_laborales_snapshot JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    CONSTRAINT unique_op_cuota UNIQUE (op_id, numero_cuota)
);

CREATE INDEX idx_cronograma_op_op ON presupuestal_cronograma_pago_op(op_id, numero_cuota);
CREATE INDEX idx_cronograma_op_fecha ON presupuestal_cronograma_pago_op(fecha_pago_programada);
CREATE INDEX idx_cronograma_op_estado ON presupuestal_cronograma_pago_op(estado);
```

### Modificación a Tabla Existente
```sql
ALTER TABLE presupuestal_obligacion_presupuestal
ADD COLUMN tiene_cronograma_heredado BOOLEAN DEFAULT FALSE;
```

---

## Plan de Implementación (8 Semanas)

| Fase | Semana | Entregable |
|------|--------|------------|
| **1. Dominio** | 1 | Entidades, validadores, interfaces |
| **2. Aplicación** | 2 | Use cases, DTOs |
| **3. Infraestructura** | 3 | Modelos, repositorios, migraciones |
| **4. Presentación** | 4 | API, serializers, endpoints |
| **5. Frontend** | 5-6 | Componentes, servicios, hooks |
| **6. Testing** | 7 | Tests unitarios, integración, E2E |
| **7. Despliegue** | 8 | Staging → Producción |

---

## Flujo de Usuario

### Escenario: Crear OP con Cronograma Heredado

1. Usuario navega a **Crear Obligación Presupuestal**
2. Selecciona un RP que tiene cronograma de pagos
3. Sistema detecta cronograma y muestra checkbox "Heredar cronograma del RP"
4. Usuario marca la opción y completa formulario
5. Al guardar, sistema:
   - Crea la OP
   - Hereda automáticamente las 12 cuotas del cronograma
   - Valida que la suma de cuotas = valor total OP
   - Muestra confirmación con resumen
6. Usuario ve la OP con su cronograma heredado completo

---

## Beneficios

### Para el Negocio
- ✅ **Automatización:** Reduce tiempo de configuración manual
- ✅ **Consistencia:** Elimina errores de transcripción
- ✅ **Trazabilidad:** Mantiene historia completa de cronogramas
- ✅ **Auditoría:** Registro inmutable de herencias

### Técnicos
- ✅ **Escalable:** Soporta múltiples empresas y volúmenes grandes
- ✅ **Mantenible:** Arquitectura limpia (DDD + Clean Architecture)
- ✅ **Testeable:** Cobertura completa de tests
- ✅ **Extensible:** Fácil agregar nuevas validaciones

---

## Próximos Pasos

1. **Revisar y aprobar** esta especificación técnica
2. **Asignar recursos** al equipo de desarrollo
3. **Iniciar Fase 1** (Dominio) según plan de implementación
4. **Seguimiento semanal** del progreso por fases
5. **Demo incremental** al final de cada fase

---

## Referencias

📄 **Especificación Completa:** `backend/docs/ESPECIFICACION_HERENCIA_CRONOGRAMA_RP_OP.md`

📂 **Archivos a Crear:**
- `backend/apps/presupuestal/domain/entities/cronograma_pago_op_entity.py`
- `backend/apps/presupuestal/application/use_cases/obligaciones/heredar_cronograma_use_case.py`
- `backend/apps/presupuestal/infrastructure/models/op/cronograma_op_model.py`
- `backend/apps/presupuestal/presentation/api/op/cronograma_views.py`
- `frontend/src/modules/presupuestal/obligaciones/components/TablaCronogramaOP.tsx`

🧪 **Tests a Crear:**
- `backend/apps/presupuestal/tests/test_cronograma_herencia_validator.py`
- `backend/apps/presupuestal/tests/test_heredar_cronograma_use_case.py`
- `frontend/src/modules/presupuestal/obligaciones/__tests__/cronograma.e2e.test.ts`

---

## Contacto Técnico

Para dudas o aclaraciones sobre esta especificación, contactar al equipo de arquitectura del proyecto GESPRECON.

**Fecha de Especificación:** 2025-01-14
**Versión:** 1.0.0
**Estado:** ✅ Especificación Completa - Lista para Implementación
