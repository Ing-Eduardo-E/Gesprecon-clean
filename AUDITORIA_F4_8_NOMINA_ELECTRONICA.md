# Auditoría F4.8 — Nómina Electrónica DIAN

**Fecha:** 2026-05-23  
**Alcance:** `apps/nomina/application/services/nomina_electronica_service.py`, `apps/nomina/infrastructure/dian/`, `apps/nomina/infrastructure/models/nomina_electronica.py`  
**Rama:** `arquitectura/f4.8-nomina-electronica`  
**Restricción firme:** Sin migraciones, sin cambios en modelos, sin emisión de eventos reales a DIAN.

---

## Resumen ejecutivo

El módulo de nómina electrónica DIAN implementa correctamente la generación XML UBL 2.1, el protocolo SOAP con lxml.etree y el aislamiento multi-tenant. Sin embargo, se identificaron **3 hallazgos críticos/altos** que deben corregirse antes de activar el módulo en producción:

1. **H-01 (CRÍTICO)**: Race condition en consecutivo sin `select_for_update()`.
2. **H-02 (ALTO)**: `tipo_documento='nota_ajuste'` inválido en el modelo.
3. **H-03 (ALTO)**: `except Exception` dentro de `@transaction.atomic` produce `TransactionManagementError` ante errores de BD.

Los mecanismos de seguridad XML son correctos: SOAP se construye con lxml (sin interpolación de strings), el parser de respuestas DIAN usa `secure_parser` endurecido contra XXE, y todos los querysets filtran por `empresa_id`.

---

## Tabla de hallazgos

| ID   | Severidad | Archivo / Método                                 | Descripción breve                                          | Estado    |
|------|-----------|--------------------------------------------------|------------------------------------------------------------|-----------|
| H-01 | CRÍTICO   | `nomina_electronica.py` `ConsecutivoNominaElectronica.siguiente()` | Sin `select_for_update()` — race condition en concurrencia | Documentado |
| H-02 | ALTO      | `nomina_electronica_service.py` `generar_nota_ajuste()` | Usa `tipo_documento='nota_ajuste'` no válido en modelo | Documentado |
| H-03 | ALTO      | `nomina_electronica_service.py` `generar_documento()` | `except Exception` dentro de `@transaction.atomic` ante error de BD → `TransactionManagementError` | Documentado |
| H-04 | MEDIO     | `nomina_electronica_service.py` `generar_documento()` | Campo `xml_url` almacena XML completo (no URL) — nombre engañoso | Documentado |
| H-05 | MEDIO     | `generador_xml.py` `_agregar_nota_ajuste()` | Retorno silencioso si `documento_referencia` o `cune_referencia` es None — XML de nota inválido sin error | Documentado |
| H-06 | MEDIO     | `nomina_electronica.py` `ConfigNominaElectronica` | `certificado_password` almacenado en texto plano (CharField) | Documentado |
| H-07 | BAJO      | `nomina_electronica_service.py` `generar_documento()` | `estado='aplicada'` hardcodeado como string literal en `Novedad.objects.filter` | Documentado |
| H-08 | BAJO      | `nomina_electronica.py` `ConsecutivoNominaElectronica.siguiente()` | `self.save()` sin `update_fields` — escribe todos los campos | Documentado |
| G-01 | ✅ Bien   | `cliente_dian.py` `_construir_soap_request()` | SOAP construido con lxml.etree — sin riesgo de XML injection | Protegido |
| G-02 | ✅ Bien   | `cliente_dian.py` `_parsear_respuesta()` | Parser DIAN endurecido contra XXE (`resolve_entities=False, no_network=True`) | Protegido |
| G-03 | ✅ Bien   | Todos los ViewSets y servicios | Multi-tenant: todos los querysets filtran por `empresa_id` | Protegido |
| G-04 | ✅ Bien   | `generador_xml.py` | XML UBL generado con lxml.etree — sin f-strings en XML | Protegido |

---

## Detalle de hallazgos

### H-01 — CRÍTICO: Race condition en `ConsecutivoNominaElectronica.siguiente()` sin `select_for_update`

**Archivo:** `apps/nomina/infrastructure/models/nomina_electronica.py`

**Código actual:**
```python
def siguiente(self):
    """Incrementa y retorna el siguiente consecutivo"""
    self.consecutivo_actual += 1
    self.save()
    return self.consecutivo_actual
```

**Problema:** En un entorno con múltiples workers (Gunicorn con 4+ workers), dos solicitudes concurrentes pueden leer el mismo `consecutivo_actual`, ambas incrementarlo al mismo valor y guardar el mismo número. Esto viola la unicidad del número de documento DIAN y puede causar rechazo masivo de nóminas.

**Corrección recomendada:**
```python
from django.db import transaction

def siguiente(self) -> int:
    with transaction.atomic():
        obj = (
            ConsecutivoNominaElectronica.objects
            .select_for_update()
            .get(pk=self.pk)
        )
        obj.consecutivo_actual += 1
        obj.save(update_fields=['consecutivo_actual', 'updated_at'])
        self.consecutivo_actual = obj.consecutivo_actual
        return obj.consecutivo_actual
```

**Impacto en producción:** Documentos DIAN con número duplicado son rechazados permanentemente. No hay mecanismo de recuperación en la DIAN para número ya usado.

---

### H-02 — ALTO: `tipo_documento='nota_ajuste'` no está en los choices del modelo

**Archivo:** `apps/nomina/application/services/nomina_electronica_service.py`  
**Método:** `generar_nota_ajuste()`

**Código actual:**
```python
tipo_documento = 'nota_eliminacion' if tipo_nota == 'eliminacion' else 'nota_ajuste'
```

**Modelo real** (`DocumentoNominaElectronica.TipoDocumento`):
```python
NOMINA = 'nomina'
NOMINA_AJUSTE = 'nomina_ajuste'
NOTA_REEMPLAZO = 'nota_reemplazo'      # ← valor correcto
NOTA_ELIMINACION = 'nota_eliminacion'
```

**Problema:** `'nota_ajuste'` no es un valor válido. `full_clean()` falla silenciosamente en algunas versiones de Django con `CharField` que tiene `choices`, y en otras lanza `ValidationError`. El `DocumentoNominaElectronica` se crea con tipo incorrecto, causando reportes y filtros incorrectos.

**Corrección recomendada:**
```python
tipo_documento = (
    DocumentoNominaElectronica.TipoDocumento.NOTA_ELIMINACION
    if tipo_nota == 'eliminacion'
    else DocumentoNominaElectronica.TipoDocumento.NOTA_REEMPLAZO
)
```

---

### H-03 — ALTO: `except Exception` dentro de `@transaction.atomic` ante errores de BD

**Archivo:** `apps/nomina/application/services/nomina_electronica_service.py`  
**Método:** `generar_documento()`

**Código actual:**
```python
@transaction.atomic
def generar_documento(self, nomina_empleado, usuario=None, ...):
    try:
        # ... operaciones de BD ...
        doc = DocumentoNominaElectronica.objects.create(...)
        return ResultadoGeneracion(exitoso=True, ...)
    except Exception as e:
        logger.error(f"Error generando documento: {e}", exc_info=True)
        return ResultadoGeneracion(exitoso=False, errores=[str(e)])
```

**Problema:** Si una operación de BD lanza `IntegrityError` (p.ej. CUNE duplicado), PostgreSQL pone la transacción en estado `aborted`. El `except Exception` captura la excepción Python, pero la conexión sigue en estado abortado. Cualquier ORM call posterior en la misma request (incluso fuera de `generar_documento`) falla con:
```
TransactionManagementError: An error occurred in the current transaction.
You can't execute queries until the end of the 'atomic' block.
```

**Corrección recomendada:** Usar un savepoint interno para poder recuperarse:
```python
@transaction.atomic
def generar_documento(self, nomina_empleado, usuario=None, ...):
    try:
        sid = transaction.savepoint()
        # ... operaciones de BD ...
        transaction.savepoint_commit(sid)
        return ResultadoGeneracion(exitoso=True, ...)
    except Exception as e:
        transaction.savepoint_rollback(sid)
        logger.error(f"Error generando documento: {e}", exc_info=True)
        return ResultadoGeneracion(exitoso=False, errores=[str(e)])
```

---

### H-04 — MEDIO: `xml_url` almacena XML completo, no una URL

**Archivo:** `apps/nomina/infrastructure/models/nomina_electronica.py`

**Problema:** El campo `xml_url = models.TextField(blank=True, null=True)` tiene nombre que implica URL, pero el servicio almacena el contenido XML completo:
```python
xml_documento = generador.generar()  # string XML de varios KB
DocumentoNominaElectronica.objects.create(xml_url=xml_documento, ...)
```

**Impacto:** Ambigüedad en el código, potencial ineficiencia si los XMLs son grandes (decenas de KB por documento). Un campo llamado `xml_url` no debería almacenar contenido binario/texto grande.

**Recomendación:** Renombrar el campo a `xml_contenido` o `xml_raw` (requiere migración), o documentar explícitamente que el campo almacena contenido inline.

---

### H-05 — MEDIO: `_agregar_nota_ajuste()` retorna silenciosamente con datos incompletos

**Archivo:** `apps/nomina/infrastructure/dian/generador_xml.py`  
**Método:** `_agregar_nota_ajuste()`

**Código actual:**
```python
def _agregar_nota_ajuste(self, root):
    if not self.documento_referencia and not self.cune_referencia:
        return  # ← retorno silencioso
    # ... agrega elementos de referencia ...
```

**Problema:** Si se genera una nota sin documento de referencia, el XML producido no incluye los elementos `Reemplazar`/`Eliminar` requeridos por el Anexo Técnico DIAN v9. La DIAN rechaza el documento con error de validación de esquema.

**Corrección recomendada:** Lanzar `ValueError` con mensaje descriptivo en lugar de retornar silenciosamente.

---

### H-06 — MEDIO: `certificado_password` almacenado en texto plano

**Archivo:** `apps/nomina/infrastructure/models/nomina_electronica.py`

**Campo:**
```python
certificado_password = models.CharField(max_length=255, blank=True, null=True)
```

**Riesgo:** Cualquier acceso a la BD (backups, dumps, acceso por superadmin) expone la contraseña del certificado digital PKCS12. En producción, el certificado da acceso para firmar documentos fiscales a nombre de la empresa.

**Recomendación:** Usar cifrado simétrico en reposo con clave derivada del `SECRET_KEY` de Django, o externalizar a un gestor de secretos (HashiCorp Vault, AWS Secrets Manager).

---

### H-07 — BAJO: `estado='aplicada'` hardcodeado como string literal

**Archivo:** `apps/nomina/application/services/nomina_electronica_service.py`

**Código actual:**
```python
novedades = Novedad.objects.filter(
    empleado=nomina_empleado.empleado,
    ...
    estado='aplicada',  # ← string literal
)
```

**Recomendación:** Usar la constante del modelo:
```python
from apps.nomina.infrastructure.models import Novedad
estado=Novedad.EstadoNovedad.APLICADA
```

---

### H-08 — BAJO: `siguiente()` llama `save()` sin `update_fields`

**Archivo:** `apps/nomina/infrastructure/models/nomina_electronica.py`

**Código actual:**
```python
def siguiente(self):
    self.consecutivo_actual += 1
    self.save()  # ← escribe TODOS los campos
    return self.consecutivo_actual
```

**Problema:** Si el objeto en memoria tiene campos obsoletos (no recargados desde BD), `save()` sin `update_fields` puede sobrescribir cambios concurrentes en otros campos.

**Corrección recomendada:** `self.save(update_fields=['consecutivo_actual', 'updated_at'])` (combinado con la corrección H-01).

---

## Buenas prácticas confirmadas

### G-01: SOAP construido con lxml.etree (no f-strings)

`ClienteDIAN._construir_soap_request()` construye el envelope SOAP usando `etree.Element` y `etree.SubElement`. Los valores de los parámetros se asignan a `.text`, lo que hace que lxml escape automáticamente caracteres especiales (`<`, `>`, `&`, `"`, `'`). Esto previene XML injection y signature wrapping attacks.

### G-02: Parser de respuesta DIAN endurecido contra XXE

```python
secure_parser = etree.XMLParser(
    resolve_entities=False,
    no_network=True,
    huge_tree=False,
    load_dtd=False,
)
root = etree.fromstring(response.content, parser=secure_parser)
```

Previene: entidades externas (XXE), billion laughs (DoS), acceso de red en DTD.

### G-03: Aislamiento multi-tenant correcto

Todos los métodos de `NominaElectronicaService` filtran por `empresa_id`. Los modelos `ConfigNominaElectronica`, `ConsecutivoNominaElectronica` y `DocumentoNominaElectronica` tienen FK a `Empresa`. No se detectó riesgo de IDOR.

### G-04: XML UBL generado con lxml.etree

`GeneradorXMLNomina` construye el XML usando `etree.Element` y `etree.SubElement` a lo largo de todas las secciones. No se usa interpolación de strings para construir XML.

---

## Recomendaciones prioritizadas

| Prioridad | Hallazgo | Acción requerida antes de producción |
|-----------|----------|--------------------------------------|
| 1 (bloqueante) | H-01 | Añadir `select_for_update()` en `siguiente()` — bloquea numeración duplicada |
| 2 (bloqueante) | H-02 | Corregir `'nota_ajuste'` → `'nota_reemplazo'` en `generar_nota_ajuste()` |
| 3 (bloqueante) | H-03 | Añadir savepoint interno en `generar_documento()` para recuperación de errores BD |
| 4 (importante) | H-05 | `_agregar_nota_ajuste()` debe lanzar error en vez de retornar silenciosamente |
| 5 (importante) | H-06 | Encriptar `certificado_password` en reposo |
| 6 (menor) | H-04 | Renombrar campo o documentar que almacena contenido (requiere migración) |
| 7 (menor) | H-07 | Reemplazar string literal `'aplicada'` por constante del modelo |
| 8 (menor) | H-08 | Añadir `update_fields` en `siguiente().save()` |

---

## Cobertura de tests F4.8

| Archivo | Tests | Cobertura |
|---------|-------|-----------|
| `test_f48_nomina_electronica_puros.py` | ~30 tests | Service logic, XML generation, SOAP, firmador, dataclasses |
| `test_f48_nomina_electronica_integracion.py` | ~18 tests | Model CRUD, consecutivo, multi-tenant, documentos |

Los tests existentes en `test_nomina_electronica.py` cubren: `CalculadorCUNE`, `CatalogosDIAN`, `GeneradorXMLNomina` (estructura básica, nota, elementos) — **no se duplican**.

---

_Auditoría realizada en F4.8 — rama `arquitectura/f4.8-nomina-electronica`_
