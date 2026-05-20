# Informes Trimestrales y Cierre Anual - Guía de Uso

## 📋 Descripción General

Este módulo implementa la generación de informes financieros trimestrales y el proceso de cierre contable anual para entidades públicas colombianas, cumpliendo con:

- **Resolución 356 de 2022 (CGN)**: Informes financieros trimestrales
- **Decreto 1693 de 2023**: Libros contables obligatorios
- **NICSP 13**: Propiedades, Planta y Equipo

---

## 🔧 Comandos de Gestión

### 1. Generar Informes Trimestrales

```bash
# Generar informe del trimestre 2 (Junio) de 2024 para empresa ID 1
python manage.py generar_informes_trimestrales --trimestre 2 --vigencia 2024 --empresa 1

# Generar informes para todas las empresas activas
python manage.py generar_informes_trimestrales --trimestre 2 --vigencia 2024 --todas

# Usar trimestre y vigencia actuales por defecto
python manage.py generar_informes_trimestrales --empresa 1
```

**Parámetros:**
- `--trimestre`: 1 (Marzo), 2 (Junio), 3 (Septiembre)
- `--vigencia`: Año (ej: 2024)
- `--empresa`: ID de la empresa
- `--todas`: Procesar todas las empresas activas

**Salida:**
```
============================================================
Procesando: Empresa de Servicios Públicos XYZ
Trimestre: 2 | Vigencia: 2024
============================================================
1. Validando período...
   ✓ libro_diario_actualizado
   ✓ libro_mayor_actualizado
   ✓ partida_doble_cuadrada
   ✓ saldos_normales

2. Generando informes...

✓ Informes generados exitosamente

3. Resumen:
   • Total Activos: $1,500,000,000.00
   • Total Pasivos: $800,000,000.00
   • Total Patrimonio: $700,000,000.00
   • Total Ingresos: $450,000,000.00
   • Total Gastos: $380,000,000.00
   • Resultado Neto: $70,000,000.00
```

---

### 2. Ejecutar Cierre Anual

```bash
# Validar sin ejecutar el cierre
python manage.py ejecutar_cierre_anual --vigencia 2024 --empresa 1 --validar-solo

# Ejecutar cierre completo
python manage.py ejecutar_cierre_anual --vigencia 2024 --empresa 1

# Ejecutar cierre para todas las empresas
python manage.py ejecutar_cierre_anual --vigencia 2024 --todas
```

**Parámetros:**
- `--vigencia`: Año a cerrar (debe ser año anterior)
- `--empresa`: ID de la empresa
- `--todas`: Procesar todas las empresas activas
- `--validar-solo`: Solo validar sin ejecutar

**Salida:**
```
======================================================================
CIERRE ANUAL - Empresa de Servicios Públicos XYZ
Vigencia: 2024
======================================================================

1. VALIDACIONES PRE-CIERRE
----------------------------------------------------------------------
   ✓ libro_mayor_12_meses
   ✓ balance_comprobacion_cuadrado
   ✓ depreciacion_completa
   ✓ sin_asientos_pendientes

✓ Todas las validaciones pasaron

⚠️  ADVERTENCIA: Se ejecutará el cierre anual de 2024
   Este proceso:
   • Cerrará todas las cuentas de ingresos y gastos
   • Determinará el resultado del ejercicio
   • Trasladará el resultado al patrimonio
   • Generará el asiento de apertura de 2025

2. EJECUTANDO CIERRE ANUAL
----------------------------------------------------------------------

✓ CIERRE EJECUTADO EXITOSAMENTE

3. RESUMEN DEL CIERRE
----------------------------------------------------------------------
   • Total Ingresos Cerrados: $650,000,000.00
   • Total Gastos Cerrados: $600,000,000.00
   • Resultado del Ejercicio: UTILIDAD
   • Monto: $50,000,000.00

   Comprobantes Generados:
   • Cierre Ingresos: 1234
   • Cierre Gastos: 1235
   • Traslado Resultado: 1236
   • Apertura 2025: 1237
```

---

## 🌐 API REST

### Informes Trimestrales

#### Generar Informe
```http
POST /api/contabilidad/informes-trimestrales/generar_informe/
Content-Type: application/json

{
  "trimestre": 2,
  "vigencia": 2024
}
```

**Respuesta:**
```json
{
  "success": true,
  "trimestre": 2,
  "vigencia": 2024,
  "fecha_corte": "2024-06-30",
  "validaciones": {
    "libro_diario_actualizado": true,
    "libro_mayor_actualizado": true,
    "partida_doble_cuadrada": true,
    "saldos_normales": true
  },
  "estado_situacion_financiera": {
    "activos": {
      "corrientes": {...},
      "no_corrientes": {...},
      "total": 1500000000
    },
    "pasivos": {...},
    "patrimonio": {...}
  },
  "estado_resultados": {
    "ingresos": {...},
    "gastos": {...},
    "resultado_neto": 70000000
  }
}
```

#### Validar Período
```http
GET /api/contabilidad/informes-trimestrales/validar_periodo/?trimestre=2&vigencia=2024
```

---

### Cierre Anual

#### Ejecutar Cierre Completo
```http
POST /api/contabilidad/cierre-anual/ejecutar_cierre/
Content-Type: application/json

{
  "vigencia": 2024
}
```

**Respuesta:**
```json
{
  "success": true,
  "vigencia": 2024,
  "validaciones": {...},
  "comprobantes": {
    "cierre_ingresos": 1234,
    "cierre_gastos": 1235,
    "traslado_resultado": 1236,
    "apertura": 1237
  },
  "resultado": {
    "tipo": "UTILIDAD",
    "valor": 50000000,
    "vigencia": 2024
  },
  "totales": {
    "ingresos": 650000000,
    "gastos": 600000000
  }
}
```

#### Validar Pre-Cierre
```http
GET /api/contabilidad/cierre-anual/validar_pre_cierre/?vigencia=2024
```

#### Cerrar Solo Ingresos
```http
POST /api/contabilidad/cierre-anual/cerrar_ingresos/
Content-Type: application/json

{
  "vigencia": 2024
}
```

#### Cerrar Solo Gastos
```http
POST /api/contabilidad/cierre-anual/cerrar_gastos/
Content-Type: application/json

{
  "vigencia": 2024
}
```

---

## 📅 Calendario de Procesos

### Informes Trimestrales

| Trimestre | Fecha Corte | Fecha Límite Publicación |
|-----------|-------------|--------------------------|
| 1 | 31 de marzo | 30 de abril |
| 2 | 30 de junio | 31 de julio |
| 3 | 30 de septiembre | 31 de octubre |

**Nota:** No hay informe del trimestre 4. En su lugar, se realiza el cierre anual.

### Cierre Anual

| Actividad | Período Recomendado |
|-----------|---------------------|
| Validaciones Pre-Cierre | 1-15 de diciembre |
| Asientos de Ajuste | 16-25 de diciembre |
| Cierre de Cuentas | 26-28 de diciembre |
| Generación de Estados Financieros | 29-31 de diciembre |
| Asiento de Apertura | 1 de enero (siguiente año) |

---

## ⚠️ Validaciones Previas

### Para Informes Trimestrales

Antes de generar informes, el sistema valida:

1. ✅ **Libro Diario actualizado**: Todos los comprobantes del período registrados
2. ✅ **Libro Mayor actualizado**: Saldos calculados para cada mes del trimestre
3. ✅ **Partida doble cuadrada**: Débitos = Créditos
4. ✅ **Saldos normales**: Cuentas con naturaleza correcta

### Para Cierre Anual

Antes de ejecutar el cierre, el sistema valida:

1. ✅ **12 meses en Libro Mayor**: Todos los períodos del año completos
2. ✅ **Balance de comprobación cuadrado**: Débitos = Créditos
3. ✅ **Depreciación completa**: Depreciación de 12 meses registrada
4. ✅ **Sin asientos pendientes**: No hay comprobantes en estado BORRADOR

---

## 🔍 Proceso Detallado

### Informes Trimestrales

1. **Validaciones previas** → Verifica que el período esté completo
2. **Ajustes proporcionales** → Calcula depreciación del trimestre
3. **Generación de estados** → Crea Balance y Estado de Resultados
4. **Sin cierre de cuentas** → Las cuentas de resultado permanecen abiertas

### Cierre Anual

1. **Validaciones exhaustivas** → Verifica 12 meses completos
2. **Asientos de ajuste final** → Completa depreciaciones y provisiones
3. **Cierre de ingresos** → Cancela cuentas Clase 4 → Ganancias y Pérdidas
4. **Cierre de gastos** → Cancela cuentas Clase 5 y 6 → Ganancias y Pérdidas
5. **Determinación de resultado** → Calcula Utilidad o Pérdida
6. **Traslado a patrimonio** → Mueve resultado a Clase 3
7. **Asiento de apertura** → Inicia nuevo año con saldos de balance

---

## 📊 Ejemplo de Flujo Completo

```bash
# 1. Generar informe Trimestre 1 (Marzo)
python manage.py generar_informes_trimestrales --trimestre 1 --vigencia 2024 --empresa 1

# 2. Generar informe Trimestre 2 (Junio)
python manage.py generar_informes_trimestrales --trimestre 2 --vigencia 2024 --empresa 1

# 3. Generar informe Trimestre 3 (Septiembre)
python manage.py generar_informes_trimestrales --trimestre 3 --vigencia 2024 --empresa 1

# 4. Al finalizar el año, validar pre-cierre
python manage.py ejecutar_cierre_anual --vigencia 2024 --empresa 1 --validar-solo

# 5. Ejecutar cierre anual
python manage.py ejecutar_cierre_anual --vigencia 2024 --empresa 1
```

---

## 🛠️ Solución de Problemas

### Error: "Validaciones previas fallaron"

**Causa:** Alguna validación no pasó.

**Solución:**
1. Ejecutar con `--validar-solo` para ver qué falla
2. Corregir el problema identificado:
   - Si falta Libro Mayor: `python manage.py actualizar_libro_mayor --periodo YYYY-MM --empresa ID`
   - Si hay asientos pendientes: Contabilizar o eliminar comprobantes en BORRADOR
   - Si balance no cuadra: Revisar asientos con errores

### Error: "No se puede cerrar la vigencia actual"

**Causa:** Intentando cerrar el año en curso.

**Solución:** Solo se pueden cerrar años anteriores. Esperar a que termine el año.

### Error: "Cuenta Ganancias y Pérdidas no encontrada"

**Causa:** No existe la cuenta 5905 en el catálogo contable.

**Solución:** Crear la cuenta 5905 "Ganancias y Pérdidas" en el Plan de Cuentas.

---

## 📚 Referencias Normativas

- **Resolución 356 de 2022 (CGN)**: Informes financieros y contables trimestrales
- **Decreto 1693 de 2023**: Libros contables obligatorios
- **NICSP 13**: Propiedades, Planta y Equipo
- **Ley 1952 de 2019**: Código General Disciplinario (Art. 38, numeral 37)

---

## 💡 Mejores Prácticas

1. **Ejecutar informes trimestrales puntualmente** dentro del mes siguiente al corte
2. **Validar pre-cierre con anticipación** (primera quincena de diciembre)
3. **Hacer backup de la base de datos** antes de ejecutar el cierre anual
4. **Revisar comprobantes generados** después del cierre
5. **Publicar informes en la web** de la entidad según normativa
6. **Mantener evidencia** de los informes generados para auditorías

---

## 📞 Soporte

Para más información sobre el módulo contable, consultar:
- Documentación técnica en `backend_implementation_plan.md`
- Plan detallado en `plan_informes_cierre.md`
- Análisis de brechas en `gap_analysis.md`
