# AUDITORIA F4.11 — Limpieza Técnica: Módulo Nómina

> **Fecha:** 2026  
> **Fase:** F4.11 — Limpieza Técnica  
> **Módulo:** `apps/nomina`  
> **Restricciones:** sin migraciones, sin cambios en modelos, sin alterar lógica funcional

---

## Resumen Ejecutivo

La fase F4.11 realizó una **limpieza técnica profunda** del módulo `apps/nomina`,
eliminando código muerto, servicios deprecados y artefactos de arquitecturas anteriores.
Se eliminaron **9 archivos** con un total estimado de ~900 líneas de código inerte,
sin afectar ningún flujo funcional ni test existente.

| Categoría | Cantidad |
|-----------|----------|
| Archivos eliminados | 9 |
| LOC eliminadas (aprox.) | ~900 |
| `__init__.py` modificados | 0 (ninguno exportaba el código eliminado) |
| Tests rotos post-limpieza | 0 |
| Tests creados | 2 archivos, ~200 líneas |

---

## Archivos Eliminados

### Grupo 1 — Dead code absoluto (sin importadores)

| Archivo | Clase/Función | Razón |
|---------|--------------|-------|
| `domain/services/report_service.py` | `ReporteNominaService` | 0 imports en todo el proyecto; importa `LiquidacionEmpleado` (modelo inexistente) |
| `domain/calculos_nomina.py` | Funciones con `Decimal` | 0 imports externos; reemplazado completamente por `domain/services/calculos_nomina_service.py` |
| `domain/constants.py` *(archivo raíz, NO la carpeta)* | `PARAMETROS_2025` con `Decimal`, festivos legacy | 0 imports; Python da precedencia al paquete `domain/constants/` sobre el archivo |

### Grupo 2 — Servicios DEPRECATED con docstring explícita

| Archivo | Docstring | Reemplazante |
|---------|-----------|-------------|
| `application/services/documentos_nomina_service.py` | `"DEPRECATED – ... usar IntegracionPresupuestalNominaService"` | `application/services/integracion_presupuestal_service.py` |
| `application/use_cases/generar_documentos_nomina_use_case.py` | `"DEPRECATED – ... usar IntegracionPresupuestalNominaService"` | `application/services/integracion_presupuestal_service.py` |
| `application/strategies/estrategia_documentos_nomina.py` | `"DEPRECATED – este módulo está en desuso"` + `warnings.warn` | Integración directa via `IntegracionPresupuestalNominaService` |

### Grupo 3 — Use cases / servicios legados con imports rotos

| Archivo | Clase | Razón |
|---------|-------|-------|
| `application/use_cases/liquidar_nomina_use_case.py` | `LiquidarNominaUseCase` | DEPRECATED; emite `warnings.warn` al importar; usa `try/except ImportError` para modelos inexistentes (`periodo_model`, `contrato_model`, `liquidacion_model`, `novedad_model`) |
| `domain/services/retroactivo_service.py` | `CalculadoraRetroactivoService` | Comentario explícito: "código legado no invocado"; usa `LiquidacionEmpleado` inexistente; 0 consumidores activos |
| `domain/services/calculadora_service.py` | `CalculadoraNominaService` | Solo usado por `liquidar_nomina_use_case.py` y `retroactivo_service.py` (ambos también eliminados); nunca exportado por ningún `__init__.py` |

---

## Verificación de `__init__.py`

Se auditaron los siguientes archivos. **Ninguno requirió modificación** porque ninguno
exportaba los módulos eliminados:

| Archivo | Estado |
|---------|--------|
| `domain/services/__init__.py` | Solo exporta `calculos_nomina_service`, `deducciones_service`, `embargo_service` |
| `application/services/__init__.py` | No exporta `documentos_nomina_service` |
| `application/use_cases/__init__.py` | No exporta `liquidar_nomina_use_case` ni `generar_documentos_nomina_use_case` |
| `application/strategies/__init__.py` | Solo contiene docstring informativo; vacío |
| `domain/__init__.py` | Importa de `.constants` (carpeta paquete, no el archivo eliminado) |

---

## Deuda Técnica Residual (documentada, NO accionada en F4.11)

### DT-01: Stubs intencionales en `nomina_service.py`

7 métodos con `raise NotImplementedError` — pendientes de implementación futura:

| Línea | Método | Descripción |
|-------|--------|-------------|
| ~187 | `anular_periodo` | `AnularPeriodoUseCase` pendiente |
| ~272 | `reactivar_empleado` | Sin use case asociado aún |
| ~295 | `obtener_novedad` | Sin use case asociado aún |
| ~324 | `aprobar_novedad` | Sin use case asociado aún |
| ~328 | `rechazar_novedad` | Sin use case asociado aún |
| ~376 | `obtener_resumen_prestaciones` | Sin use case asociado aún |
| ~461 | `generar_certificado_ingresos_retenciones` | Sin use case asociado aún |

**Acción recomendada:** Implementar uno a uno en fases posteriores (F4.12+).

### DT-02: TODOs críticos pendientes

| Archivo | Línea | Descripción |
|---------|-------|-------------|
| `application/use_cases/calcular_nomina_use_case.py` | ~971 | `# TODO: integrar con historial de vacaciones` |
| `infrastructure/xml/firmador_xml.py` | ~341 | `# TODO: Encriptar en producción` — riesgo de seguridad |
| `infrastructure/contabilidad/punto_integracion_contable.py` | — | `TODO: Integrar con módulo contable cuando esté disponible (Q3 2026)` |
| `presentation/serializers/empleado_serializers.py` | ~452 | 3 clases `PersonaCargo*Serializer` con `pass` vacío (placeholder) |

> ⚠️ **Prioridad alta:** El TODO de `firmador_xml.py` debe resolverse antes de producción.

### DT-03: Grupos Legacy en `configuracion_rubros.py`

Los grupos `PRESTACIONES`, `PARAFISCALES` y `SEG_SOCIAL` están marcados como "Legacy v1"
pero siguen siendo referenciados por `integracion_presupuestal_service.py`.
**No eliminar** hasta que se actualice el servicio de integración.

### DT-04: Duplicación documentada (ya resuelta parcialmente)

- **Eliminado:** `domain/services/calculadora_service.py` (OOP + `Decimal`)
- **Activo:** `domain/services/calculos_nomina_service.py` (funcional + `int`)

La consolidación ya ocurrió; no hay deuda residual de duplicación en cálculos.

---

## Reemplazantes de los Módulos Eliminados

| Eliminado | Reemplazante activo |
|-----------|---------------------|
| `liquidar_nomina_use_case.py` | `AprobarPeriodoUseCase` en `application/use_cases/periodos_use_cases.py` |
| `documentos_nomina_service.py` | `IntegracionPresupuestalNominaService` en `application/services/integracion_presupuestal_service.py` |
| `generar_documentos_nomina_use_case.py` | `IntegracionPresupuestalNominaService` (ídem) |
| `estrategia_documentos_nomina.py` | Integración directa sin patrón Strategy |
| `calculadora_service.py` (OOP + Decimal) | `calculos_nomina_service.py` (funcional + int) |
| `retroactivo_service.py` | `EjecutarSimulacionRetroactivoUseCase` en `retroactivos_use_cases.py` |
| `report_service.py` | Use cases de reportes en `application/use_cases/reportes_use_cases.py` |
| `domain/calculos_nomina.py` | `domain/services/calculos_nomina_service.py` |
| `domain/constants.py` *(archivo)* | `domain/constants/` *(paquete, con `nomina_constants.py`)* |

---

## Tests Creados

### `tests/unit/test_f411_limpieza_puros.py`

- `TestArchivosEliminados` — 9 parametrizados: confirman que los archivos ya no existen
- `TestImportsDominioActivos` — 9 tests: módulos activos importan sin error
- `TestConstantesDominioSinCambios` — 4 tests: SMMLV, auxilio transporte, UVT correctos
- `TestFuncionesDominioHumo` — 8 tests: funciones de dominio devuelven tipos correctos
- `TestCalculosPrestacionesActivo` — 2 tests: `calculos_prestaciones.py` activo
- `TestDeudaTecnicaDocumentada` — 1 test: stubs de `NominaService` identificados

### `tests/integration/test_f411_limpieza_integracion.py`

- `TestModulosEliminadosNoImportables` — 7 parametrizados: `ModuleNotFoundError` esperado
- `TestModulosActivosSiguenImportables` — 5 tests: módulos reemplazantes importan OK
- `TestFlujoCreadurEmpleadoSinRotura` — 3 tests con DB: crear empleado, obtener, multi-tenant
- `TestCalculosNominaServiceSustituye` — 6 tests: `calculos_nomina_service` produce resultados correctos (suplanta a `calculadora_service`)
- `TestIntegracionPresupuestalSinRotura` — 1 test: `IntegracionPresupuestalNominaService` tiene los métodos clave

---

## Impacto en Métricas del Módulo

| Métrica | Antes F4.11 | Después F4.11 |
|---------|------------|---------------|
| Archivos `.py` en `apps/nomina` | N + 9 | N |
| LOC activas (aprox.) | — | -~900 LOC inerte |
| Archivos con `DeprecationWarning` | 3 | 0 |
| Importaciones circulares potenciales | Sí (legacy → legacy) | 0 |
| Modelos inexistentes referenciados | Sí (`LiquidacionEmpleado`) | 0 |

---

## Comandos de Verificación

```bash
# Ejecutar tests de F4.11 específicamente
python -m pytest apps/nomina/tests/unit/test_f411_limpieza_puros.py -v
python -m pytest apps/nomina/tests/integration/test_f411_limpieza_integracion.py -v

# Ejecutar suite completa sin regresiones
python -m pytest apps/nomina/ --reuse-db -q

# Confirmar que ningún __init__.py importa los módulos eliminados
grep -r "calculadora_service\|report_service\|retroactivo_service\|liquidar_nomina\|documentos_nomina_service\|generar_documentos_nomina\|estrategia_documentos_nomina" apps/nomina --include="__init__.py"
```

---

*Generado automáticamente durante F4.11 — Limpieza Técnica del módulo Nómina.*
