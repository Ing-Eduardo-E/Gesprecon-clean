# BPIN Completo: Código, Producto/Meta en Rubros de Inversión
**Fecha:** 2026-04-18  
**Módulo:** Presupuestal  
**Estado:** Aprobado para implementación

---

## Contexto y problema

El sistema Gesprecon actualmente almacena `codigo_bpin` y `nombre_bpin` como texto libre en el modelo `CertificadoDisponibilidadPresupuestal`. Esto tiene tres problemas:

1. El BPIN no está vinculado al rubro presupuestal — la fuente de verdad correcta
2. No hay campos para `producto_meta`, `unidad_medida` ni `meta_fisica` (indicadores de resultado)
3. No hay mecanismo de importación masiva desde CSV/Excel del DNP

El árbol de rubros presupuestales **ya representa** la jerarquía Programa → Subprograma (nodos tipo `A`). El BPIN aplica a las cuentas finales (tipo `C`, naturaleza `I`) de ese árbol.

---

## Alcance

- **Solo aplica a:** Rubros tipo `C` (cuenta final), naturaleza `I` (inversión)
- **Solo valida en:** Empresas con `subtipo_entidad in ('ALCALDIA', 'GOBERNACION')`
- **No afecta:** Concejos, Personerías, EICE — para ellos BPIN es invisible

---

## Arquitectura: Enfoque elegido

**BPIN como metadata del `RubroPresupuestal`**, no como catálogo separado.

Justificación: La jerarquía Programa/Subprograma ya existe en el árbol de rubros. Crear modelos `CategoriaBPIN` + `ProyectoBPIN` duplicaría estructura ya presente. El BPIN code pertenece a la cuenta final de inversión, no al documento CDP.

---

## Diseño de datos

### 1. Cambios en `RubroPresupuestal`

**Archivo:** `apps/presupuestal/infrastructure/models/rubro.py`

Agregar 4 campos nuevos (solo significativos cuando `tipo='C'` y el rubro es de inversión).

Agregar también una propiedad helper para detectar inversión (la codebase actual usa prefijo de `codigo_completo`):

```python
@property
def es_inversion(self) -> bool:
    return (self.codigo_completo.startswith('2.2') or
            self.codigo_completo.startswith('23'))
```

Campos nuevos:

```python
codigo_bpin   = models.CharField(max_length=50, blank=True, null=True,
                    verbose_name='Código BPIN',
                    help_text='Banco de Proyectos de Inversión Nacional - DNP')
producto_meta = models.CharField(max_length=500, blank=True, null=True,
                    verbose_name='Producto / Meta',
                    help_text='Descripción del producto o meta física del proyecto')
unidad_medida = models.CharField(max_length=50, blank=True, null=True,
                    verbose_name='Unidad de Medida',
                    help_text='Ej: Niños, km, m², unidades')
meta_fisica   = models.DecimalField(max_digits=14, decimal_places=2,
                    null=True, blank=True,
                    verbose_name='Meta Física',
                    help_text='Cantidad numérica de la meta del producto')
```

### 2. Cambios en `CertificadoDisponibilidadPresupuestal`

**Archivo:** `apps/presupuestal/infrastructure/models/cdp/cdp_model.py`

- **Eliminar:** `codigo_bpin` (CharField) y `nombre_bpin` (CharField)
- El serializer expondrá `bpin_info` como objeto derivado del rubro seleccionado

### 3. `RegistroPresupuestal`

Sin cambios de modelo. El RP lee BPIN desde `rubro` vía la cadena `RP → RPDetalleCDP → CDP → rubro`.

### 4. Propiedad helper en `Empresa`

**Archivo:** `apps/comun/models/empresa.py`

```python
@property
def usa_bpin(self) -> bool:
    return self.subtipo_entidad in ('ALCALDIA', 'GOBERNACION')
```

---

## API

### Endpoint de gestión BPIN en rubros

```
PATCH /api/presupuestal/rubros/{id}/bpin/
Permiso: presupuesto.aprobar
Body: {
  "codigo_bpin": "2025-0234-000000",
  "producto_meta": "1.500 niños atendidos por año",
  "unidad_medida": "Niños",
  "meta_fisica": 1500.00
}
Response: { rubro actualizado con campos bpin }
```

Restricción: solo acepta rubros con `tipo='C'` y `naturaleza='I'`.

### Endpoint de listado para gestión

```
GET /api/presupuestal/rubros/?naturaleza=I&tipo=C&empresa={id}
```

Reutiliza el ViewSet existente con filtros adicionales.

### Serializer CDP — campo derivado

El serializer de CDP expone un campo `bpin_info` read-only:

```python
bpin_info = serializers.SerializerMethodField()

def get_bpin_info(self, obj):
    rubro = obj.rubro
    if not rubro or rubro.naturaleza != 'I':
        return None
    return {
        'codigo_bpin': rubro.codigo_bpin,
        'producto_meta': rubro.producto_meta,
        'unidad_medida': rubro.unidad_medida,
        'meta_fisica': str(rubro.meta_fisica) if rubro.meta_fisica else None,
    }
```

### Validación en serializer CDP

```python
def validate(self, data):
    empresa = self.context['request'].user.empresa
    rubro = data.get('rubro') or self.instance.rubro
    if empresa.usa_bpin and rubro and rubro.es_inversion:
        if not rubro.codigo_bpin:
            raise serializers.ValidationError(
                {'rubro': 'El rubro de inversión no tiene código BPIN asignado. '
                          'Configúrelo antes de crear el CDP.'}
            )
    return data
```

---

## Importación masiva

### Comando de gestión

```
python manage.py importar_bpin_csv --file bpin_2025.csv --empresa 1
```

### Formato CSV esperado

```csv
codigo_rubro,codigo_bpin,producto_meta,unidad_medida,meta_fisica
3.1.1.01.01.001.01,2025-0234-000001,Niños con alimentación escolar,Niños,1500
3.1.1.02.01.001.01,2025-0234-000002,km de vías construidas,km,12.5
```

### Lógica del comando

1. Validar que el archivo existe y tiene las columnas requeridas
2. Por cada fila: buscar `RubroPresupuestal` por `codigo` y `empresa`
3. Verificar `tipo='C'` y `naturaleza='I'` — omitir con warning si no cumple
4. Actualizar campos BPIN — no crear rubros nuevos
5. Reportar: N actualizados, M omitidos, K errores

---

## Frontend

### `CDPFormDatos.tsx`

- **Eliminar** inputs de texto `codigo_bpin` y `nombre_bpin`
- **Agregar** tarjeta BPIN read-only que aparece al seleccionar rubro de inversión:

```
┌─────────────────────────────────────────────┐
│ 🏗 Proyecto BPIN                             │
│ Código: 2025-0234-000001                    │
│ Producto: Niños con alimentación escolar     │
│ Meta: 1.500 Niños                           │
└─────────────────────────────────────────────┘
```

- Si rubro naturaleza `I` sin `codigo_bpin` y empresa usa BPIN → advertencia amarilla:
  `"⚠ Este rubro no tiene BPIN asignado. Configure el BPIN antes de continuar."`
- Si empresa no usa BPIN → no muestra nada (invisible para Concejos, EICE, etc.)

### `CDPDetalleContent.tsx`

- Sección BPIN colapsable si `rubro.es_inversion === true (codigo_completo starts with '2.2' or '23')` y hay `bpin_info` en la respuesta

### Vista RP

- Panel informativo read-only con BPIN del rubro del CDP vinculado
- Etiquetado "Proyecto de Inversión BPIN" — sin edición (el BPIN es propiedad del rubro)

### Nueva vista admin: Gestión BPIN

**Ruta:** `/presupuestal/rubros/bpin`

- Tabla de rubros inversión (tipo C, naturaleza I) con columnas: Código Rubro, Nombre, Código BPIN, Producto/Meta, Unidad, Meta Física
- Edición inline por fila
- Botón "Importar CSV" → upload + preview + confirmar
- Solo visible para empresas con `usa_bpin = true`

---

## Migración de datos

### Migration #1: Agregar campos a RubroPresupuestal

```python
migrations.AddField('RubroPresupuestal', 'codigo_bpin', ...)
migrations.AddField('RubroPresupuestal', 'producto_meta', ...)
migrations.AddField('RubroPresupuestal', 'unidad_medida', ...)
migrations.AddField('RubroPresupuestal', 'meta_fisica', ...)
```

### Migration #2: Data migration — mover BPIN de CDP a Rubro

```python
def mover_bpin_a_rubros(apps, schema_editor):
    CDP = apps.get_model('presupuestal', 'CertificadoDisponibilidadPresupuestal')
    Rubro = apps.get_model('presupuestal', 'RubroPresupuestal')
    for cdp in CDP.objects.exclude(codigo_bpin='').exclude(codigo_bpin__isnull=True):
        rubro = cdp.rubro
        if rubro and not rubro.codigo_bpin:
            rubro.codigo_bpin = cdp.codigo_bpin
            rubro.save(update_fields=['codigo_bpin'])
```

### Migration #3: Eliminar campos de CDP

```python
migrations.RemoveField('CertificadoDisponibilidadPresupuestal', 'codigo_bpin')
migrations.RemoveField('CertificadoDisponibilidadPresupuestal', 'nombre_bpin')
```

---

## Orden de implementación

1. `RubroPresupuestal` — agregar 4 campos + migration #1
2. `Empresa.usa_bpin` — property
3. Data migration CDP → Rubro (#2 y #3)
4. Serializer CDP — eliminar campos, agregar `bpin_info` + validación
5. Endpoint `PATCH rubros/{id}/bpin/`
6. Comando `importar_bpin_csv`
7. Frontend: limpiar `CDPFormDatos`, agregar tarjeta BPIN
8. Frontend: vista Gestión BPIN
9. Frontend: display en RP y CDP detalle

---

## Lo que queda fuera de este spec (próximo plan)

- Integración con **SUIFP** (Sistema Unificado de Inversiones y Finanzas Públicas del DNP)
- Sincronización automática de proyectos BPIN vía API DNP
- Reportes de ejecución de inversión por proyecto BPIN para informes de gestión

---

## Archivos que se modifican

| Archivo | Cambio |
|---|---|
| `apps/presupuestal/infrastructure/models/rubro.py` | +4 campos BPIN |
| `apps/comun/models/empresa.py` | +propiedad `usa_bpin` |
| `apps/presupuestal/infrastructure/models/cdp/cdp_model.py` | -2 campos texto |
| `apps/presupuestal/presentation/serializers/cdp/cdp_serializers.py` | +bpin_info, +validación, -campos |
| `apps/presupuestal/presentation/viewsets/cdp/cdp_viewset.py` | sin cambios |
| `apps/presupuestal/presentation/api/rubros/views.py` | +acción bpin |
| `apps/presupuestal/management/commands/importar_bpin_csv.py` | NUEVO |
| `apps/presupuestal/migrations/0042_*.py` | NUEVO x3 |
| `frontend/.../disponibilidades/components/CDPFormDatos.tsx` | -inputs, +tarjeta |
| `frontend/.../disponibilidades/components/CDPDetalleContent.tsx` | +sección BPIN |
| `frontend/.../rubros/components/GestionBPIN.tsx` | NUEVO |
| `frontend/.../rubros/services/rubrosBpinService.ts` | NUEVO |
