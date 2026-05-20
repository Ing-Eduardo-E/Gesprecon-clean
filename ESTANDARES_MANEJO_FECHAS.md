# ESTANDARES DE MANEJO DE FECHAS EN GESPRECON

## Fecha: 18 de diciembre de 2025
## Version: 2.0

---

## PROBLEMA IDENTIFICADO

El sistema experimentaba desplazamientos de fechas (fecha -1 dia) debido a conversiones automaticas de timezone en multiples puntos del flujo de datos.

**Sintoma**: Usuario ingresa 03-01-2025 → Sistema guarda/muestra 02-01-2025

**Causa**: Conversiones de timezone UTC en:
1. Backend: Parseo de fechas desde Excel/CSV
2. Backend: Serializacion DateField estandar
3. Frontend: Parseo con new Date() sobre strings ISO

---

## SOLUCION IMPLEMENTADA

### 1. BACKEND - NaiveDateField

#### Que es?
Campo personalizado que maneja fechas civiles SIN conversion de timezone.

#### Cuando usarlo?
- Fechas de expedicion de documentos
- Fechas de nacimiento
- Fechas de contratos
- Cualquier fecha civil que no deba cambiar segun la zona horaria

#### Como usarlo?

`python
# En serializers
from apps.comun.serializers.fields import NaiveDateField

class MiSerializer(serializers.Serializer):
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    fecha_inicio = NaiveDateField()
    fecha_fin = NaiveDateField()
`

#### Cuando NO usarlo?
- Timestamps de auditoria (created_at, updated_at) → Usar DateTimeField
- Fechas de logs o eventos del sistema → Usar DateTimeField

---

### 2. FRONTEND - Utilidades de Parseo Seguro

#### Importar

`	ypescript
import { parseSafeISODate, formatISODate, toISODateString } from '@/utils/dateUtils'
`

#### parseSafeISODate() - Parsear fecha del backend

**Cuando**: Al recibir fechas ISO desde el backend

`	ypescript
// ❌ INCORRECTO - Aplica conversion de timezone
const fecha = new Date(\"2025-01-03\")  // Puede resultar en 2025-01-02

// ✅ CORRECTO - Sin conversion de timezone
const fecha = parseSafeISODate(\"2025-01-03\")  // Siempre 2025-01-03
`

#### formatISODate() - Mostrar fecha al usuario

**Cuando**: En tablas, cards, detalles, visualizaciones

`	ypescript
// ❌ INCORRECTO
{new Date(cdp.fecha_expedicion).toLocaleDateString('es-CO')}

// ✅ CORRECTO
{formatISODate(cdp.fecha_expedicion)}
`

#### toISODateString() - Enviar fecha al backend

**Cuando**: En formularios al enviar datos

`	ypescript
// En un formulario con input type=\"date\"
const payload = {
  fecha_expedicion: toISODateString(formData.fecha_expedicion)
}
`

---

## CHECKLIST DE IMPLEMENTACION

### Backend

#### Para Modelos
- [ ] Identificar campos DateField que representan fechas civiles
- [ ] Mantener DateField en modelos (NO cambiar a NaiveDateField)
- [ ] La correccion se aplica en SERIALIZADORES, no en modelos

#### Para Serializers
- [ ] Importar NaiveDateField:
      `python
      from apps.comun.serializers.fields import NaiveDateField
      `
- [ ] Reemplazar serializers.DateField por NaiveDateField:
      `python
      # Antes
      fecha_expedicion = serializers.DateField()
      
      # Despues
      fecha_expedicion = NaiveDateField()
      `
- [ ] Aplicar a TODOS los campos de fechas civiles

#### Para Importaciones Excel/CSV
- [ ] Usar date(year, month, day) en lugar de .date():
      `python
      # Antes
      if isinstance(valor, datetime):
          fila_dict[campo] = valor.date()
      
      # Despues
      if isinstance(valor, datetime):
          fila_dict[campo] = date(valor.year, valor.month, valor.day)
      `

### Frontend

#### Para Componentes de Visualizacion
- [ ] Reemplazar new Date() con parseSafeISODate():
      `	ypescript
      // Antes
      const formatearFecha = (fecha: string) => {
        return new Date(fecha).toLocaleDateString('es-CO')
      }
      
      // Despues
      import { formatISODate } from '@/utils/dateUtils'
      const formatearFecha = (fecha: string) => {
        return formatISODate(fecha)
      }
      `

#### Para Formularios
- [ ] Usar toISODateString() al enviar:
      `	ypescript
      const payload = {
        fecha_expedicion: toISODateString(formData.fecha_expedicion)
      }
      `
- [ ] Los inputs type=\"date\" ya manejan formato YYYY-MM-DD localmente

#### Para Tablas
- [ ] Actualizar funciones de formateo:
      `	ypescript
      import { formatISODate } from '@/utils/dateUtils'
      
      // En el componente
      {formatISODate(row.fecha_expedicion)}
      `

---

## MODULOS YA CORREGIDOS

### Backend
✅ **apps/comun/serializers/fields.py**
  - NaiveDateField implementado y optimizado

✅ **apps/presupuestal/presentation/viewsets/cdp/cdp_viewset.py**
  - Importacion Excel/CSV corregida
  - Funcion parsear_fecha optimizada

✅ **apps/presupuestal/presentation/serializers/cdp/cdp_serializers.py**
  - fecha_expedicion: NaiveDateField
  - fecha_vencimiento: NaiveDateField

✅ **apps/presupuestal/presentation/serializers/rp/rp_serializers.py**
  - fecha_inicio_contrato: NaiveDateField
  - fecha_fin_contrato: NaiveDateField

✅ **apps/presupuestal/presentation/serializers/ingresos/**
  - ingreso_reconocido_serializers.py: Todas las fechas con NaiveDateField
  - ingreso_recaudado_serializers.py: Todas las fechas con NaiveDateField

### Frontend
✅ **utils/dateUtils.ts**
  - parseSafeISODate() implementado
  - formatISODate() implementado
  - toISODateString() ya existia

✅ **modules/presupuestal/disponibilidades/components/CDPTableBody.tsx**
  - Visualizacion de fechas corregida

✅ **modules/presupuestal/registros/components/forms/MultiCDPSelection.tsx**
  - Visualizacion de fechas corregida

---

## MODULOS PENDIENTES DE CORRECCION

### Backend - Serializadores Criticos

⏳ **Registro Presupuestal (RP)**
- Archivos: apps/presupuestal/presentation/serializers/rp/
- Campos: fecha_expedicion, fecha_elaboracion, fecha_anulacion
- Prioridad: ALTA

⏳ **Obligaciones Presupuestales (OP)**
- Archivos: apps/presupuestal/presentation/serializers/op/ (si existen)
- Campos de fechas de pagos y cronogramas
- Prioridad: ALTA

⏳ **Vigencias Fiscales**
- Archivo: apps/comun/serializers/
- Campos: fecha_apertura, fecha_cierre
- Nota: Estos SI pueden ser DateTimeField (incluyen hora)
- Prioridad: MEDIA

⏳ **Beneficiarios**
- Archivo: apps/beneficiarios/serializers/
- Campos: created_at, updated_at
- Nota: Mantener DateTimeField (son timestamps)
- Prioridad: BAJA

### Frontend - Componentes Criticos

⏳ **Registros Presupuestales**
- Archivo: modules/presupuestal/registros/pages/RegistrosPresupuestalesPage.tsx
- Lineas: 219, 229 (new Date con fechas)
- Prioridad: ALTA

⏳ **Obligaciones / Pagos**
- Archivos: modules/presupuestal/obligaciones/components/
- Multiple uso de new Date para fechas de pago
- Prioridad: ALTA

⏳ **Vigencias**
- Archivos: modules/vigencias/components/
- Lineas: VigenciaCard.tsx, VigenciasHistorial.tsx
- Prioridad: MEDIA

⏳ **Reportes**
- Archivos: modules/presupuestal/reportes/components/
- Formateo de fechas en exportaciones
- Prioridad: MEDIA

⏳ **Usuarios**
- Archivo: modules/usuarios/pages/GestionUsuarios.tsx
- Linea 233: ultimo_acceso
- Prioridad: BAJA (es timestamp)

---

## TESTING

### Tests Unitarios Backend

`python
# Crear archivo: apps/presupuestal/tests/test_naive_date_field.py

from datetime import date, datetime
from apps.comun.serializers.fields import NaiveDateField
from rest_framework import serializers

class TestNaiveDateField:
    def test_parse_iso_date(self):
        field = NaiveDateField()
        result = field.to_internal_value(\"2025-01-03\")
        assert result == date(2025, 1, 3)
    
    def test_parse_colombian_date(self):
        field = NaiveDateField()
        result = field.to_internal_value(\"03-01-2025\")
        assert result == date(2025, 1, 3)
    
    def test_parse_datetime_without_timezone_conversion(self):
        field = NaiveDateField()
        dt = datetime(2025, 1, 3, 14, 30, 0)
        result = field.to_internal_value(dt)
        assert result == date(2025, 1, 3)
`

### Tests Integracion Frontend

`	ypescript
// Crear archivo: frontend/src/utils/__tests__/dateUtils.test.ts

import { parseSafeISODate, formatISODate, toISODateString } from '../dateUtils'

describe('dateUtils', () => {
  test('parseSafeISODate no aplica conversion de timezone', () => {
    const result = parseSafeISODate('2025-01-03')
    expect(result?.getFullYear()).toBe(2025)
    expect(result?.getMonth()).toBe(0)  // Enero = 0
    expect(result?.getDate()).toBe(3)
  })
  
  test('formatISODate muestra fecha correcta', () => {
    const result = formatISODate('2025-01-03')
    expect(result).toBe('03/01/2025')
  })
  
  test('toISODateString mantiene fecha', () => {
    const date = new Date(2025, 0, 3)  // 3 de enero
    const result = toISODateString(date)
    expect(result).toBe('2025-01-03')
  })
})
`

---

## VALIDACION EN STAGING

### Checklist Pre-Deployment

- [ ] Backend: Todos los serializers criticos actualizados
- [ ] Backend: Tests unitarios ejecutados y pasando
- [ ] Frontend: Componentes criticos actualizados
- [ ] Frontend: Tests unitarios ejecutados y pasando
- [ ] Documentacion actualizada
- [ ] Servidor Django reiniciado en staging
- [ ] Frontend reconstruido (npm run build)

### Checklist Post-Deployment

#### Importacion de Datos
- [ ] Importar CSV con fecha 03-01-2025
- [ ] Verificar en base de datos: fecha_expedicion = 2025-01-03
- [ ] Verificar en frontend: fecha muestra \"03/01/2025\"
- [ ] Certificar documento y verificar fecha no cambia

#### Creacion Manual
- [ ] Crear CDP con fecha 03-01-2025
- [ ] Verificar en base de datos: fecha_expedicion = 2025-01-03
- [ ] Verificar en listado: fecha muestra \"03/01/2025\"
- [ ] Editar y verificar fecha no cambia

#### Reportes y Exportaciones
- [ ] Generar reporte Excel con fechas
- [ ] Verificar fechas en Excel son correctas
- [ ] Generar PDF y verificar fechas
- [ ] Exportar datos y verificar JSON tiene fechas correctas

---

## DESPLIEGUE A PRODUCCION

### Pre-requisitos
1. Todas las pruebas en staging completadas exitosamente
2. Sin regresiones detectadas en flujos de fechas
3. Backup de base de datos de produccion creado
4. Plan de rollback preparado

### Pasos de Despliegue
1. Desplegar codigo backend
2. Reiniciar servidor Django
3. Desplegar codigo frontend
4. Limpiar cache del navegador
5. Ejecutar smoke tests en produccion
6. Monitorear logs por 24 horas

### Rollback Plan
Si se detectan problemas:
1. Revertir cambios en git: git revert <commit-hash>
2. Redesplegar version anterior
3. Reiniciar servicios
4. Notificar a usuarios afectados

---

## CONTACTO Y SOPORTE

**Desarrollador**: GitHub Copilot (Claude Sonnet 4.5)
**Fecha Implementacion**: 18 de diciembre de 2025
**Documentos Relacionados**:
- SOLUCION_MANEJO_FECHAS_COMPLETA.md
- RESUMEN_CORRECCION_FECHAS.md
- test_fechas_timezone.py

**Notas Importantes**:
- Esta es una correccion CRITICA que afecta la integridad de datos
- Requiere coordinacion entre backend y frontend
- Debe aplicarse de manera CONSISTENTE en todos los modulos
- El patron esta documentado y debe seguirse en futuros desarrollos

---

**Ultima Actualizacion**: 18 de diciembre de 2025
**Estado**: En implementacion progresiva
**Version**: 2.0 - Estandares sistemicos
