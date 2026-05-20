# AUDITORÍA F4.10 — Reportes y Exportadores del Módulo Nómina

**Fecha:** 2026-06-16  
**Estado:** CORREGIDO  
**Archivos auditados:**
- `backend/apps/nomina/application/use_cases/reportes_use_cases.py`
- `backend/apps/nomina/application/services/nomina_service.py`
- `backend/apps/nomina/domain/services/report_service.py`

---

## Resumen ejecutivo

Se auditaron todos los use cases de generación de reportes y exportadores del módulo de nómina. Se identificaron 6 hallazgos (1 crítico, 3 altos/medios, 2 documentados). Los hallazgos críticos y altos fueron corregidos antes de este commit. Los restantes se documentan como deuda técnica.

---

## Hallazgos

### H-01 — IDOR + TypeError en constructores (CRÍTICO) — ✅ CORREGIDO

**Descripción:** Los 6 use cases de reportes tenían constructores con firma incompleta. Ninguno aceptaba `empresa_id` como parámetro. Esto provocaba dos problemas simultáneos:

1. **TypeError en tiempo de ejecución**: `NominaService` ya pasaba `empresa_id` como primer argumento, pero los constructores no lo declaraban → `TypeError: __init__() takes 2 positional arguments but 3 were given`.
2. **IDOR potencial**: Los queries leían objetos por PK (`NominaEmpleado.objects.get(pk=...)`) sin filtrar por `empresa`. Un atacante con un ID válido de otro tenant podría haber accedido a datos de nómina ajenos.

**Constructores ANTES (vulnerables):**
```python
class GenerarDesprendibleUseCase:
    def __init__(self, nomina_id: int): ...
    # query: .get(pk=self.nomina_id)  # ← sin filtro tenant

class GenerarArchivoPILAUseCase:
    def __init__(self, periodo_id: int): ...

class GenerarArchivoBancarioUseCase:
    def __init__(self, periodo_id: int, formato: str = 'csv'): ...

class GenerarArchivoAsopagosUseCase:
    def __init__(self, periodo_id: int, formato: str = 'plano'): ...

class GenerarReporteResumenUseCase:
    def __init__(self, periodo_id: int): ...

class GenerarReporteEmpleadosExcelUseCase:
    def __init__(self, periodo_id: int): ...
```

**Constructores DESPUÉS (protegidos):**
```python
class GenerarDesprendibleUseCase:
    def __init__(self, empresa_id: int, nomina_id: int): ...
    # query: .get(pk=self.nomina_id, periodo__empresa_id=self.empresa_id)

class GenerarArchivoPILAUseCase:
    def __init__(self, empresa_id: int, periodo_id: int): ...
    # query: .get(pk=self.periodo_id, empresa_id=self.empresa_id)

class GenerarArchivoBancarioUseCase:
    def __init__(self, empresa_id: int, periodo_id: int, formato: str = 'csv'): ...

class GenerarArchivoAsopagosUseCase:
    def __init__(self, empresa_id: int, periodo_id: int, formato: str = 'plano'): ...

class GenerarReporteResumenUseCase:
    def __init__(self, empresa_id: int, periodo_id: int): ...

class GenerarReporteEmpleadosExcelUseCase:
    def __init__(self, empresa_id: int, periodo_id: int): ...
```

**Archivos modificados:**
- `reportes_use_cases.py` — todos los constructores y queries
- `nomina_service.py` — `generar_desprendible()` ahora pasa `self.empresa_id`

**Severidad:** CRÍTICA (IDOR + error en runtime)  
**Riesgo OWASP:** A01:2021 – Broken Access Control

---

### H-02 — Float en cálculo de intereses de cesantías (ALTO) — ✅ CORREGIDO

**Descripción:** `GenerarReporteResumenUseCase.ejecutar()` calculaba los intereses de cesantías usando un literal `float`:

```python
# ANTES (incorrecto):
intereses_cesantias = int((base_prest / 12) * 0.12 / 12 * meses)
```

El operando `0.12` es un `float` binario. En Python, `Decimal / float` convierte el `Decimal` a `float` antes de la operación, perdiendo precisión y violando la norma CLAUDE.md que prohíbe floats en cálculos monetarios.

**Corrección:**
```python
# DESPUÉS (correcto):
intereses_cesantias = int((base_prest_d / 12) * Decimal('0.12') / 12 * meses)
```

**Archivos modificados:** `reportes_use_cases.py`

**Severidad:** ALTA (error de precisión monetaria, viola normativa interna)

---

### H-03 — N+1 potencial en GenerarReporteResumenUseCase (MEDIO) — 📝 DOCUMENTADO

**Descripción:** El método `ejecutar()` de `GenerarReporteResumenUseCase` itera sobre `nominas` y accede a `nomina.empleado` sin un `prefetch_related('nominas__empleado')` explícito. Si bien el QuerySet usa `select_related` para el periodo, las nóminas se consultan por separado con `filter(periodo=self.periodo)` sin precarga de la FK `empleado`.

**Impacto:** En periodos con >100 empleados, esto puede generar 1 query adicional por empleado (N+1). Para un periodo típico de 200 empleados: ~200 queries extra.

**Recomendación:** Agregar `.select_related('empleado', 'empleado__beneficiario')` al queryset de nóminas en `ejecutar()`.

**Estado:** Deuda técnica documentada. No bloqueante para esta entrega. Se incluye en backlog F4.x.

---

### H-04 — Neto calculado incorrectamente en archivos bancarios (MEDIO) — 📝 DOCUMENTADO

**Descripción:** `GenerarArchivoBancarioUseCase` usa `nomina.neto_pagar` como el valor a transferir. Sin embargo, algunas entidades públicas deben descontar del transferido bancario ciertos descuentos de libranza o embargos pagaderos directamente a terceros (no a la cuenta del empleado). El campo `neto_pagar` incluye todos los descuentos, incluidos los que no van a la cuenta bancaria del empleado.

**Impacto:** Posible diferencia entre el valor transferido bancariamente y el neto real para cuentas con libranzas.

**Estado:** Requiere revisión funcional con el cliente. Deuda documentada. El comportamiento actual usa `neto_pagar` de manera consistente con el resto del sistema.

---

### H-05 — datetime.now() sin timezone en GenerarArchivoAsopagosUseCase (ALTO) — ✅ CORREGIDO

**Descripción:** El método `ejecutar()` de `GenerarArchivoAsopagosUseCase` usaba `datetime.now()` para obtener la fecha de proceso del encabezado del archivo:

```python
# ANTES (incorrecto):
fecha_proceso = datetime.now().strftime('%Y%m%d')
```

`datetime.now()` devuelve un objeto naive (sin timezone). En producción con Django y `USE_TZ=True`, esto genera inconsistencias en la fecha si el servidor corre en zona horaria diferente a Colombia (UTC-5).

**Corrección:**
```python
# DESPUÉS (correcto):
from django.utils import timezone as tz
fecha_proceso = tz.now().strftime('%Y%m%d')
```

**Archivos modificados:** `reportes_use_cases.py`

**Severidad:** ALTA (error de datetime sin timezone en archivo financiero)

---

### H-06 — report_service.py es código legacy sin mantenimiento (BAJO) — 📝 DOCUMENTADO

**Descripción:** El archivo `backend/apps/nomina/domain/services/report_service.py` (86 líneas) contiene una implementación alternativa de generación de PDF que:

- Usa `canvas.Canvas` (ReportLab bajo nivel) en lugar del `SimpleDocTemplate + Platypus` de `reportes_use_cases.py`
- Referencia `LiquidacionEmpleado` (modelo obsoleto, no existe en el ORM actual)
- No filtra por tenant (`empresa_id`)
- No está referenciado por ningún ViewSet ni URL activa

**Estado:** Código muerto/legacy. No representa riesgo activo porque ningún endpoint lo invoca. Se recomienda eliminarlo en una tarea de limpieza futura.

**Riesgo si se activa sin corregir:** IDOR (no filtra tenant) + NameError (modelo `LiquidacionEmpleado` no existe).

---

## Archivos modificados

| Archivo | Cambios |
|---------|---------|
| `backend/apps/nomina/application/use_cases/reportes_use_cases.py` | H-01: `empresa_id` en 6 constructores + queries; H-02: float → Decimal; H-05: `tz.now()`; import `ROUND_HALF_UP` eliminado (no utilizado) |
| `backend/apps/nomina/application/services/nomina_service.py` | H-01: `generar_desprendible()` pasa `self.empresa_id`; `generar_reporte_empleados_excel()` extrae y valida `periodo_id`; import `ValidationError` añadido |

## Archivos de tests añadidos

| Archivo | Descripción |
|---------|-------------|
| `backend/apps/nomina/tests/unit/test_f410_reportes_puros.py` | Tests unitarios puros (SimpleTestCase + mocks): constructores, regresiones H-01..H-05, firewall del service |
| `backend/apps/nomina/tests/integration/test_f410_reportes_integracion.py` | Tests de integración con BD real: PDF magic bytes, multi-tenant aislamiento, formatos CSV/plano, claves de resumen |

---

## Matriz de riesgo

| ID | Descripción | Severidad | Estado |
|----|-------------|-----------|--------|
| H-01 | IDOR + TypeError: empresa_id faltante en 6 constructores | CRÍTICA | ✅ Corregido |
| H-02 | Float en cálculo de intereses de cesantías | ALTA | ✅ Corregido |
| H-03 | N+1 en GenerarReporteResumenUseCase | MEDIA | 📝 Backlog |
| H-04 | Neto bancario no excluye libranzas a terceros | MEDIA | 📝 Backlog (validar con cliente) |
| H-05 | datetime.now() sin timezone en ASOPAGOS | ALTA | ✅ Corregido |
| H-06 | report_service.py legacy sin tenant ni modelo válido | BAJA | 📝 Eliminar en limpieza futura |

---

*Auditoría realizada como parte de la tarea F4.10 — Reportes y Exportadores del módulo Nómina.*
