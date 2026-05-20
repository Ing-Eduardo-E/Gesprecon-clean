# QA Backend Report — Integración Nómina↔Presupuestal↔Contabilidad

**Fecha:** 2026-03-16  
**Branch:** `nomina` (HEAD at d6774e8)  
**Commits evaluados:**
- `7453112` — feat(integracion): auto-causar OPs, modelo ComprobanteEgresoNomina y cuentas configurables
- `d6774e8` — feat(integracion): implementar brechas #3, #4 y #6 - fase 2

---

## 1. Resultados de Tests

| Métrica | Valor |
|---------|-------|
| Tests encontrados | 271 |
| ✅ Pasaron | 258 |
| ❌ Fallaron (FAIL) | 2 |
| 💥 Errores (ERROR) | 10 |
| ⏭️ Skipped | 1 |

**Resultado global:** FAILED (failures=2, errors=10)  
**Tiempo de ejecución:** 56.879s

---

## 2. Clasificación de Fallos

### PREEXISTING (2 errores de importación + 2 failures)

| # | Test | Tipo | Causa |
|---|------|------|-------|
| 1 | `apps.nomina.api` (ImportError) | ERROR | `No module named 'apps.nomina.api.views'` — la estructura fue refactoreada previamente, el `__init__.py` legacy importa módulos que ya no existen |
| 2 | `apps.nomina.application.serializers` (ImportError) | ERROR | `No module named 'apps.nomina.application.serializers.serializers'` — misma causa, refactoreo previo |
| 3 | `TestCatalogosDIAN.test_calcular_digito_verificacion` | FAIL | Bug preexistente en cálculo de dígito verificación NIT: `'8' != '0'` |
| 4 | `TestGeneradorXMLNomina.test_generar_xml_estructura_basica` | FAIL | Test busca comillas dobles en XML pero lxml genera comillas simples |

### ENVIRONMENT (8 errores)

| # | Tests | Tipo | Causa |
|---|-------|------|-------|
| 5-12 | 8 tests en `test_nomina_electronica` (TestCalculadorCUNE, TestClienteDIAN ×4, TestValidadorRespuestaDIAN ×3) | ERROR | `ModuleNotFoundError: No module named 'requests'` — dependencia `requests` no instalada en el venv |

### NEW (0)

**No se identificaron fallos introducidos por los commits de integración.**

---

## 3. Estado de Migraciones

```
contabilidad:
 [X] 0001 → 0010   (aplicadas)
 [ ] 0011_add_nomina_accounts_and_egreso_model    (pendiente en dev DB)
 [ ] 0012_add_comprobante_pago_pila                (pendiente en dev DB)
```

- Las migraciones 0011 y 0012 están **sin aplicar en la BD de desarrollo** (esperado, pues aún no se ha corrido `migrate` en dev).
- En la BD de tests se aplican correctamente sin errores.
- `nomina` y `presupuestal`: todas las migraciones aplicadas, sin pendientes.
- `python manage.py check` → **System check identified no issues (0 silenced).**

---

## 4. Verificación de Endpoints API

### `egresos-nomina/` — ComprobanteEgresoNominaViewSet ✅

- **Ruta:** `router.register(r'egresos-nomina', ...)` en `contabilidad/urls.py:64`
- **ViewSet:** `ComprobanteEgresoNominaViewSet` hereda de `ContabilidadBaseViewSet`
- **queryset:** `ComprobanteEgresoNomina.objects.select_related('periodo_nomina', 'comprobante_contable', 'pago_presupuestal').prefetch_related('detalles')`
- **Serializer:** `ComprobanteEgresoNominaSerializer` con nested `DetalleEgresoNominaSerializer`
- **Filtros:** `estado`, `fecha` | Búsqueda: `numero`, `concepto` | Ordenamiento: `fecha`, `numero`
- **Multi-tenant:** `get_queryset()` filtra por `empresa` del usuario ✅

### `pagos-pila/` — ComprobantePagoPILAViewSet ✅

- **Ruta:** `router.register(r'pagos-pila', ...)` en `contabilidad/urls.py:65`
- **ViewSet:** `ComprobantePagoPILAViewSet` hereda de `ContabilidadBaseViewSet`
- **queryset:** `ComprobantePagoPILA.objects.select_related('periodo_nomina', 'comprobante_contable', 'pago_presupuestal').prefetch_related('detalles_empleado')`
- **Serializer:** `ComprobantePagoPILASerializer` con nested `DetalleEmpleadoPILASerializer`
- **Filtros:** `estado`, `periodo_cotizacion` | Búsqueda: `numero`, `numero_planilla` | Ordenamiento: `fecha_liquidacion`, `numero`
- **Multi-tenant:** `get_queryset()` filtra por `empresa` del usuario ✅

---

## 5. Verificación del Flujo de Datos

### `orquestar_post_aprobacion()` ✅

**Ubicación:** `backend/apps/nomina/application/services/integracion_presupuestal_service.py`

**Cadena de ejecución verificada:**

```
orquestar_post_aprobacion(periodo, usuario, fecha_expedicion)
  │
  ├── 1. generar_op_y_pp(periodo, usuario, fecha_expedicion)
  │       ├── certificar_documentos_nomina()  → CDP CERTIFICADO, RP EXPEDIDO
  │       ├── Para cada RP:
  │       │   ├── Crear OP (ELABORADA) + detalles rubro
  │       │   ├── op.causar(usuario) → CAUSADA + signal contable
  │       │   ├── Crear PP (ELABORADO) + detalles rubro
  │       │   └── pp.confirmar_pago(usuario) → PAGADO + signal contable
  │       └── Return ResultadoOPPP(ops, pps, advertencias)
  │
  ├── 2. _generar_comprobante_egreso(periodo, usuario, pps)
  │       ├── Crear ComprobanteEgresoNomina
  │       ├── Para cada NominaEmpleado:
  │       │   ├── DetalleEgresoNomina(DEVENGADO)
  │       │   ├── DetalleEgresoNomina(DEDUCCION)
  │       │   └── DetalleEgresoNomina(APORTE_PATRONAL)
  │       └── Actualizar totales (devengados, deducciones, neto)
  │
  └── 3. GeneradorComprobantePILA.generar(periodo, usuario, pp_pila)
          ├── Crear ComprobantePagoPILA
          ├── Para cada NominaEmpleado:
          │   └── DetalleEmpleadoPILA (IBC, aportes, parafiscales)
          └── Actualizar totales (salud, pensión, ARL, parafiscales)
```

**Verificaciones de robustez:**

| Aspecto | Estado |
|---------|--------|
| `@transaction.atomic` en orquestar_post_aprobacion | ✅ |
| `@transaction.atomic` en generar_op_y_pp | ✅ |
| `@transaction.atomic` en GeneradorComprobantePILA.generar | ✅ |
| Excepciones capturadas con try/except en paso 2 | ✅ |
| Excepciones capturadas con try/except en paso 3 | ✅ |
| Excepciones capturadas en op.causar() | ✅ |
| Excepciones capturadas en pp.confirmar_pago() | ✅ |
| Logging de warnings en cada except | ✅ |
| Advertencias acumuladas y retornadas | ✅ |
| Verificación de duplicados (existente check) en egreso | ✅ |
| Verificación de duplicados (existente check) en PILA | ✅ |
| Selección correcta de PP para PILA (segunda PP si existe) | ✅ |
| Import lazy de GeneradorComprobantePILA (evita circular) | ✅ |

---

## 6. Fixes Aplicados

**Ninguno.** No se identificaron fallos NEW que requieran corrección.

---

## 7. Resumen Ejecutivo

| Verificación | Estado |
|-------------|--------|
| Tests ejecutados (271) | ✅ Completados |
| Fallos NEW por integración | ✅ 0 encontrados |
| Migraciones (0011, 0012) | ✅ Se aplican correctamente en test DB |
| `django check` | ✅ 0 issues |
| Endpoint `egresos-nomina/` | ✅ Configurado correctamente |
| Endpoint `pagos-pila/` | ✅ Configurado correctamente |
| Flujo `orquestar_post_aprobacion()` | ✅ Cadena correcta con manejo de errores |
| Commit de fixes | ⏭️ No necesario |

### Fallos preexistentes pendientes de resolución (no bloqueantes):
1. **2 ImportErrors** en `apps.nomina.api` y `apps.nomina.application.serializers` — legacy `__init__.py` con imports rotos post-refactoreo
2. **8 ModuleNotFoundError** — falta `pip install requests` en el venv
3. **2 FAIL** en tests de nómina electrónica — bugs de lógica DV y formato XML
