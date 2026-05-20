# Diseño Técnico: Cálculo y Visualización del Saldo Actual en CDP

## Fecha
12 de enero de 2026

## Contexto

Este documento especifica con exactitud el cálculo y la visualización del **Saldo Actual** dentro de la sección **Rubro Presupuestal** del formulario de creación de Certificado de Disponibilidad Presupuestal (CDP), especialmente en el escenario donde el rubro recibe un incremento de valor por concepto de una **liberación de saldos**.

## 1. Arquitectura del Formulario CDP

### 1.1 Componentes Involucrados

La generación del CDP involucra una jerarquía de componentes React:

\CrearCDPPage.tsx
└── CDPFormShadcn.tsx (Componente principal del formulario)
    ├── CDPFormHeader (Botones de acción)
    ├── CDPFormDatos (Sección de datos técnicos)
    │   └── TablaRubrosCompacta (Tabla de líneas de rubros)
    │       └── RubroPresupuestalSelector (Selector de rubro individual)
    └── CDPFormValidacion (Información adicional y validaciones)
\
### 1.2 Flujo de Datos

1. **Usuario selecciona rubro** en TablaRubrosCompacta
2. **Sistema consulta disponibilidad** vía DisponibilidadService.verificarDisponibilidadCDP()
3. **Backend calcula saldo** usando SaldoPresupuestalService.obtener_saldo_actualizado()
4. **Frontend muestra saldos** en columnas 'Saldo Actual' y 'Saldo Final'
5. **Validación automática** antes de permitir certificación

## 2. Cálculo del Saldo Actual (Backend)

### 2.1 Fórmula Completa

El **Saldo Actual** (también llamado **disponible**) se calcula mediante la siguiente fórmula en el backend:

\\python
# Archivo: backend/apps/presupuestal/domain/services/saldo_presupuestal_service.py
# Método: obtener_saldo_actualizado()

disponible = presupuesto_modificado - ejecutado - cdps_certificados

Donde:
  presupuesto_modificado = presupuesto_inicial + adiciones - reducciones + créditos - contracréditos
  ejecutado = Suma de RPs expedidos (compromisos efectivos)
  cdps_certificados = Suma de CDPs certificados activos que reservan saldo
\
### 2.2 Componentes del Cálculo

#### A. Presupuesto Modificado

\\python
presupuesto_modificado = (
    presupuesto_inicial       # Apropiación inicial del rubro
    + total_adiciones         # Incrementos aprobados al presupuesto
    - total_reducciones       # Disminuciones aprobadas al presupuesto
    + total_creditos          # Traslados recibidos desde otros rubros
    - total_contracreditos    # Traslados enviados a otros rubros
)
\
**Liberación de Saldos como Incremento:**
- Cuando se libera una diferencia de RP, el saldo liberado incrementa el disponible directamente
- NO se registra como 'adición' sino que se decrementa ejecutado y cdps_certificados
- El efecto neto es que aumenta el disponible sin cambiar presupuesto_modificado

