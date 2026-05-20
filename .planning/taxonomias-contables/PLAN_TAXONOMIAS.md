# Plan de Implementación: Módulo de Taxonomías Contables — Gesprecon

> Creado: 2026-04-16 | Revisado: 2026-04-16 (post-análisis xbrl-generator)
> Rama base: `nomina`  
> Módulo: `contabilidad`

---

## Corrección fundamental al enfoque original

### El paradigma que estaba mal

El plan original proponía construir XBRL desde cero generando XML con namespaces. **Eso no es cómo funciona la SSPD.**

La SSPD usa **XBRL Express** — software que recibe un ZIP con 4 archivos y lo convierte. Existe en `I:\Proyectos2025\xbrl-generator` una aplicación (Next.js + TypeScript) que ya resolvió completamente este problema para Excel como fuente de datos.

### Flujo correcto (validado por xbrl-generator)

```
Fuente de datos (PUC balances)
        ↓
Calcular saldos por prefijo PUC → filtrar LibroMayor/AsientoContable
        ↓
Llenar plantilla oficial XLSX de SSPD con openpyxl
        ↓
ZIP con 4 archivos (xlsx + xbrlt + xml + xbrl)
        ↓
Usuario sube ZIP a XBRL Express → XBRL final certificable
```

### Lo que xbrl-generator aporta a Gesprecon

| Recurso | Ubicación en xbrl-generator | Uso en Gesprecon |
|---------|----------------------------|------------------|
| **Plantillas oficiales R414** | `app/public/templates/r414/*.xlsx,.xbrlt,.xml,.xbrl` | Copiar a Gesprecon |
| **Plantillas IFE** | `app/public/templates/ife/*.xbrlt,.xbrl` | Copiar a Gesprecon |
| **Mapeos ESF R414** | `r414/mappings/esfMappings.ts` | Portar a Python dict |
| **Mapeos ER R414** | `r414/mappings/erMappings.ts` | Portar a Python dict |
| **Mapeos PPE R414** | `r414/mappings/ppeMappings.ts` | Portar a Python dict |
| **Mapeos FC01** | `r414/mappings/fc01Mappings.ts` | Portar a Python dict |
| **Lógica suma con exclusiones** | `shared/baseTemplateService.ts → sumAccountsByPrefix()` | Reimplementar en Python |
| **Distribución por servicio** | `services/distributionUtils.ts` | Portar si se necesita distribución |

---

## Contexto de negocio

Las EICE (Empresas Industriales y Comerciales del Estado) con capital público ≥ 50% que prestan servicios públicos domiciliarios aplican:

- **Resolución 414/2014 CGN** — Marco Normativo para Empresas (referente NIIF)
- **Resolución 139/2015 CGN** — Catálogo General de Cuentas (6 dígitos: Clase→Grupo→Cuenta→Subcuenta)
- Catálogos PUC ya gestionados en `CatalogoContable` de Gesprecon

Reportan a dos destinos:
| Destino | Sistema | Producto |
|---------|---------|---------|
| CGN | CHIP | Formularios CGN2015_001, _002, CGN2016C01, CGN2025_005 |
| SSPD | SUI/XBRL Express | ZIP con xlsx+xbrlt+xml+xbrl (anual + IFE trimestral) |

---

## Estado actual de Gesprecon

| Componente | Estado |
|------------|--------|
| `TaxonomiaSUI` + `MapeoTaxonomiaSUI` models | Existen en BD, tabla vacía |
| `XBRLGeneratorService` | Calcula saldos OK, genera XML propio (inútil para SSPD) |
| `SUIExportService` | FC01, FC09, FC03, FC04 en CSV — funciona |
| `ChipICPCService` | Esqueleto presente, sin implementar |
| `ChipBDMEService` / `ChipECICService` | Implementados |
| `MapeoSUIPage.tsx` | Existe, lista vacía (sin conceptos cargados) |
| Plantillas oficiales SSPD | NO existen en Gesprecon |
| Mapeos PUC → fila Excel | NO existen (están en xbrl-generator en TypeScript) |

---

## Diseño revisado del modelo `TaxonomiaSUI`

### El problema con el diseño actual

El modelo actual guarda `codigo` como concepto XBRL individual (ej: `ifrs-full:Assets`). El plan viejo proponía cargar ~500 conceptos. **Esto es innecesario.**

Lo que se necesita son **~70-80 reglas de mapeo** (prefijo PUC → fila del Excel oficial):

```python
# Lo que realmente importa almacenar:
{
    "hoja": "Hoja2",                          # Hoja del Excel SSPD
    "fila": 15,                               # Fila en esa hoja
    "label": "Efectivo y equivalentes",       # Descripción
    "puc_prefijos": ["11"],                   # Cuentas PUC a sumar
    "puc_excluir": ["1132"],                  # Cuentas a excluir
    "xbrl_concepto": "EfectivoYEquivalentes", # Nombre del concepto XBRL
    "periodo_tipo": "instant",                # instant | duration
    "es_ife": True,                           # Incluir en IFE trimestral
}
```

### Rediseño del modelo

**Archivo:** `backend/apps/contabilidad/infrastructure/models/taxonomia_model.py`

```python
class ReglaMapeoPUC(models.Model):
    """
    Regla de mapeo: prefijos PUC → fila en plantilla XLSX de la SSPD.
    Equivalente a esfMappings.ts / erMappings.ts del xbrl-generator.
    """
    # Identificación
    taxonomia = models.CharField(
        max_length=20,
        choices=[('R414', 'Resolución 414'), ('IFE', 'IFE Trimestral'),
                 ('GRUPO1', 'Grupo 1'), ('GRUPO2', 'Grupo 2'), ('GRUPO3', 'Grupo 3')],
        default='R414'
    )
    hoja = models.CharField(max_length=20)   # 'Hoja2', 'Hoja3', 'Hoja16', etc.
    fila = models.PositiveIntegerField()      # Fila en el Excel oficial

    # Descripción
    label = models.CharField(max_length=300)
    xbrl_concepto = models.CharField(max_length=200)  # 'EfectivoYEquivalentes'
    periodo_tipo = models.CharField(
        max_length=20,
        choices=[('instant', 'Instante'), ('duration', 'Duración')],
        default='instant'
    )

    # Mapeo PUC (almacenados como listas JSON)
    puc_prefijos = models.JSONField(default=list)   # ["11", "12"]
    puc_excluir = models.JSONField(default=list)    # ["1132"]
    usar_valor_absoluto = models.BooleanField(default=False)
    
    # Subtipo de reporte
    es_ife = models.BooleanField(default=False)  # Aparece en IFE trimestral
    es_activo = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0)  # Para ordenar al leer

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Regla de Mapeo PUC"
        verbose_name_plural = "Reglas de Mapeo PUC"
        unique_together = ('taxonomia', 'hoja', 'fila')
        ordering = ['taxonomia', 'hoja', 'fila']
        db_table = 'contabilidad_regla_mapeo_puc'

    def __str__(self):
        return f"[{self.taxonomia}] {self.hoja}:{self.fila} → {self.label}"


class MapeoPersonalizadoEmpresa(models.Model):
    """
    Override por empresa: permite ajustar qué cuentas locales contribuyen
    a una regla específica (ej: empresa con cuentas auxiliares propias).
    Reemplaza al anterior MapeoTaxonomiaSUI.
    """
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    regla = models.ForeignKey(ReglaMapeoPUC, on_delete=models.CASCADE)
    puc_adicionales = models.JSONField(default=list)   # Prefijos extras para esta empresa
    puc_excluir_extra = models.JSONField(default=list) # Excluir además de la regla base
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = ('empresa', 'regla')
        db_table = 'contabilidad_mapeo_personalizado_empresa'
```

> **Nota:** Los modelos `TaxonomiaSUI` y `MapeoTaxonomiaSUI` se conservan sin cambios (ya existen en producción) hasta migrar completamente. `ReglaMapeoPUC` es el nuevo modelo que los complementa.

---

## Dependencias entre fases

```
Fase A (Plantillas + modelo ReglaMapeoPUC + datos de mapeo)
  ↓ habilita: todo lo demás

Fase B (Motor de generación ZIP — openpyxl)
  ↓ depende de: Fase A (plantillas copiadas + reglas cargadas)
  ↓ habilita: Fase C

Fase C (IFE trimestral)
  ↓ depende de: Fase A (reglas IFE), Fase B (motor reutilizado)
  ↓ independiente de: D y E

Fase D (UI mapeo y personalización por empresa)
  ↓ depende de: Fase A (reglas visibles en API)
  ↓ independiente de: C y E

Fase E (CHIP CGN2025_005)
  ↓ depende de: LibroMayor (ya existe)
  ↓ completamente independiente de A-D
```

**Orden recomendado:** A → B → C → D → E  
D y E pueden ir en paralelo una vez completada A.

---

## Fase A — Plantillas + Modelo + Datos de Mapeo

### A.1 — Copiar plantillas oficiales SSPD

Las plantillas oficiales ya existen en `I:\Proyectos2025\xbrl-generator\app\public\templates\`.  
Copiarlas a Gesprecon:

```
backend/apps/contabilidad/templates/xbrl/
├── r414/
│   ├── R414Ind_ID20037_2024-12-31.xlsx    ← plantilla a llenar con openpyxl
│   ├── R414Ind_ID20037_2024-12-31.xbrlt   ← mapeo Excel↔XBRL (no modificar)
│   ├── R414Ind_ID20037_2024-12-31.xml     ← mapeo celdas (no modificar)
│   └── R414Ind_ID20037_2024-12-31.xbrl   ← instancia base (no modificar)
└── ife/
    ├── IFE_SegundoTrimestre_ID20037_2025-06-30.xbrlt
    └── IFE_SegundoTrimestre_ID20037_2025-06-30.xbrl
```

**Comando para copiar** (ejecutar una vez, no automatizar):
```bash
# Desde la raíz del proyecto
cp "I:/Proyectos2025/xbrl-generator/app/public/templates/r414/." \
   "backend/apps/contabilidad/templates/xbrl/r414/"
cp "I:/Proyectos2025/xbrl-generator/app/public/templates/ife/." \
   "backend/apps/contabilidad/templates/xbrl/ife/"
```

### A.2 — Crear modelo `ReglaMapeoPUC`

**Archivo a modificar:** `backend/apps/contabilidad/infrastructure/models/taxonomia_model.py`

Agregar la clase `ReglaMapeoPUC` y `MapeoPersonalizadoEmpresa` (código en sección anterior).  
Luego: `python manage.py makemigrations contabilidad`

### A.3 — Portar mapeos de TypeScript a Python

Crear módulo Python estático con los mapeos portados de xbrl-generator:

**Archivo nuevo:** `backend/apps/contabilidad/domain/services/xbrl/mapeos_r414.py`

```python
"""
Mapeos PUC → fila Excel para taxonomía R414.
Portado de xbrl-generator/app/src/lib/xbrl/r414/mappings/
"""

# ─── HOJA 2: Estado de Situación Financiera ───
COLUMNAS_ESF = {
    'acueducto': 'I', 'alcantarillado': 'J', 'aseo': 'K',
    'energia': 'L', 'gas': 'M', 'glp': 'N', 'otras': 'O', 'total': 'P',
}

MAPEOS_ESF = [
    # Activos Corrientes
    {'fila': 15, 'label': 'Efectivo y equivalentes al efectivo',
     'puc_prefijos': ['11'], 'puc_excluir': ['1132'], 'periodo_tipo': 'instant', 'es_ife': True},
    {'fila': 16, 'label': 'Efectivo de uso restringido corriente',
     'puc_prefijos': ['1132'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 19, 'label': 'CXC servicios públicos (sin subsidios)',
     'puc_prefijos': ['131801','131802','131803','131804','131805','131806'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},
    {'fila': 20, 'label': 'CXC subsidios corrientes',
     'puc_prefijos': ['131807','131808','131809','131810','131811','131812'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 22, 'label': 'CXC aprovechamiento corrientes',
     'puc_prefijos': ['138424'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 24, 'label': 'CXC venta de bienes corrientes',
     'puc_prefijos': ['1316'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 25, 'label': 'CXC partes relacionadas corrientes',
     'puc_prefijos': ['138401','138414'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 26, 'label': 'Otras CXC corrientes',
     'puc_prefijos': ['1311','1317','1319','1322','1324','1333','1384','1385','1387'],
     'puc_excluir': ['138401','138414','138424'], 'periodo_tipo': 'instant', 'es_ife': True},
    {'fila': 27, 'label': 'Deterioro CXC corrientes',
     'puc_prefijos': ['1386','1388'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 28, 'label': 'Inventarios corrientes',
     'puc_prefijos': ['15'], 'puc_excluir': ['1580'], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 30, 'label': 'Otros activos financieros corrientes',
     'puc_prefijos': ['12'], 'puc_excluir': ['1280'], 'periodo_tipo': 'instant', 'es_ife': False},
    {'fila': 34, 'label': 'Propiedades, planta y equipo',
     'puc_prefijos': ['16'], 'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},
    # ... completar con todos los mapeos de esfMappings.ts (~60 reglas total)
]

# ─── HOJA 3: Estado de Resultados ───
COLUMNAS_ER = {
    'acueducto': 'E', 'alcantarillado': 'F', 'aseo': 'G', 'total': 'L',
}

MAPEOS_ER = [
    {'fila': 14, 'label': 'Ingresos de actividades ordinarias',
     'puc_prefijos': ['43'], 'puc_excluir': [], 'periodo_tipo': 'duration', 'es_ife': True},
    # ... completar con erMappings.ts
]

# Diccionario unificado por hoja
MAPEOS_R414 = {
    'Hoja2': MAPEOS_ESF,
    'Hoja3': MAPEOS_ER,
    # Hoja16-22: FC01 gastos por servicio (de fc01Mappings.ts)
    # Hoja24-26: FC03 CXC por estrato
}
```

> **Tarea pendiente al implementar:** Completar todos los mapeos tomando como referencia directa los archivos TypeScript del xbrl-generator. Son ~70-80 reglas en total.

### A.4 — Management command para cargar reglas en BD

**Archivo nuevo:** `backend/apps/contabilidad/management/commands/cargar_reglas_r414.py`

```python
"""
Carga las reglas de mapeo PUC→Excel en BD desde el módulo Python estático.
Uso: python manage.py cargar_reglas_r414 [--reset] [--dry-run]
"""
from django.core.management.base import BaseCommand
from apps.contabilidad.infrastructure.models.taxonomia_model import ReglaMapeoPUC
from apps.contabilidad.domain.services.xbrl.mapeos_r414 import MAPEOS_R414

class Command(BaseCommand):
    help = 'Carga reglas de mapeo PUC→R414 desde el módulo de mapeos'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true')
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        if options['reset']:
            ReglaMapeoPUC.objects.filter(taxonomia='R414').delete()
            self.stdout.write('Reglas anteriores eliminadas.')

        total = 0
        for hoja, reglas in MAPEOS_R414.items():
            for orden, regla in enumerate(reglas):
                if not options['dry_run']:
                    ReglaMapeoPUC.objects.update_or_create(
                        taxonomia='R414', hoja=hoja, fila=regla['fila'],
                        defaults={
                            'label': regla['label'],
                            'puc_prefijos': regla['puc_prefijos'],
                            'puc_excluir': regla.get('puc_excluir', []),
                            'periodo_tipo': regla.get('periodo_tipo', 'instant'),
                            'es_ife': regla.get('es_ife', False),
                            'orden': orden,
                            'es_activo': True,
                        }
                    )
                total += 1

        self.stdout.write(self.style.SUCCESS(
            f"{'[DRY RUN] ' if options['dry_run'] else ''}R414: {total} reglas procesadas."
        ))
```

---

## Fase B — Motor de Generación ZIP (openpyxl)

### Enfoque: llenar plantilla oficial, empaquetar ZIP

No se genera XBRL desde cero. Se reproduce el enfoque de xbrl-generator en Python:

1. Leer plantilla `.xlsx` oficial de SSPD
2. Calcular saldos de LibroMayor agrupando por prefijo PUC
3. Escribir valores en las celdas correctas (hoja + fila + columna por servicio)
4. Personalizar metadatos de empresa en Hoja1
5. Empaquetar los 4 archivos en ZIP

### Algoritmo central: suma por prefijo PUC

Portado de `baseTemplateService.ts → sumAccountsByPrefix()`:

**Archivo nuevo:** `backend/apps/contabilidad/domain/services/xbrl/puc_utils.py`

```python
"""
Utilidades para calcular saldos agrupados por prefijo PUC.
Evita doble conteo cuando existen cuentas padre e hijo en el mismo query.
"""
from decimal import Decimal
from typing import Dict, List

def sum_puc_prefijos(
    saldos_puc: Dict[str, Decimal],
    prefijos: List[str],
    excluir: List[str] = None,
    usar_absoluto: bool = False,
) -> Decimal:
    """
    Suma saldos de cuentas cuyos códigos empiecen con alguno de `prefijos`,
    excluyendo los que empiecen con `excluir`.
    
    Detecta automáticamente cuentas padre/hijo para evitar doble conteo:
    si existe '11050101' y '110501', solo suma el hijo más específico.
    
    Args:
        saldos_puc: Dict {codigo_puc: saldo_final} de LibroMayor
        prefijos: lista de prefijos a incluir (ej: ['11', '12'])
        excluir: lista de prefijos a excluir (ej: ['1132'])
        usar_absoluto: si True, usa valor absoluto (para deterioros)
    """
    excluir = excluir or []
    codigos = sorted(saldos_puc.keys())

    # Identificar códigos que tienen hijos (no son hoja)
    codigos_con_hijos = set()
    for i, codigo in enumerate(codigos):
        if i + 1 < len(codigos) and codigos[i + 1].startswith(codigo):
            codigos_con_hijos.add(codigo)

    total = Decimal('0')
    for codigo, saldo in saldos_puc.items():
        # Es hoja (no tiene hijos)
        if codigo in codigos_con_hijos:
            continue
        # Coincide con algún prefijo
        if not any(codigo.startswith(p) for p in prefijos):
            continue
        # No está excluida
        if any(codigo.startswith(e) for e in excluir):
            continue

        total += abs(saldo) if usar_absoluto else saldo

    return total


def obtener_saldos_puc(empresa, vigencia: int) -> Dict[str, Decimal]:
    """
    Extrae saldos del LibroMayor al cierre de vigencia, indexados por código PUC.
    """
    from apps.contabilidad.infrastructure.models.libro_model import LibroMayor
    from django.db.models import Sum

    saldos = LibroMayor.objects.filter(
        empresa=empresa,
        periodo__startswith=str(vigencia),
    ).values('cuenta__codigo').annotate(saldo=Sum('saldo_final'))

    return {row['cuenta__codigo']: Decimal(str(row['saldo'] or 0)) for row in saldos}
```

### Generador principal

**Archivo a refactorizar:** `backend/apps/contabilidad/domain/services/xbrl_generator_service.py`

```python
"""
XBRLGeneratorService — genera paquete ZIP compatible con XBRL Express/SUI.

Flujo:
  1. Obtener saldos del LibroMayor agrupados por código PUC
  2. Para cada regla ReglaMapeoPUC, calcular el valor con sum_puc_prefijos()
  3. Llenar celdas del Excel oficial (hoja + fila + columna por servicio)
  4. Personalizar Hoja1 con datos de empresa
  5. Empaquetar xlsx + xbrlt + xml + xbrl en ZIP
  6. Devolver el ZIP para descarga
"""
import io
import zipfile
from pathlib import Path
from datetime import date
from decimal import Decimal

import openpyxl

from apps.contabilidad.infrastructure.models.taxonomia_model import ReglaMapeoPUC
from apps.contabilidad.domain.services.xbrl.puc_utils import (
    obtener_saldos_puc, sum_puc_prefijos
)

# Ruta a las plantillas oficiales (dentro del repositorio)
TEMPLATES_DIR = Path(__file__).parent.parent.parent.parent / 'templates' / 'xbrl'
R414_TEMPLATE_DIR = TEMPLATES_DIR / 'r414'
R414_XLSX = R414_TEMPLATE_DIR / 'R414Ind_ID20037_2024-12-31.xlsx'
R414_XBRLT = R414_TEMPLATE_DIR / 'R414Ind_ID20037_2024-12-31.xbrlt'
R414_XML = R414_TEMPLATE_DIR / 'R414Ind_ID20037_2024-12-31.xml'
R414_XBRL = R414_TEMPLATE_DIR / 'R414Ind_ID20037_2024-12-31.xbrl'

# Columnas de servicio en Hoja2 (ESF) y Hoja3 (ER)
COLUMNAS_SERVICIO_ESF = {
    'acueducto': 'I', 'alcantarillado': 'J', 'aseo': 'K',
    'energia': 'L', 'gas': 'M', 'glp': 'N', 'otras': 'O', 'total': 'P',
}
COLUMNAS_SERVICIO_ER = {
    'acueducto': 'E', 'alcantarillado': 'F', 'aseo': 'G', 'total': 'L',
}


class XBRLGeneratorService:
    """
    Genera paquete ZIP para SUI/XBRL Express a partir de LibroMayor.
    Solo para empresas con empresa.es_eice = True.
    """

    @staticmethod
    def generar_sui_r414(empresa, vigencia: int, servicios_activos: list = None) -> dict:
        """
        Args:
            empresa: instancia de Empresa (es_eice=True)
            vigencia: año fiscal (ej: 2024)
            servicios_activos: lista de servicios ['acueducto','alcantarillado','aseo']
                               Si None, usa todos los servicios disponibles
        Returns:
            {'success': bool, 'zip_bytes': bytes, 'nombre_archivo': str} | {'success': False, 'message': str}
        """
        if not empresa.es_eice:
            return {'success': False, 'message': 'Solo para EICE'}

        if not R414_XLSX.exists():
            return {'success': False, 'message': 'Plantilla R414 no encontrada en el servidor'}

        servicios_activos = servicios_activos or ['acueducto', 'alcantarillado', 'aseo']

        # 1. Obtener saldos PUC del LibroMayor
        saldos_puc = obtener_saldos_puc(empresa, vigencia)
        if not saldos_puc:
            return {'success': False, 'message': f'Sin datos en LibroMayor para vigencia {vigencia}'}

        # 2. Obtener reglas de mapeo de BD
        reglas = ReglaMapeoPUC.objects.filter(
            taxonomia='R414', es_activo=True
        ).order_by('hoja', 'fila')

        # 3. Cargar plantilla Excel oficial
        wb = openpyxl.load_workbook(R414_XLSX)

        # 4. Llenar Hoja1 con datos de empresa
        XBRLGeneratorService._llenar_hoja1(wb, empresa, vigencia)

        # 5. Llenar hojas de estados financieros
        for regla in reglas:
            valor_total = sum_puc_prefijos(
                saldos_puc,
                regla.puc_prefijos,
                regla.puc_excluir,
                regla.usar_valor_absoluto
            )
            XBRLGeneratorService._escribir_celda(wb, regla.hoja, regla.fila, 'P', valor_total)
            # TODO: Para distribución por servicio, calcular proporcional o usar CentroServicio

        # 6. Guardar Excel modificado en memoria
        xlsx_buffer = io.BytesIO()
        wb.save(xlsx_buffer)
        xlsx_bytes = xlsx_buffer.getvalue()

        # 7. Armar ZIP con los 4 archivos
        nit_clean = empresa.nit.replace('-', '')
        fecha = date(vigencia, 12, 31).strftime('%Y-%m-%d')
        prefix = f"R414Ind_ID{nit_clean}_{fecha}"

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{prefix}.xlsx", xlsx_bytes)
            zf.write(R414_XBRLT, f"{prefix}.xbrlt")
            zf.write(R414_XML, f"{prefix}.xml")
            zf.write(R414_XBRL, f"{prefix}.xbrl")

        return {
            'success': True,
            'zip_bytes': zip_buffer.getvalue(),
            'nombre_archivo': f"{prefix}.zip",
            'metadata': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'vigencia': vigencia,
                'reglas_aplicadas': reglas.count(),
                'cuentas_procesadas': len(saldos_puc),
            }
        }

    @staticmethod
    def _llenar_hoja1(wb, empresa, vigencia: int):
        """Personaliza la Hoja1 con NIT, nombre, RUPS, fecha."""
        if 'Hoja1' not in wb.sheetnames:
            return
        ws = wb['Hoja1']
        # Las celdas exactas se determinan inspeccionando la plantilla oficial
        # Referencia: xbrl-generator/app/src/lib/xbrl/r414/writers/writeFinancialStmts.ts
        # TODO: Completar al inspeccionar la plantilla XLSX

    @staticmethod
    def _escribir_celda(wb, nombre_hoja: str, fila: int, columna: str, valor: Decimal):
        """Escribe un valor en la celda indicada preservando formato."""
        if nombre_hoja not in wb.sheetnames:
            return
        ws = wb[nombre_hoja]
        celda = ws[f"{columna}{fila}"]
        celda.value = int(valor)  # SSPD espera enteros (pesos colombianos)
```

### Action en el ViewSet

Modificar `backend/apps/contabilidad/presentation/api/views/reportes_views.py`:

```python
@action(detail=False, methods=['post'], url_path='sui-r414-zip')
def sui_r414_zip(self, request):
    """
    Genera paquete ZIP R414 para SUI/XBRL Express.
    Body: { "vigencia": 2024, "servicios": ["acueducto", "alcantarillado", "aseo"] }
    """
    vigencia = int(request.data.get('vigencia', date.today().year - 1))
    servicios = request.data.get('servicios', ['acueducto', 'alcantarillado', 'aseo'])
    empresa = request.user.empresa

    resultado = XBRLGeneratorService.generar_sui_r414(empresa, vigencia, servicios)
    if not resultado['success']:
        return Response({'error': resultado['message']}, status=400)

    response = HttpResponse(resultado['zip_bytes'], content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{resultado["nombre_archivo"]}"'
    return response
```

---

## Fase C — IFE Trimestral

### Diferencias con R414 anual

| Aspecto | R414 Anual | IFE Trimestral |
|---------|-----------|----------------|
| Corte | 31 Dic | 31 Mar / 30 Jun / 30 Sep / 31 Dic |
| Plantilla | `r414/R414Ind_*.xlsx` | `ife/IFE_SegundoTrimestre_*.xbrlt,.xbrl` |
| Reglas BD | `taxonomia='R414'` | `taxonomia='IFE'` |
| Hojas | 40 hojas | 8 hojas |
| Saldos | Anuales al cierre | YTD (acumulado desde 1 enero) |
| Conceptos | Todos | Solo `es_ife=True` |

### Mapeos IFE

Portar de `xbrl-generator/app/src/lib/xbrl/ife/mappings/esfMappings.ts`:

**Archivo nuevo:** `backend/apps/contabilidad/domain/services/xbrl/mapeos_ife.py`

```python
"""Mapeos PUC → fila Excel para IFE Trimestral. 8 hojas simplificadas."""

MAPEOS_IFE = {
    'Hoja3': [  # ESF simplificado (~30 reglas vs 60 del R414)
        {'fila': X, 'label': '...', 'puc_prefijos': [...], ...},
    ],
    'Hoja4': [  # ER simplificado
        ...
    ],
    # Hojas 5-8: CXC, CXP, detalle ingresos/gastos, deterioro
}
```

### Management command para cargar reglas IFE

```bash
python manage.py cargar_reglas_ife
```

Mismo patrón que `cargar_reglas_r414`, usando `MAPEOS_IFE` y `taxonomia='IFE'`.

### Generador IFE

**Archivo nuevo:** `backend/apps/contabilidad/domain/services/xbrl/ife_generator_service.py`

Reutiliza `puc_utils.py`. Diferencias clave:
- `obtener_saldos_puc_ytd(empresa, vigencia, trimestre)` — acumulado YTD no anual
- Usa las plantillas `ife/*.xbrlt` y `ife/*.xbrl`
- Filtra reglas con `taxonomia='IFE'`

### Action en ViewSet

```python
@action(detail=False, methods=['post'], url_path='sui-ife-zip')
def sui_ife_zip(self, request):
    """Body: { "vigencia": 2025, "trimestre": 2 }"""
```

---

## Fase D — UI de Gestión de Reglas y Personalización

### Lo que el usuario necesita hacer en la UI

1. **Ver las reglas de mapeo** cargadas en BD (lista de ReglaMapeoPUC)
2. **Personalizar por empresa** qué cuentas adicionales contribuyen a cada regla
3. **Generar y descargar** el ZIP R414 o IFE
4. **Verificar cobertura**: qué cuentas del LibroMayor NO están cubiertas por ninguna regla

### Archivos a crear/modificar (frontend)

**Nuevo:** `frontend/src/modules/contabilidad/types/taxonomia.types.ts`

```typescript
export interface ReglaMapeoPUC {
  id: string
  taxonomia: 'R414' | 'IFE' | 'GRUPO1' | 'GRUPO2' | 'GRUPO3'
  hoja: string
  fila: number
  label: string
  xbrl_concepto: string
  periodo_tipo: 'instant' | 'duration'
  puc_prefijos: string[]
  puc_excluir: string[]
  es_ife: boolean
  es_activo: boolean
}

export interface MapeoPersonalizadoEmpresa {
  id: string
  regla: string
  puc_adicionales: string[]
  puc_excluir_extra: string[]
  activo: boolean
}

export interface ResultadoXBRL {
  nombre_archivo: string
  metadata: {
    empresa: string
    nit: string
    vigencia: number
    reglas_aplicadas: number
    cuentas_procesadas: number
  }
}

export interface ResultadoIFE {
  nombre_archivo: string
  trimestre: number
  vigencia: number
  fecha_corte: string
}
```

**Nuevo:** `frontend/src/modules/contabilidad/hooks/useTaxonomiaSUI.ts`

```typescript
export const taxonomiaQueryKeys = {
  all: ['taxonomia'] as const,
  reglas: (taxonomia: string) => [...taxonomiaQueryKeys.all, 'reglas', taxonomia] as const,
}

export function useReglasMapeo(taxonomia = 'R414') { ... }
export function useGenerarR414ZIP() { ... }   // useMutation → descarga ZIP
export function useGenerarIFEZIP() { ... }    // useMutation → descarga ZIP
```

**Modificar:** `frontend/src/modules/contabilidad/pages/MapeoSUIPage.tsx`

- Tabla de reglas agrupadas por hoja
- Badge de cobertura por hoja (N reglas / % cuentas cubiertas)
- Botón "Generar R414" → descarga ZIP
- Botón "Generar IFE" → seleccionar trimestre → descarga ZIP

---

## Fase E — CHIP CGN2025_005

### Único formulario CHIP completamente faltante

**Modelo nuevo:** `backend/apps/contabilidad/infrastructure/models/reportes/cambios_relevantes_model.py`

```python
class CambioRelevanteCGN(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    vigencia = models.IntegerField()
    cuenta = models.ForeignKey(CatalogoContable, on_delete=models.CASCADE)
    saldo_anterior = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    saldo_actual = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    variacion_absoluta = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    variacion_porcentual = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    tipo_cambio = models.CharField(max_length=20, default='SIGNIFICATIVO')
    impacto = models.CharField(max_length=20, default='NEUTRO')  # 'POSITIVO'|'NEGATIVO'|'NEUTRO'
    explicacion = models.TextField(blank=True)
    revisado = models.BooleanField(default=False)

    class Meta:
        unique_together = ('empresa', 'vigencia', 'cuenta')
        db_table = 'contabilidad_cambio_relevante_cgn'
```

**Servicio nuevo:** `backend/apps/contabilidad/domain/services/exportacion/chip/chip_cambios_relevantes_service.py`

```
Columnas del formulario CGN2025_005:
  CODIGO_CUENTA, DESCRIPCION_CUENTA
  SALDO_ANTERIOR (LibroMayor vigencia-1)
  SALDO_ACTUAL   (LibroMayor vigencia actual)
  VARIACION_ABSOLUTA, VARIACION_PORCENTUAL
  TIPO_CAMBIO    (SIGNIFICATIVO si > 20% Y > 10 SMMLV)
  EXPLICACION    (desde CambioRelevanteCGN o vacío)
  IMPACTO        (POSITIVO|NEGATIVO|NEUTRO)

Formato: .txt delimitado por \t (usar FormatoPlanoTXT existente)
Umbral: variación > 20% Y valor absoluto > $13.000.000 (10 SMMLV 2024)
```

---

## Checklist completo de archivos

### Fase A — Plantillas + Modelo + Datos
- [ ] Copiar `xbrl-generator/app/public/templates/r414/*` → `backend/apps/contabilidad/templates/xbrl/r414/`
- [ ] Copiar `xbrl-generator/app/public/templates/ife/*` → `backend/apps/contabilidad/templates/xbrl/ife/`
- [ ] `backend/apps/contabilidad/infrastructure/models/taxonomia_model.py` — AGREGAR `ReglaMapeoPUC` + `MapeoPersonalizadoEmpresa`
- [ ] `backend/apps/contabilidad/infrastructure/models/__init__.py` — exportar nuevos modelos
- [ ] `backend/apps/contabilidad/migrations/00XX_regla_mapeo_puc.py` — GENERAR con `makemigrations`
- [ ] `backend/apps/contabilidad/domain/services/xbrl/__init__.py` — NUEVO directorio
- [ ] `backend/apps/contabilidad/domain/services/xbrl/mapeos_r414.py` — NUEVO (portar de TS)
- [ ] `backend/apps/contabilidad/management/commands/cargar_reglas_r414.py` — NUEVO

### Fase B — Motor ZIP
- [ ] `backend/apps/contabilidad/domain/services/xbrl/puc_utils.py` — NUEVO
- [ ] `backend/apps/contabilidad/domain/services/xbrl_generator_service.py` — REESCRIBIR (mantener signatura)
- [ ] `backend/apps/contabilidad/presentation/api/views/reportes_views.py` — AGREGAR action `sui-r414-zip`

### Fase C — IFE
- [ ] `backend/apps/contabilidad/domain/services/xbrl/mapeos_ife.py` — NUEVO (portar de TS)
- [ ] `backend/apps/contabilidad/management/commands/cargar_reglas_ife.py` — NUEVO
- [ ] `backend/apps/contabilidad/domain/services/xbrl/ife_generator_service.py` — NUEVO
- [ ] `backend/apps/contabilidad/presentation/api/views/reportes_views.py` — AGREGAR action `sui-ife-zip`

### Fase D — UI
- [ ] `frontend/src/modules/contabilidad/types/taxonomia.types.ts` — NUEVO
- [ ] `frontend/src/modules/contabilidad/hooks/useTaxonomiaSUI.ts` — NUEVO
- [ ] `frontend/src/modules/contabilidad/pages/MapeoSUIPage.tsx` — REFACTORIZAR

### Fase E — CHIP CGN2025_005
- [ ] `backend/apps/contabilidad/infrastructure/models/reportes/cambios_relevantes_model.py` — NUEVO
- [ ] `backend/apps/contabilidad/infrastructure/models/reportes/__init__.py` — MODIFICAR
- [ ] `backend/apps/contabilidad/domain/services/exportacion/chip/chip_cambios_relevantes_service.py` — NUEVO
- [ ] `backend/apps/contabilidad/presentation/api/views/reportes_views.py` — AGREGAR action `chip-cambios-relevantes`
- [ ] `backend/apps/contabilidad/migrations/00XY_cambio_relevante_cgn.py` — GENERAR

---

## Convenciones del proyecto

**Backend:**
- Servicios puros en `domain/services/` — sin importar ViewSets
- Lógica XBRL en `domain/services/xbrl/` (nuevo subdirectorio)
- `snake_case` archivos Python
- Type hints obligatorios en funciones de servicio
- Migraciones generadas con `makemigrations`, nunca manuales

**Frontend:**
- No `enum` — union types: `'R414' | 'IFE' | 'GRUPO1'`
- No `any` sin aprobación explícita
- Hooks con factory pattern de query keys
- Sin llamadas directas a `api` en componentes

**Multi-tenant:**
- `ReglaMapeoPUC` es catálogo global (sin FK empresa)
- `MapeoPersonalizadoEmpresa` sí tiene FK empresa (override por tenant)

---

## Recursos

- **xbrl-generator (referencia):** `I:\Proyectos2025\xbrl-generator\app\src\lib\xbrl\r414\`
- **Plantillas oficiales SSPD:** `I:\Proyectos2025\xbrl-generator\app\public\templates\`
- **SSPD taxonomías:** https://sui.superservicios.gov.co/Normas-de-Informacion-Financiera-y-Lenguaje-de-Informacion-XBRL
- **NotebookLM normativa:** https://notebooklm.google.com/notebook/064c533e-f94f-4e66-afa3-7a0bdf732608

---

_Continuar: Fase A — copiar plantillas, agregar modelo `ReglaMapeoPUC`, portar `mapeos_r414.py` desde los archivos `.ts` del xbrl-generator._
