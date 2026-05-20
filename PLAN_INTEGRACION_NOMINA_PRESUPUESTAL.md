# PLAN DE DESARROLLO: INTEGRACIÓN NÓMINA-PRESUPUESTAL CON CENTROS DE COSTOS PARA EICE

**Fecha:** 2026-02-24
**Estado:** Análisis completo - Inicio de desarrollo

---

## 1. RESUMEN EJECUTIVO

### Problema Identificado

**Entidades PÚBLICAS** (funciona correctamente):
- 1 centro de costo → 1 CDP + 1 RP por período de nómina
- Simple y directo

**Entidades EICE** (problema actual):
- Tienen 4 centros de costo (ej: ADM, ACU, ALC, ASE)
- El use case actual genera **1 solo CDP** con desglose por centro
- El use case actual genera **1 solo RP** para toda la EICE
- **Lo incorrecto**: No permite trazabilidad individual por servicio

### Categoría de Gastos Contables

| Cuenta | Tipo | Ejemplo |
|---------|-------|----------|
| 5 | Gastos Administrativos | Gerente, Secretaria (se distribuye entre servicios) |
| 6 | Costos Operativos/Producción | Fontanero, Operarios (directo al servicio) |

---

## 2. ESCENARIO DE EJEMPLO

### Datos del Personal

| Empleado | Cargo | Tipo CC | Servicio Asignado | Tipo Gasto |
|----------|-------|-----------|-------------------|--------------|
| Gerente | Administrativo | PRORRATEADA | Todos (ADM recibe % de cada servicio) |
| Secretaria | Administrativo | PRORRATEADA | Todos (ADM recibe % de cada servicio) |
| Fontanero 1 | Operativo | DIRECTA (ACU) | Gastos Operativos (Cuenta 6) |
| Fontanero 2 | Operativo | DIRECTA (ALC) | Gastos Operativos (Cuenta 6) |
| Operario 1 | Operativo | DIRECTA (ASE) | Gastos Operativos (Cuenta 6) |

### Distribución Administrativa (Gastos Cuenta 5)

| Servicio | Porcentaje |
|----------|-------------|
| Acueducto | 40% |
| Alcantarillado | 15% |
| Aseo | 45% |
| **Total** | **100%** |

---

## 3. ARQUITECTURA DE SOLUCIÓN

### Principio: El CDP determina el Centro de Costos

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CÁLCULO DE NÓMINA                        │
│                  (por período)                              │
└─────────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│         ¿EMPRESA EICE?                                    │
├─────────────────────────────────────────────────────────────────────┤
│ NO (Pública):                                                 │
│   ┌──────────────────────────────────────────────────────────┐   │
│   │ CDP ÚNICO (1)                                    │   │
│   │   - centro_costos = NULL (o código genérico)        │   │
│   │   - desglose por GrupoGasto                        │   │
│   └─────────────────┬──────────────────────────────────────┘   │
│                    │                                          │
│                    ▼                                          │
│   ┌──────────────────────────────────────────────────────────┐   │
│   │ RP ÚNICO (1)                                     │   │
│   │   - Vinculado al CDP único                          │   │
│   └──────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────────┤
│ SI (EICE):                                                     │
│   ┌──────────────────────────────────────────────────────────┐   │
│   │ MÚLTIPLES CDPs (según estrategia)                │   │
│   │                                                        │   │
│   │ OPCIÓN A: 1 CDP por CENTRO (4 total)              │   │
│   │   - CDP-ACU: Solo gastos ACU                     │   │
│   │   - CDP-ALC: Solo gastos ALC                     │   │
│   │   - CDP-ASE: Solo gastos ASE                     │   │
│   │   - CDP-ADM: Gastos prorrateados                 │   │
│   │                                                        │   │
│   │ OPCIÓN B: 1 CDP por SERVICIO (3 total)            │   │
│   │   - CDP-ACUEDUCTO: Solo servicios de acueducto     │   │
│   │   - CDP-ALCANTARILLADO: Solo servicios alcantarillado│   │
│   │   - CDP-ASEO: Solo servicios de aseo               │   │
│   │                                                        │   │
│   │ OPCIÓN C: 1 CDP TOTAL + DETALLE POR CENTRO         │   │
│   │   - CDP único con detalles por (grupo, centro)        │   │
│   │   - Ya implementado en _calcular_totales_eice        │   │
│   └─────────────────┬──────────────────────────────────────┘   │
│                    │                                          │
│                    ▼                                          │
│   ┌──────────────────────────────────────────────────────────┐   │
│   │ MÚLTIPLES RPs (1 por CDP o por CENTRO)            │   │
│   │   - RP-ACU: Vinculado a CDP-ACU (o detalle ACU)  │   │
│   │   - RP-ALC: Vinculado a CDP-ALC (o detalle ALC)  │   │
│   │   - RP-ASE: Vinculado a CDP-ASE (o detalle ASE)  │   │
│   │   - RP-ADM: Vinculado a CDP-ADM (o detalle ADM)  │   │
│   └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 4. ESTRATEGIA RECOMENDADA: OPCIÓN C (CDP ÚNICO + RPs POR CENTRO)

### Razones para elegir Opción C:

1. **Ya está parcialmente implementada**: `_calcular_totales_eice` crea CDPDetalle por (grupo, centro)
2. **Mínimos cambios al esquema existente**: No requiere cambiar el modelo PeriodoNomina
3. **Trazabilidad suficiente**: Cada RP vinculado a un centro específico
4. **Flexibilidad**: Permite cambiar fácilmente a otras estrategias

### Cambios necesarios:

#### 4.1 Backend

| Archivo | Cambio | Prioridad |
|---------|---------|------------|
| `CrearDocumentosPresupuestalesNominaUseCase` | Crear múltiples RPs (1 por centro activo) | ALTA |
| `CrearDocumentosPresupuestalesNominaUseCase` | Vincular cada RP a su centro correspondiente | ALTA |
| `PeriodoNomina` (modelo) | Agregar campo `rps` (ManyToMany o relacion inversa) | MEDIA |
| `RPDetalleCDP` | Modificar para vincular RP a detalle específico de CDP | ALTA |

#### 4.2 Frontend

| Archivo | Cambio | Prioridad |
|---------|---------|------------|
| Vista de nómina | Mostrar múltiples RPs para EICE | MEDIA |
| Vista de CDP | Permitir ver desglose por centro | MEDIA |

---

## 5. DISEÑO DETALLADO DE IMPLEMENTACIÓN

### 5.1 Modificar `CrearDocumentosPresupuestalesNominaUseCase`

```python
@transaction.atomic
def ejecutar(self) -> PeriodoNomina:
    # ... código existente ...

    if empresa.es_eice:
        # Crear RPs por centro de costo
        centros_activos = self._obtener_centros_con_gastos(totales_activos)

        # Un RP por centro que tenga gastos
        for centro in centros_activos:
            valor_cc = self._calcular_total_por_centro(centro, totales_activos)

            rp = RegistroPresupuestal(
                empresa=empresa,
                vigencia_fiscal=vigencia,
                valor_cdp_total=valor_cc,
                valor_contrato=valor_cc,
                objeto_contrato=f"Nómina {periodo.get_tipo_periodo_display()} "
                              f"{periodo.mes:02d}/{vigencia} - {centro.codigo}",
                tipo_contrato='NOMINA',
                tipo_compromiso='NO_CONTRACTUAL',
                tipo_pago='TP1',
                fuente_financiacion='FF1',
                es_nomina=True,
                periodo_nomina=periodo,
                # Agregar centro de costos
                centro_costo=centro,
                fecha_inicio_contrato=periodo.fecha_inicio,
                fecha_fin_contrato=periodo.fecha_fin,
            )
            RegistroPresupuestal.save(rp)

            # RPDetalleCDP vinculado al detalle del CDP
            for clave, valor in totales_activos.items():
                if isinstance(clave, tuple) and clave[1] == centro:
                    config = config_map[clave]
                    porcentaje = (valor / valor_cc * 100).quantize(Decimal('0.01'))

                    # Vincular a detalle específico del CDP
                    detalle_cdp = CDPDetalle.objects.get(
                        cdp=cdp,
                        rubro_presupuestal=config.rubro,
                        centro_costos=centro
                    )

                    RPDetalleCDP.objects.create(
                        rp=rp,
                        cdp_detalle=detalle_cdp,  # Nuevo campo
                        cdp=cdp,
                        valor_comprometido=valor,
                        valor_disponible_cdp=valor,
                        created_by=self.usuario if hasattr(self.usuario, 'pk') else None,
                    )
    else:
        # Lógica existente para entidades públicas
        # ...
```

### 5.2 Agregar campo a `RPDetalleCDP`

```python
class RPDetalleCDP(models.Model):
    rp = models.ForeignKey(RegistroPresupuestal, on_delete=models.CASCADE,
                       related_name='detalles_cdp')
    cdp = models.ForeignKey(CertificadoDisponibilidadPresupuestal, on_delete=models.CASCADE)
    cdp_detalle = models.ForeignKey(
        CDPDetalle,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='detalles_rp',
        help_text='Para EICE: vincula RP a detalle específico por centro'
    )
    valor_comprometido = models.DecimalField(max_digits=18, decimal_places=2)
    valor_disponible_cdp = models.DecimalField(max_digits=18, decimal_places=2)
```

### 5.3 Migraciones necesarias

```python
# apps/presupuestal/migrations/0035_agregar_cdp_detalle_a_rpdetalle.py
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('presupuestal', '0034_cambiar_centro_costos_a_fk'),
    ]

    operations = [
        migrations.AddField(
            model_name='rpdetallecdp',
            name='cdp_detalle',
            field=models.ForeignKey(
                'cdpdetalle',
                on_delete=models.PROTECT,
                null=True,
                blank=True,
            ),
        ),
    ]
```

### 5.4 Actualizar modelos de centros de costos

```python
# Agregar campo al modelo de RP
class RegistroPresupuestal(models.Model):
    # ... campos existentes ...
    centro_costo = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='registros_presupuestales',
        help_text='Centro de costos asociado (principalmente para EICE)'
    )
```

---

## 6. FLUJO DE TRABAJO

### Fase 1: Preparación de Datos (1-2 días)
- [ ] Revisar datos de prueba existentes en `analyze_budget.py`
- [ ] Configurar centros de costos de prueba (ADM, ACU, ALC, ASE)
- [ ] Configurar distribución administrativa (40%, 15%, 45%)
- [ ] Crear empleados de prueba con diferentes tipos de asignación

### Fase 2: Modificaciones de Backend (3-4 días)
- [ ] Agregar campo `centro_costo` a `RegistroPresupuestal`
- [ ] Agregar campo `cdp_detalle` a `RPDetalleCDP`
- [ ] Crear migración para nuevos campos
- [ ] Modificar `CrearDocumentosPresupuestalesNominaUseCase`:
  - [ ] Método `_obtener_centros_con_gastos()`
  - [ ] Método `_calcular_total_por_centro()`
  - [ ] Modificar lógica de creación de RPs para EICE
- [ ] Actualizar serializadores
- [ ] Probar con datos de prueba

### Fase 3: Actualización de Frontend (2-3 días)
- [ ] Modificar vista de detalle de período de nómina
- [ ] Mostrar múltiples RPs para EICE
- [ ] Permitir seleccionar centro para filtrar información
- [ ] Actualizar servicio API

### Fase 4: Integración con Contabilidad (2 días)
- [ ] Verificar que los RPs por centro se puedan vincular a OPs
- [ ] Probar flujo completo: Nómina → CDP → RP → OP → PP → CE

### Fase 5: Pruebas y Documentación (1-2 días)
- [ ] Pruebas unitarias para el use case
- [ ] Pruebas de integración
- [ ] Actualizar documentación
- [ ] Guía de uso para usuarios

---

## 7. PREGUNTAS PENDIENTES DE RESOLVER

1. **Estrategia de numeración**: ¿Los RPs deben tener numeración correlativa por centro o continua?
2. **Fecha de expedición**: ¿Todos los RPs tienen la misma fecha o pueden tener diferentes?
3. **Aprobación**: ¿Cada RP requiere aprobación independiente o se aprueban en conjunto?
4. **Vista previa**: ¿El usuario debe poder ver el desglose por centro ANTES de generar los documentos?
5. **Edición**: ¿Se permite editar RPs generados automáticamente?

---

## 8. CRITERIOS DE ACEPTACIÓN

- [ ] Para EICE, se generan múltiples RPs (1 por centro con gastos)
- [ ] Cada RP está correctamente vinculado a su centro de costos correspondiente
- [ ] Los totales por centro coinciden con el cálculo de nómina
- [ ] Gastos administrativos (cuenta 5) se prorratean según configuración
- [ ] Gastos operativos (cuenta 6) se asignan directamente al servicio
- [ ] Los CDPs mantienen el desglose por (grupo, centro)
- [ ] No se rompe funcionalidad para entidades PÚBLICAS
- [ ] Pruebas unitarias pasan (mínimo 80% coverage)
- [ ] Documentación actualizada

---

## 9. RIESGOS Y MITIGACIÓN

| Riesgo | Impacto | Probabilidad | Mitigación |
|---------|-----------|--------------|--------------|
| Romper funcionalidad existente para PÚBLICAS | ALTO | MEDIO | Pruebas exhaustivas en entidades públicas |
| Desajuste en prorrateo administrativo | MEDIO | BAJO | Validación cruzada con cálculos manuales |
| Problemas de concurrencia en generación de RPs | BAJO | BAJO | Usar transacciones atómicas |
| Migración fallida en producción | ALTO | BAJO | Backup antes de migrar, script de rollback |

---

## 10. ESTIMACIÓN DE TIEMPO

| Fase | Días Estimados |
|-------|-----------------|
| Fase 1: Preparación de Datos | 1-2 días |
| Fase 2: Modificaciones de Backend | 3-4 días |
| Fase 3: Actualización de Frontend | 2-3 días |
| Fase 4: Integración con Contabilidad | 2 días |
| Fase 5: Pruebas y Documentación | 1-2 días |
| **TOTAL** | **9-13 días** |

---

## 11. PRÓXIMOS PASOS INMEDIATOS

1. Revisar y aprobar este plan
2. Configurar entorno de desarrollo con datos de prueba
3. Iniciar Fase 1: Preparación de Datos
