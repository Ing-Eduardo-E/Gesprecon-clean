# ANÁLISIS: ESTRUCTURA PRESUPUESTAL EICE - ENFOQUE DE SUBCUENTAS POR CENTRO

**Fecha:** 2026-02-24
**Objetivo:** Evaluar si el enfoque de subcuentas por centro de costos es viable para GESPRECON

---

## 1. ESTRUCTURA DEL EXCEL PROPUESTO

### Archivo: Presupuesto_Gastos.xlsx

| Columna | Descripción | Tipo |
|----------|-------------|-------|
| `CUENTA` | Tipo de cuenta (M, A, N) | string |
| `CODIGO` | Código jerárquico completo | string |
| `Centro Costos` | Centro (ac, al, as) | string/null |
| `NOMBRE` | Nombre descriptivo | string |
| `VALOR` | Valor presupuestado | float |

### Totales
- **622 registros** en total
- **256 cuentas madre** (tipo M, sin centro)
- **366 subcuentas** (tipo A, con centro)

---

## 2. JERARQUÍA DE CUENTAS EN EL EXCEL

```
Madre: 2.1.1.01.01.001.01 - Sueldo básico
  ├─ 2.1.1.01.01.001.01.01 - ac - Sueldo básico-Acueducto (82,823,565)
  ├─ 2.1.1.01.01.001.01.02 - al - Sueldos básico-Alcantarillado (40,075,919)
  └─ 2.1.1.01.01.001.01.03 - as - Sueldo básico-Aseo (10,686,912)
  └───────────────────────────────────────────────── Total: 133,586,396
```

**Patrón de identificación de centros:**

| Último segmento | Centro | Código sistema |
|------------------|--------|----------------|
| 01 | Acueducto | C_ACU |
| 02 | Alcantarillado | C_ALC |
| 03 | Aseo | C_ASE |

---

## 3. COMPARACIÓN: MODELO DJANGO vs. EXCEL

### Modelo Django Actual (RubroPresupuestal)

```python
class RubroPresupuestal(models.Model):
    empresa = ForeignKey(Empresa)
    vigencia = PositiveIntegerField()
    codigo_completo = CharField()  # Ej: 2.1.1.01.01.001.01
    nivel = IntegerField()
    nombre_cuenta = CharField()
    tipo_presupuesto = CharField()

    # Centro de costos como ATRIBUTO del rubro
    centro_costos = ForeignKey(
        'centros_costos.CentroCostoModel',
        null=True, blank=True,
        help_text='Solo para EICE. Null para entidades públicas.'
    )
```

### Estructura del Excel (Jerarquía Madre-Hija)

```
Cuenta Madre (M): 2.1.1.01.01.001.01 - Sueldo básico
  - Sin valor ejecutable (total de subcuentas)
  - Solo para agrupación visual

Subcuentas (A) por centro:
  - 2.1.1.01.01.001.01.01 ac - Sueldo básico-Acueducto (valor real)
  - 2.1.1.01.01.001.01.02 al - Sueldos básico-Alcantarillado (valor real)
  - 2.1.1.01.01.001.01.03 as - Sueldo básico-Aseo (valor real)
```

---

## 4. ANÁLISIS DE VIABILIDAD

### Problemas del enfoque del Excel en Django

| Problema | Descripción | Impacto |
|----------|-------------|-----------|
| **Duplicación** | Cuenta madre (sin valor) + 3 subcuentas (con valor) | ALTO |
| **Complejidad de mantenimiento** | Cambios de centro requieren crear nuevos registros | MEDIO |
| **Conflicto con modelo actual** | El modelo ya usa centro como FK, no como diferenciador de cuenta | ALTO |
| **Ineficiencia en BD** | Requiere más registros y joins para sumatorias | MEDIO |
| **Dificultad en cálculos** | Lógica adicional para sumar subcuentas a madre | MEDIO |

### Ventajas del enfoque del Excel

| Ventaja | Descripción |
|----------|-------------|
| Jerarquía explícita | Fácil de entender y visualizar |
| Códigos únicos | Cada combinación cuenta-centro tiene código único |
| Histórico conservado | La estructura refleja la distribución histórica |

---

## 5. RECOMENDACIÓN: MANTENER MODELO ACTUAL, USAR VISTA DE REPORTE

### NO cambiar la estructura de RubroPresupuestal

**El modelo actual es superior por:**

1. **Normalización**: FK a `centros_costos` asegura integridad referencial
2. **Flexibilidad**: Cambios de distribución no requieren crear nuevos rubros
3. **Eficiencia**: Menos registros, consultas más simples
4. **Mantenibilidad**: Un solo registro por rubro, centro en atributo

### Solución: Crear DTO de Reporte Jerárquico

```python
class RubroJerarquiaDTO:
    """DTO para presentar rubros con formato madre-hija del Excel"""

    def __init__(self, codigo_madre: str, nombre: str, hijos: List[dict]):
        self.codigo_madre = codigo_madre
        self.nombre = nombre
        self.hijos = hijos  # Lista de {centro, codigo, valor}

    @classmethod
    def desde_rubros(cls, rubros_qs, centros_activos=None):
        """
        Construye jerarquía desde queryset de RubroPresupuestal

        Args:
            rubros_qs: QuerySet de RubroPresupuestal filtrado
            centros_activos: Lista de centros a incluir (None = todos)

        Returns:
            Lista de RubroJerarquiaDTO para reporte
        """
        # Agrupar por código madre (sin centro)
        from collections import defaultdict
        por_madre = defaultdict(list)

        for rubro in rubros_qs:
            # Solo rubros con centro (para EICE)
            if rubro.centro_costos:
                if centros_activos and rubro.centro_costos not in centros_activos:
                    continue

                codigo_madre = rubro.codigo_completo  # Código madre del rubro

                hijo = {
                    'codigo': rubro.codigo_completo,
                    'nombre': f"{rubro.nombre_cuenta} - {rubro.centro_costos.nombre}",
                    'centro': rubro.centro_costos.codigo,
                    'centro_nombre': rubro.centro_costos.nombre,
                    'valor': float(rubro.presupuesto_inicial or 0),
                }
                por_madre[codigo_madre].append(hijo)

        # Construir DTOs madre
        resultado = []
        for codigo_madre, hijos in por_madre.items():
            total = sum(h['valor'] for h in hijos)

            # Obtener el primer rubro para el nombre madre
            rubro_ref = rubros_qs.filter(
                codigo_completo__startswith=codigo_madre
            ).first()

            resultado.append({
                'tipo': 'M',  # Madre
                'codigo': codigo_madre,
                'nombre': rubro_ref.nombre_cuenta if rubro_ref else '',
                'valor': total,  # Total de hijos
                'hijos': hijos,
                'num_hijos': len(hijos),
            })

        return resultado
```

---

## 6. ESTRATEGIA PARA CDP Y RP

### OPCIÓN RECOMENDADA: CDP ÚNICO + RPs POR CENTRO

Esta opción es compatible con ambos enfoques:

```
CDP ÚNICO
├─ Detalle 1: Grupo=SALARIOS, Centro=C_ACU, Valor=X1
├─ Detalle 2: Grupo=SALARIOS, Centro=C_ALC, Valor=X2
├─ Detalle 3: Grupo=SALARIOS, Centro=C_ASE, Valor=X3
└─ Detalle 4: Grupo=SALARIOS, Centro=C_ADM, Valor=X4 (prorrateado)

MÚLTIPLES RPs (1 por centro)
├─ RP-ACU: Vinculado a Detalle 1 del CDP
├─ RP-ALC: Vinculado a Detalle 2 del CDP
├─ RP-ASE: Vinculado a Detalle 3 del CDP
└─ RP-ADM: Vinculado a Detalle 4 del CDP
```

### Vista de Reporte tipo Excel

```python
def generar_reporte_presupuestal_excel(empresa, vigencia):
    """Genera reporte con formato jerárquico del Excel"""

    rubros = RubroPresupuestal.objects.filter(
        empresa=empresa,
        vigencia=vigencia,
        tipo_presupuesto='GASTOS',
        centro_costos__isnull=False,  # Solo EICE
    ).select_related('centro_costos')

    # Agrupar por código madre
    por_madre = defaultdict(lambda: {'nombre': '', 'hijos': []})

    for rubro in rubros:
        codigo_madre = rubro.codigo_completo

        hijo = {
            'tipo': 'A',  # Asignación
            'codigo': rubro.codigo_completo,
            'nombre': rubro.nombre_cuenta,
            'centro': rubro.centro_costos.codigo,
            'valor': float(rubro.presupuesto_inicial or 0),
        }

        por_madre[codigo_madre]['hijos'].append(hijo)

        # Obtener nombre madre del primer rubro
        if not por_madre[codigo_madre]['nombre']:
            por_madre[codigo_madre]['nombre'] = rubro.nombre_cuenta

    # Construir filas del reporte
    filas = []
    for codigo_madre, datos in por_madre.items():
        total = sum(h['valor'] for h in datos['hijos'])

        # Fila madre (tipo M)
        filas.append({
            'CUENTA': 'M',
            'CODIGO': codigo_madre,
            'Centro Costos': '',
            'NOMBRE': datos['nombre'],
            'VALOR': total,
        })

        # Filas hijas (tipo A)
        for hijo in datos['hijos']:
            filas.append({
                'CUENTA': 'A',
                'CODIGO': hijo['codigo'],
                'Centro Costos': hijo['centro'],
                'NOMBRE': hijo['nombre'],
                'VALOR': hijo['valor'],
            })

    return filas
```

---

## 7. RESUMEN DE DECISIÓN

### Mantener el modelo Django actual ✅

**Razones:**
1. El modelo actual es más flexible y eficiente
2. El enfoque del Excel crea duplicación innecesaria
3. El FK a centros_costos es superior a strings sueltas
4. Cambiar rompería integración con nómina y contabilidad

### Crear vista de reporte para formato Excel ✅

**Razones:**
1. Satisface el requisito de "ver distribución por servicio"
2. No altera la estructura de datos
3. Permite importar/exportar en formato similar al Excel
4. Es una capa de presentación, no de almacenamiento

---

## 8. CONCLUSIÓN

> **El modelo Django actual (RubroPresupuestal con centro_costos como FK) es la estructura correcta.**
>
> **La jerarquía del Excel debe implementarse como VISTA DE REPORTE, no como estructura de datos.**
>
> **Para la integración nómina-presupuestal, usar: CDP único con detalles por centro + Múltiples RPs (1 por centro).**

---

## 9. PRÓXIMOS PASOS

1. Revisar y aprobar esta recomendación
2. Implementar el DTO `RubroJerarquiaDTO`
3. Crear endpoint de reporte `/api/presupuesto/reporte-jerarquico/`
4. Continuar con la integración nómina-presupuestal según el PLAN_INTEGRACION_NOMINA_PRESUPUESTAL.md
