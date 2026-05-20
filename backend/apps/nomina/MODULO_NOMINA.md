# Módulo de Nómina - GESPRECON

## Tabla de Contenidos

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Contexto del Sistema](#contexto-del-sistema)
3. [Arquitectura del Módulo](#arquitectura-del-módulo)
4. [Fases de Desarrollo Completadas](#fases-de-desarrollo-completadas)
5. [Modelos de Datos](#modelos-de-datos)
6. [Cálculos de Nómina](#cálculos-de-nómina)
7. [Endpoints API](#endpoints-api)
8. [Normatividad Colombiana Implementada](#normatividad-colombiana-implementada)
9. [Integración con Otros Módulos](#integración-con-otros-módulos)
10. [Trabajo Pendiente](#trabajo-pendiente)

---

## Resumen Ejecutivo

El Módulo de Nómina de GESPRECON es un sistema completo de gestión de nómina diseñado específicamente para entidades públicas colombianas. Implementa la normatividad laboral y de seguridad social vigente en Colombia, con énfasis en el régimen especial del sector público.

**Estado del Proyecto:** Fase 7 en progreso (Testing)

**Características Principales:**
- Gestión completa de empleados con trazabilidad de cambios salariales y de cargo
- Cálculo automatizado de nómina según normatividad colombiana 2025
- Gestión de novedades (horas extras, incapacidades, vacaciones, licencias, embargos, préstamos)
- Liquidación de prestaciones sociales
- Generación de planillas PILA y archivos de dispersión bancaria
- Sistema de retroactivos para ajustes salariales
- Multi-tenant con aislamiento por empresa
- Integración con módulos presupuestal y beneficiarios

---

## Contexto del Sistema

### GESPRECON

GESPRECON (Sistema de Gestión Presupuestal y Contable) es una plataforma integral para la administración presupuestal y contable de entidades públicas colombianas, implementando las regulaciones del Ministerio de Hacienda.

**Stack Tecnológico:**
- **Backend:** Django 5.2.5 + Django REST Framework 3.16.1
- **Frontend:** React 19.1.1 + TypeScript 5.9.2 + Vite 7.1.2
- **Base de Datos:** PostgreSQL (producción) / SQLite (desarrollo)
- **Autenticación:** JWT (djangorestframework-simplejwt)
- **Arquitectura:** DDD (Domain-Driven Design) + Clean Architecture

### Sector Objetivo

El módulo de nómina está diseñado principalmente para:
- Personerías Municipales
- Alcaldías
- Concejos Municipales
- Gobernaciones
- Contralorías
- Entidades descentralizadas del sector público

---

## Arquitectura del Módulo

El módulo de nómina sigue la arquitectura DDD con 4 capas claramente separadas:

```
apps/nomina/
├── domain/                    # Capa de Dominio (lógica de negocio pura)
│   ├── entities/             # Entidades de dominio
│   ├── value_objects/        # Objetos de valor
│   ├── enums/                # Enumeraciones de dominio
│   ├── validators/           # Validadores de negocio
│   ├── interfaces/           # Interfaces de repositorios
│   ├── calculos_nomina_service.py      # Servicio de cálculos
│   ├── deducciones_service.py          # Servicio de deducciones
│   ├── embargo_service.py              # Servicio de embargos
│   ├── nomina_constants.py             # Constantes Colombia 2025
│   └── catalogos.py                    # Catálogos EPS, AFP, etc.
│
├── application/               # Capa de Aplicación (casos de uso)
│   ├── use_cases/            # Casos de uso del negocio
│   │   ├── calcular_nomina/
│   │   ├── periodos/
│   │   ├── empleados/
│   │   ├── novedades/
│   │   ├── prestaciones/
│   │   ├── reportes/
│   │   ├── retroactivos/
│   │   ├── catalogos_conceptos/
│   │   └── configuracion/
│   ├── services/             # Servicios de aplicación
│   │   └── nomina_service.py           # Fachada unificada
│   └── dtos/                 # Data Transfer Objects
│
├── infrastructure/            # Capa de Infraestructura (implementación técnica)
│   ├── models/               # Modelos Django ORM
│   ├── repositories/         # Implementación de repositorios
│   │   ├── empleado_repository.py
│   │   ├── nomina_repository.py
│   │   ├── novedad_repository.py
│   │   ├── prestacion_repository.py
│   │   ├── retroactivo_repository.py
│   │   └── configuracion_repository.py
│   ├── mappers/              # Mapeadores Entity ↔ Model
│   └── di/                   # Inyección de dependencias
│
└── presentation/              # Capa de Presentación (API)
    ├── api/                  # ViewSets y vistas
    │   ├── empleado_viewset.py
    │   ├── periodo_nomina_viewset.py
    │   ├── nomina_empleado_viewset.py
    │   ├── novedad_viewset.py
    │   ├── prestaciones_viewset.py
    │   ├── retroactivos_viewset.py
    │   ├── catalogos_viewset.py
    │   ├── reportes_viewset.py
    │   └── dashboard_viewset.py
    ├── serializers/          # Serializadores DRF (94+ serializadores)
    │   ├── empleado_serializers.py
    │   ├── nomina_serializers.py
    │   ├── novedad_serializers.py
    │   ├── prestaciones_serializers.py
    │   ├── retroactivo_serializers.py
    │   ├── catalogo_serializers.py
    │   └── reporte_serializers.py
    └── urls.py               # Configuración de rutas
```

### Principios Arquitectónicos

1. **Separación de Responsabilidades:** Cada capa tiene responsabilidades claramente definidas
2. **Inversión de Dependencias:** La capa de dominio no depende de infraestructura
3. **Multi-Tenant:** Aislamiento estricto por empresa
4. **Trazabilidad:** Auditoría completa de cambios (created_by, updated_by, timestamps)
5. **Validaciones en Capas:** Validaciones de negocio en dominio, validaciones técnicas en presentación

---

## Fases de Desarrollo Completadas

### FASE 1: Modelos Base (COMPLETA)

**Objetivo:** Replicar y adaptar los modelos del repositorio temporal de nómina al proyecto GESPRECON.

**Modelos Implementados:**

**Modelos Core:**
- `Empleado`: Datos completos del empleado (información personal, laboral, bancaria, seguridad social)
- `PeriodoNomina`: Periodos de liquidación de nómina (mensual, quincenal)
- `NominaEmpleado`: Registro de nómina por empleado y periodo
- `DetalleNomina`: Detalle de devengos y deducciones por concepto

**Catálogos:**
- `EPS`: Entidades Promotoras de Salud
- `FondoPension`: Fondos de Pensiones (AFP)
- `FondoCesantias`: Fondos de Cesantías
- `CajaCompensacion`: Cajas de Compensación Familiar
- `ARL`: Administradoras de Riesgos Laborales
- `BancoNomina`: Entidades bancarias para dispersión
- `ConceptoNomina`: Catálogo de conceptos de devengos y deducciones (52 conceptos predefinidos)

**Configuración:**
- `ParametrosAnuales`: Parámetros legales por año (SMLMV, Auxilio Transporte, UVT, Topes IBC)
- `ConfiguracionNomina`: Configuración general de nómina por empresa
- `ConfiguracionContable`: Mapeo de conceptos de nómina a cuentas contables

**Novedades:**
- `Novedad`: Registro de novedades (horas extras, incapacidades, comisiones, etc.)
- `DeduccionFija`: Deducciones permanentes (cuotas sindicales, aportes voluntarios)
- `Prestamo`: Préstamos y libranzas con plan de cuotas
- `Embargo`: Embargos judiciales con prioridades legales

**Prestaciones:**
- `LiquidacionPrestaciones`: Liquidación de prestaciones sociales al retiro
- `SolicitudVacaciones`: Solicitudes de vacaciones de empleados
- `ControlVacaciones`: Control de saldos y causación de vacaciones

**Retroactivos:**
- `SimulacionRetroactivo`: Simulaciones de ajustes salariales retroactivos
- `LiquidacionRetroactivo`: Liquidación de diferencias por retroactivos

**Migraciones:**
- 2 migraciones generadas y aplicadas exitosamente

### FASE 2: Domain Layer (COMPLETA)

**Objetivo:** Implementar la lógica de negocio pura para cálculos de nómina según normatividad colombiana.

**Archivos Principales:**

#### `calculos_nomina_service.py`

Servicio principal de cálculos con los siguientes métodos:

**Cálculos Básicos:**
- `calcular_valor_hora(salario_basico, dias_trabajados)`: Valor hora ordinaria
- `calcular_salario_basico(salario_mensual, dias_trabajados, dias_periodo)`: Salario proporcional
- `calcular_auxilio_transporte(salario_basico, dias_trabajados, parametros)`: Auxilio de transporte con tope legal (≤ 2 SMLMV)

**Horas Extras y Recargos:**
- `calcular_hora_extra_diurna(valor_hora, horas)`: HED (25% recargo)
- `calcular_hora_extra_nocturna(valor_hora, horas)`: HEN (75% recargo)
- `calcular_hora_extra_diurna_dominical(valor_hora, horas)`: HEDDF (100% recargo)
- `calcular_hora_extra_nocturna_dominical(valor_hora, horas)`: HENDF (150% recargo)
- `calcular_recargo_nocturno(valor_hora, horas)`: RN (35% recargo)
- `calcular_recargo_dominical(valor_hora, horas)`: RDF (75% recargo)

**Seguridad Social:**
- `calcular_ibc(devengos_base, parametros)`: Ingreso Base de Cotización con Ley 1393/2010 (regla 40% pagos no salariales)
- `calcular_salud_empleado(ibc)`: Aporte salud empleado (4%)
- `calcular_pension_empleado(ibc)`: Aporte pensión empleado (4%)
- `calcular_fsp(ibc, salario_basico, parametros)`: Fondo de Solidaridad Pensional escalonado

**Retención en la Fuente:**
- `calcular_retencion_fuente(salario_basico, parametros, dependientes, metodo)`: Retención laboral (Procedimiento 1)

**Aportes Patronales (Sector Público):**
- `calcular_aportes_patronales(ibc, salario_basico, clase_riesgo, parametros)`:
  - Salud: 8.5%
  - Pensión: 12%
  - ARL: 0.522% - 6.96% según clase de riesgo
  - Caja Compensación: 4%
  - ICBF: 3%
  - SENA: 0.5%
  - ESAP: 0.5%
  - Ministerio de Educación: 1%

**Provisiones (Efecto Cascada):**
- `calcular_provisiones_mensuales(salario_basico, auxilio_transporte, otros_devengos, dias_trabajados)`:
  - Cesantías: 8.33% sobre base prestacional
  - Intereses Cesantías: 1% anual sobre cesantías acumuladas
  - Prima de Servicios: 8.33% sobre base prestacional
  - Vacaciones: 4.17% sobre salario básico únicamente
  - **Efecto Cascada:** Auxilio de transporte entra en base prestacional, excepto para vacaciones

#### `deducciones_service.py`

Servicio de cálculo de deducciones:

- `calcular_deduccion_fija(empleado, periodo)`: Deducciones permanentes
- `calcular_cuota_prestamo(prestamo, periodo)`: Cuotas de préstamos
- `calcular_otras_deducciones(novedades_deduccion)`: Deducciones variables

#### `embargo_service.py`

Servicio especializado en gestión de embargos con prioridades legales:

- `calcular_embargos(empleado, nomina_bruta, embargos_activos)`:
  - **Prioridad 1:** Alimentos (hasta 50% del salario)
  - **Prioridad 2:** Cooperativas (hasta 25% del salario)
  - **Prioridad 3:** Créditos civiles y comerciales (hasta 20% del salario)
- `validar_topes_legales(tipo_embargo, valor, salario)`: Validación de límites
- `distribuir_embargo_multiple(embargos, salario_disponible)`: Distribución proporcional si hay múltiples embargos

#### `nomina_constants.py`

Constantes legales Colombia 2025:

```python
PARAMETROS_2025 = {
    'SMLMV': Decimal('1423500'),           # Salario Mínimo Legal
    'AUXILIO_TRANSPORTE': Decimal('200000'), # Auxilio de Transporte
    'UVT': Decimal('49799'),                # Unidad de Valor Tributario
    'TOPE_IBC_MIN': Decimal('1423500'),     # 1 SMLMV
    'TOPE_IBC_MAX': Decimal('35587500'),    # 25 SMLMV
}

PORCENTAJES_SEGURIDAD_SOCIAL = {
    'SALUD_EMPLEADO': Decimal('0.04'),      # 4%
    'SALUD_EMPLEADOR': Decimal('0.085'),    # 8.5% sector público
    'PENSION_EMPLEADO': Decimal('0.04'),    # 4%
    'PENSION_EMPLEADOR': Decimal('0.12'),   # 12%
}

PORCENTAJES_APORTES_PUBLICOS = {
    'CAJA_COMPENSACION': Decimal('0.04'),   # 4%
    'ICBF': Decimal('0.03'),                # 3%
    'SENA': Decimal('0.005'),               # 0.5%
    'ESAP': Decimal('0.005'),               # 0.5%
    'MIN_EDUCACION': Decimal('0.01'),       # 1%
}

RECARGOS_HORAS_EXTRAS = {
    'HED': Decimal('0.25'),                 # 25%
    'HEN': Decimal('0.75'),                 # 75%
    'RN': Decimal('0.35'),                  # 35%
    'RDF': Decimal('0.75'),                 # 75%
    'HEDDF': Decimal('1.00'),               # 100%
    'HENDF': Decimal('1.50'),               # 150%
}
```

#### `catalogos.py`

Catálogos de entidades colombianas:

- EPS principales (Sanitas, Sura, Salud Total, Nueva EPS, etc.)
- Fondos de Pensión (Porvenir, Protección, Colfondos, Old Mutual)
- Cajas de Compensación (Compensar, Colsubsidio, Cafam, Comfenalco)
- ARL (Sura, Positiva, Liberty, Bolívar)
- Bancos colombianos

### FASE 3: Application Layer (COMPLETA)

**Objetivo:** Implementar casos de uso y servicios de aplicación.

**Casos de Uso Implementados:**

**Cálculo de Nómina:**
- `CalcularNominaEmpleadoUseCase`: Cálculo completo de nómina para un empleado
- `CalcularNominaPeriodoUseCase`: Cálculo masivo para todos los empleados del periodo
- `RecalcularNominaUseCase`: Recálculo por cambios en novedades

**Gestión de Periodos:**
- `CrearPeriodoNominaUseCase`: Crear nuevo periodo de nómina
- `CerrarPeriodoNominaUseCase`: Cerrar periodo (bloquea edición)
- `AprobarPeriodoNominaUseCase`: Aprobar nómina
- `ReabrirPeriodoNominaUseCase`: Reabrir periodo cerrado

**Gestión de Empleados:**
- `CrearEmpleadoUseCase`: Alta de empleado con validaciones
- `ActualizarEmpleadoUseCase`: Modificación con trazabilidad
- `CambiarSalarioUseCase`: Cambio salarial con histórico
- `CambiarCargoUseCase`: Cambio de cargo con histórico
- `RetirarEmpleadoUseCase`: Retiro con liquidación de prestaciones
- `ReactivarEmpleadoUseCase`: Reingreso de empleado

**Gestión de Novedades:**
- `CrearNovedadUseCase`: Registro de novedades con validaciones
- `AprobarNovedadUseCase`: Aprobación de novedades
- `RechazarNovedadUseCase`: Rechazo con motivo
- `EliminarNovedadUseCase`: Eliminación (solo si no está procesada)

**Prestaciones Sociales:**
- `LiquidarPrestacionesUseCase`: Liquidación al retiro
- `ConsultarSaldoVacacionesUseCase`: Consulta de saldo disponible
- `SolicitarVacacionesUseCase`: Solicitud con validación de saldo

**Reportes:**
- `GenerarReportePILAUseCase`: Archivo plano formato 2388
- `GenerarReporteBancoUseCase`: Archivo de dispersión bancaria
- `GenerarDesprendiblesUseCase`: PDFs individuales o masivos
- `GenerarReporteProvisionesUseCase`: Reporte de provisiones
- `GenerarReporteConsolidadoUseCase`: Consolidado de nómina

**Retroactivos:**
- `CrearSimulacionRetroactivoUseCase`: Simulación de ajuste
- `CalcularRetroactivoUseCase`: Cálculo de diferencias
- `AprobarRetroactivoUseCase`: Aprobación con permisos
- `AplicarRetroactivoUseCase`: Aplicación a nóminas

**Configuración:**
- `ActualizarParametrosAnualesUseCase`: Actualizar parámetros legales
- `ConfigurarConceptosNominaUseCase`: Activar/desactivar conceptos
- `ConfigurarContabilizacionUseCase`: Mapeo a cuentas contables

**Servicio Unificado:**

`nomina_service.py` - Fachada que orquesta todos los casos de uso:

```python
class NominaService:
    def __init__(self, repositories):
        self.empleado_repo = repositories['empleado']
        self.nomina_repo = repositories['nomina']
        # ... otros repositorios

    def calcular_nomina_periodo(self, periodo_id, empresa_id):
        """Calcula la nómina completa de un periodo"""
        # Orquesta CalcularNominaPeriodoUseCase

    def procesar_novedades(self, periodo_id, empresa_id):
        """Procesa todas las novedades del periodo"""
        # Valida, calcula y aplica novedades

    def generar_reportes(self, periodo_id, tipo_reporte):
        """Genera reportes según el tipo solicitado"""
        # Delega a casos de uso específicos
```

### FASE 4: Infrastructure Layer (COMPLETA)

**Objetivo:** Implementar repositorios y mappers para acceso a datos.

**Repositorios Implementados:**

**EmpleadoRepository:**
```python
class EmpleadoRepository:
    def get_by_id(self, empleado_id, empresa_id)
    def list_activos(self, empresa_id)
    def list_all(self, empresa_id, filtros)
    def create(self, empleado_entity, empresa_id, user)
    def update(self, empleado_id, empleado_entity, user)
    def get_historico_salarios(self, empleado_id)
    def get_historico_cargos(self, empleado_id)
```

**NominaRepository:**
```python
class NominaRepository:
    def get_periodo(self, periodo_id, empresa_id)
    def create_periodo(self, periodo_entity, empresa_id, user)
    def get_nominas_periodo(self, periodo_id)
    def get_nomina_empleado(self, nomina_id)
    def save_nomina(self, nomina_entity)
    def get_detalles_nomina(self, nomina_id)
```

**NovedadRepository:**
```python
class NovedadRepository:
    def list_by_periodo(self, periodo_id, empresa_id)
    def list_by_empleado(self, empleado_id, periodo_id)
    def create(self, novedad_entity, user)
    def update_estado(self, novedad_id, estado, user)
    def get_prestamos_activos(self, empleado_id)
    def get_embargos_activos(self, empleado_id)
```

**PrestacionRepository:**
```python
class PrestacionRepository:
    def liquidar_prestaciones(self, empleado_id, fecha_retiro)
    def get_saldo_vacaciones(self, empleado_id)
    def solicitar_vacaciones(self, solicitud_entity)
    def get_control_vacaciones(self, empleado_id)
```

**RetroactivoRepository:**
```python
class RetroactivoRepository:
    def create_simulacion(self, simulacion_entity)
    def get_simulacion(self, simulacion_id)
    def get_periodos_afectados(self, fecha_desde, fecha_hasta)
    def aplicar_retroactivo(self, liquidacion_entity)
```

**ConfiguracionRepository:**
```python
class ConfiguracionRepository:
    def get_parametros_anuales(self, year)
    def update_parametros(self, parametros_entity)
    def get_configuracion_nomina(self, empresa_id)
    def update_configuracion(self, config_entity)
    def get_mapeo_contable(self, empresa_id)
```

**Patrón de Repositorio:**
- Abstracción sobre Django ORM
- Retorna entidades de dominio (no modelos Django)
- Usa mappers para conversión Model ↔ Entity
- Maneja transacciones y rollback

### FASE 5: Presentation Layer (COMPLETA)

**Objetivo:** Exponer API REST para frontend.

**ViewSets Implementados:**

**EmpleadoViewSet:**
```python
class EmpleadoViewSet(viewsets.ModelViewSet):
    # CRUD estándar
    def list(request)           # GET /api/nomina/empleados/
    def retrieve(request, pk)   # GET /api/nomina/empleados/{id}/
    def create(request)         # POST /api/nomina/empleados/
    def update(request, pk)     # PUT /api/nomina/empleados/{id}/
    def destroy(request, pk)    # DELETE /api/nomina/empleados/{id}/

    # Acciones personalizadas
    @action(methods=['POST'])
    def cambiar_salario(request, pk)    # POST /api/nomina/empleados/{id}/cambiar_salario/

    @action(methods=['POST'])
    def cambiar_cargo(request, pk)      # POST /api/nomina/empleados/{id}/cambiar_cargo/

    @action(methods=['POST'])
    def retirar(request, pk)            # POST /api/nomina/empleados/{id}/retirar/

    @action(methods=['POST'])
    def reactivar(request, pk)          # POST /api/nomina/empleados/{id}/reactivar/
```

**PeriodoNominaViewSet:**
```python
class PeriodoNominaViewSet(viewsets.ModelViewSet):
    # CRUD estándar
    def list(request)
    def retrieve(request, pk)
    def create(request)
    def update(request, pk)

    # Workflow
    @action(methods=['POST'])
    def calcular(request, pk)   # Calcular nómina del periodo

    @action(methods=['POST'])
    def aprobar(request, pk)    # Aprobar nómina

    @action(methods=['POST'])
    def cerrar(request, pk)     # Cerrar periodo

    @action(methods=['POST'])
    def reabrir(request, pk)    # Reabrir periodo
```

**NominaEmpleadoViewSet:**
```python
class NominaEmpleadoViewSet(viewsets.ReadOnlyModelViewSet):
    # Solo lectura y acciones
    def list(request)
    def retrieve(request, pk)

    @action(methods=['GET'])
    def detalle(request, pk)    # Detalle completo con devengos/deducciones
```

**NovedadViewSet:**
```python
class NovedadViewSet(viewsets.ModelViewSet):
    # CRUD estándar
    def list(request)
    def retrieve(request, pk)
    def create(request)
    def update(request, pk)
    def destroy(request, pk)

    # Aprobación
    @action(methods=['POST'])
    def aprobar(request, pk)

    @action(methods=['POST'])
    def rechazar(request, pk)
```

**DeduccionFijaViewSet, PrestamoViewSet, EmbargoViewSet:**
- CRUD estándar para cada tipo de deducción

**VacacionesViewSet:**
```python
class VacacionesViewSet(viewsets.ModelViewSet):
    @action(methods=['GET'])
    def saldo(request)          # Consultar saldo de vacaciones

    @action(methods=['POST'])
    def solicitar(request)      # Solicitar vacaciones
```

**PrestacionesViewSet:**
```python
class PrestacionesViewSet(viewsets.ViewSet):
    @action(methods=['POST'])
    def liquidar(request)       # Liquidar prestaciones al retiro

    @action(methods=['GET'])
    def calcular(request)       # Calcular prestaciones sin liquidar
```

**RetroactivosViewSet:**
```python
class RetroactivosViewSet(viewsets.ModelViewSet):
    @action(methods=['POST'])
    def simular(request, pk)    # Simular retroactivo

    @action(methods=['POST'])
    def aplicar(request, pk)    # Aplicar retroactivo
```

**CatalogosViewSet:**
```python
class CatalogosViewSet(viewsets.ViewSet):
    @action(methods=['GET'])
    def eps(request)

    @action(methods=['GET'])
    def fondos_pension(request)

    @action(methods=['GET'])
    def cajas_compensacion(request)

    @action(methods=['GET'])
    def arl(request)

    @action(methods=['GET'])
    def bancos(request)

    @action(methods=['GET'])
    def conceptos(request)
```

**ReportesViewSet:**
```python
class ReportesViewSet(viewsets.ViewSet):
    @action(methods=['POST'])
    def pila(request)                   # Archivo PILA formato 2388

    @action(methods=['POST'])
    def banco(request)                  # Dispersión bancaria

    @action(methods=['POST'])
    def desprendibles(request)          # PDFs de desprendibles

    @action(methods=['POST'])
    def provisiones(request)            # Reporte de provisiones

    @action(methods=['POST'])
    def consolidado(request)            # Consolidado de nómina

    @action(methods=['POST'])
    def costo_laboral(request)          # Costo laboral total

    @action(methods=['POST'])
    def ausentismo(request)             # Reporte de ausentismos

    @action(methods=['POST'])
    def horas_extras(request)           # Reporte de horas extras

    @action(methods=['POST'])
    def contabilizacion(request)        # Asiento contable de nómina
```

**DashboardViewSet:**
```python
class DashboardViewSet(viewsets.ViewSet):
    @action(methods=['GET'])
    def metricas(request)               # Métricas generales

    @action(methods=['GET'])
    def graficos(request)               # Datos para gráficos
```

**Serializadores (94+ total):**

Distribuidos en 7 archivos:
- `empleado_serializers.py`: 15 serializadores
- `nomina_serializers.py`: 18 serializadores
- `novedad_serializers.py`: 22 serializadores
- `prestaciones_serializers.py`: 12 serializadores
- `retroactivo_serializers.py`: 8 serializadores
- `catalogo_serializers.py`: 10 serializadores
- `reporte_serializers.py`: 9 serializadores

**URLs Configuradas:**

```python
# apps/nomina/urls.py
router = DefaultRouter()
router.register('empleados', EmpleadoViewSet, basename='empleado')
router.register('periodos', PeriodoNominaViewSet, basename='periodo-nomina')
router.register('nominas', NominaEmpleadoViewSet, basename='nomina-empleado')
router.register('novedades', NovedadViewSet, basename='novedad')
router.register('deducciones-fijas', DeduccionFijaViewSet, basename='deduccion-fija')
router.register('prestamos', PrestamoViewSet, basename='prestamo')
router.register('embargos', EmbargoViewSet, basename='embargo')
router.register('vacaciones/solicitudes', VacacionesViewSet, basename='vacaciones')
router.register('vacaciones/control', ControlVacacionesViewSet, basename='control-vacaciones')
router.register('liquidaciones-prestaciones', PrestacionesViewSet, basename='prestaciones')
router.register('retroactivos/simulaciones', RetroactivosViewSet, basename='retroactivos')
router.register('catalogos', CatalogosViewSet, basename='catalogos')
router.register('reportes', ReportesViewSet, basename='reportes')
router.register('dashboard', DashboardViewSet, basename='dashboard')

urlpatterns = router.urls
```

### FASE 6: Frontend (EN PROGRESO)

**Objetivo:** Desarrollar interfaz de usuario en React/TypeScript.

**Tipos TypeScript Implementados:**

**empleado.types.ts:**
```typescript
export interface Empleado {
  id: number;
  codigo: string;
  tipo_documento: TipoDocumento;
  numero_documento: string;
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  fecha_nacimiento: string;
  genero: Genero;
  estado_civil: EstadoCivil;

  // Información de contacto
  email?: string;
  telefono?: string;
  direccion?: string;
  ciudad?: string;

  // Información laboral
  fecha_ingreso: string;
  fecha_retiro?: string;
  cargo: string;
  area: string;
  salario_basico: number;
  tipo_salario: TipoSalario;
  tipo_contrato: TipoContrato;
  estado: EstadoEmpleado;

  // Información bancaria
  banco?: number;
  tipo_cuenta?: TipoCuenta;
  numero_cuenta?: string;

  // Seguridad social
  eps?: number;
  fondo_pension?: number;
  fondo_cesantias?: number;
  caja_compensacion?: number;
  arl?: number;
  clase_riesgo: ClaseRiesgo;

  // Metadata
  empresa: number;
  created_at: string;
  updated_at: string;
}

export type TipoDocumento = 'CC' | 'CE' | 'PA' | 'TI';
export type Genero = 'M' | 'F' | 'O';
export type EstadoCivil = 'S' | 'C' | 'U' | 'V' | 'D';
export type TipoSalario = 'ORDINARIO' | 'INTEGRAL';
export type TipoContrato = 'INDEFINIDO' | 'FIJO' | 'OBRA_LABOR' | 'PRESTACION_SERVICIOS';
export type EstadoEmpleado = 'ACTIVO' | 'RETIRADO' | 'SUSPENDIDO' | 'VACACIONES' | 'INCAPACITADO';
export type TipoCuenta = 'AHORROS' | 'CORRIENTE';
export type ClaseRiesgo = 'I' | 'II' | 'III' | 'IV' | 'V';
```

**nomina.types.ts:**
```typescript
export interface PeriodoNomina {
  id: number;
  codigo: string;
  year: number;
  mes: number;
  tipo_periodo: TipoPeriodo;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago: string;
  estado: EstadoPeriodo;
  empresa: number;
  dias_laborados: number;
}

export interface NominaEmpleado {
  id: number;
  periodo: number;
  empleado: number;
  dias_trabajados: number;

  // Devengos
  salario_basico: number;
  auxilio_transporte: number;
  horas_extras: number;
  recargos: number;
  comisiones: number;
  bonificaciones: number;
  otros_devengos: number;
  total_devengado: number;

  // Deducciones
  salud: number;
  pension: number;
  fsp: number;
  retencion_fuente: number;
  libranzas: number;
  embargos: number;
  otras_deducciones: number;
  total_deducciones: number;

  // Neto
  neto_pagar: number;

  // Provisiones (informativo)
  cesantias: number;
  intereses_cesantias: number;
  prima_servicios: number;
  vacaciones: number;

  // Aportes patronales (informativo)
  aporte_salud: number;
  aporte_pension: number;
  aporte_arl: number;
  aporte_caja: number;
  aporte_icbf: number;
  aporte_sena: number;
  aporte_esap: number;
  aporte_min_educacion: number;
}

export type TipoPeriodo = 'MENSUAL' | 'QUINCENAL';
export type EstadoPeriodo = 'ABIERTO' | 'CALCULADO' | 'APROBADO' | 'CERRADO';
```

**novedad.types.ts:**
```typescript
export interface Novedad {
  id: number;
  empleado: number;
  periodo: number;
  tipo: TipoNovedad;
  concepto: number;
  fecha_inicio: string;
  fecha_fin?: string;
  dias?: number;
  horas?: number;
  valor?: number;
  porcentaje?: number;
  observaciones?: string;
  estado: EstadoNovedad;
  documento_soporte?: string;
}

export type TipoNovedad =
  | 'HORA_EXTRA_DIURNA'
  | 'HORA_EXTRA_NOCTURNA'
  | 'HORA_EXTRA_DOMINICAL_DIURNA'
  | 'HORA_EXTRA_DOMINICAL_NOCTURNA'
  | 'RECARGO_NOCTURNO'
  | 'RECARGO_DOMINICAL'
  | 'INCAPACIDAD_EG'
  | 'INCAPACIDAD_AT'
  | 'INCAPACIDAD_EL'
  | 'LICENCIA_MATERNIDAD'
  | 'LICENCIA_PATERNIDAD'
  | 'LICENCIA_NO_REMUNERADA'
  | 'VACACIONES'
  | 'COMISION'
  | 'BONIFICACION'
  | 'PRESTAMO'
  | 'EMBARGO';

export type EstadoNovedad = 'PENDIENTE' | 'APROBADA' | 'RECHAZADA' | 'PROCESADA';
```

**prestaciones.types.ts:**
```typescript
export interface LiquidacionPrestaciones {
  id: number;
  empleado: number;
  fecha_liquidacion: string;
  fecha_retiro: string;
  dias_trabajados: number;

  // Cesantías
  cesantias: number;
  intereses_cesantias: number;

  // Prima
  prima_servicios: number;

  // Vacaciones
  vacaciones_dinero: number;
  vacaciones_compensadas: number;

  // Total
  total_prestaciones: number;
}

export interface SolicitudVacaciones {
  id: number;
  empleado: number;
  fecha_inicio: string;
  fecha_fin: string;
  dias_solicitados: number;
  estado: EstadoSolicitud;
  aprobado_por?: number;
  fecha_aprobacion?: string;
}

export type EstadoSolicitud = 'PENDIENTE' | 'APROBADA' | 'RECHAZADA';
```

**reportes.types.ts:**
```typescript
export interface ReporteRequest {
  periodo_id: number;
  tipo_reporte: TipoReporte;
  formato?: FormatoReporte;
  filtros?: FiltrosReporte;
}

export type TipoReporte =
  | 'PILA'
  | 'BANCO'
  | 'DESPRENDIBLES'
  | 'PROVISIONES'
  | 'CONSOLIDADO'
  | 'COSTO_LABORAL'
  | 'AUSENTISMO'
  | 'HORAS_EXTRAS'
  | 'CONTABILIZACION';

export type FormatoReporte = 'PDF' | 'EXCEL' | 'TXT' | 'CSV';
```

**Servicios Implementados:**

**empleadoService.ts:**
```typescript
import api from '@/services/api';
import { Empleado } from '../types/empleado.types';

export const empleadoService = {
  list: (params?: any) =>
    api.get<Empleado[]>('/nomina/empleados/', { params }),

  get: (id: number) =>
    api.get<Empleado>(`/nomina/empleados/${id}/`),

  create: (data: Partial<Empleado>) =>
    api.post<Empleado>('/nomina/empleados/', data),

  update: (id: number, data: Partial<Empleado>) =>
    api.put<Empleado>(`/nomina/empleados/${id}/`, data),

  delete: (id: number) =>
    api.delete(`/nomina/empleados/${id}/`),

  cambiarSalario: (id: number, data: { salario_nuevo: number, motivo: string }) =>
    api.post(`/nomina/empleados/${id}/cambiar_salario/`, data),

  cambiarCargo: (id: number, data: { cargo_nuevo: string, motivo: string }) =>
    api.post(`/nomina/empleados/${id}/cambiar_cargo/`, data),

  retirar: (id: number, data: { fecha_retiro: string, motivo: string }) =>
    api.post(`/nomina/empleados/${id}/retirar/`, data),

  reactivar: (id: number, data: { fecha_reingreso: string }) =>
    api.post(`/nomina/empleados/${id}/reactivar/`, data),
};
```

**novedadService.ts:**
```typescript
export const novedadService = {
  list: (params?: any) =>
    api.get('/nomina/novedades/', { params }),

  create: (data: Partial<Novedad>) =>
    api.post('/nomina/novedades/', data),

  aprobar: (id: number) =>
    api.post(`/nomina/novedades/${id}/aprobar/`),

  rechazar: (id: number, motivo: string) =>
    api.post(`/nomina/novedades/${id}/rechazar/`, { motivo }),
};
```

**periodoNominaService.ts:**
```typescript
export const periodoNominaService = {
  list: (params?: any) =>
    api.get('/nomina/periodos/', { params }),

  get: (id: number) =>
    api.get(`/nomina/periodos/${id}/`),

  create: (data: Partial<PeriodoNomina>) =>
    api.post('/nomina/periodos/', data),

  calcular: (id: number) =>
    api.post(`/nomina/periodos/${id}/calcular/`),

  aprobar: (id: number) =>
    api.post(`/nomina/periodos/${id}/aprobar/`),

  cerrar: (id: number) =>
    api.post(`/nomina/periodos/${id}/cerrar/`),

  reabrir: (id: number) =>
    api.post(`/nomina/periodos/${id}/reabrir/`),

  // Alias para compatibilidad
  liquidar: (id: number) =>
    api.post(`/nomina/periodos/${id}/calcular/`),
};
```

**prestacionesService.ts, reportesService.ts, catalogosService.ts, nominaDashboardService.ts** también implementados.

**Hooks Personalizados:**

**useEmpleados.ts:**
```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { empleadoService } from '../services/empleadoService';

export const useEmpleados = (params?: any) => {
  return useQuery({
    queryKey: ['empleados', params],
    queryFn: () => empleadoService.list(params),
  });
};

export const useEmpleado = (id: number) => {
  return useQuery({
    queryKey: ['empleado', id],
    queryFn: () => empleadoService.get(id),
    enabled: !!id,
  });
};

export const useCreateEmpleado = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: empleadoService.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['empleados'] });
    },
  });
};

export const useCambiarSalario = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: any }) =>
      empleadoService.cambiarSalario(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['empleados'] });
    },
  });
};
```

**useNovedades.ts, useNominaPeriodos.ts, useVacaciones.ts, useReportes.ts, useCatalogosNomina.ts** también implementados.

**Barrel Exports (index.ts):**
```typescript
// Types
export * from './types/empleado.types';
export * from './types/nomina.types';
export * from './types/novedad.types';
export * from './types/prestaciones.types';
export * from './types/reportes.types';

// Services
export * from './services/empleadoService';
export * from './services/novedadService';
export * from './services/periodoNominaService';
export * from './services/prestacionesService';
export * from './services/reportesService';
export * from './services/catalogosService';
export * from './services/nominaDashboardService';

// Hooks
export * from './hooks/useEmpleados';
export * from './hooks/useEmpleado';
export * from './hooks/useNovedades';
export * from './hooks/useNominaPeriodos';
export * from './hooks/useVacaciones';
export * from './hooks/useReportes';
export * from './hooks/useCatalogosNomina';
```

### FASE 7: Testing (EN PROGRESO)

**Objetivo:** Garantizar calidad mediante pruebas unitarias y de integración.

**Tests Implementados:**

**test_calculos_nomina.py (50+ tests):**

```python
class TestCalculosSalario(TestCase):
    def test_calcular_valor_hora_basico(self):
        """Calcula valor hora para jornada ordinaria"""
        salario = Decimal('1423500')
        valor_hora = calcular_valor_hora(salario, 30)
        esperado = salario / 240  # 30 días * 8 horas
        self.assertEqual(valor_hora, esperado)

    def test_salario_basico_proporcional(self):
        """Calcula salario proporcional por días trabajados"""
        salario = Decimal('2000000')
        salario_prop = calcular_salario_basico(salario, 15, 30)
        esperado = salario / 2
        self.assertEqual(salario_prop, esperado)

    def test_auxilio_transporte_con_tope(self):
        """Auxilio de transporte solo aplica para salarios <= 2 SMLMV"""
        # Salario bajo -> sí aplica
        salario_bajo = Decimal('1500000')
        auxilio = calcular_auxilio_transporte(salario_bajo, 30, PARAMETROS_2025)
        self.assertEqual(auxilio, Decimal('200000'))

        # Salario alto -> no aplica
        salario_alto = Decimal('3000000')
        auxilio = calcular_auxilio_transporte(salario_alto, 30, PARAMETROS_2025)
        self.assertEqual(auxilio, Decimal('0'))

class TestHorasExtras(TestCase):
    def test_hora_extra_diurna(self):
        """HED tiene recargo del 25%"""
        valor_hora = Decimal('5931.25')
        hed = calcular_hora_extra_diurna(valor_hora, 10)
        esperado = valor_hora * Decimal('1.25') * 10
        self.assertEqual(hed, esperado)

    def test_hora_extra_nocturna(self):
        """HEN tiene recargo del 75%"""
        valor_hora = Decimal('5931.25')
        hen = calcular_hora_extra_nocturna(valor_hora, 8)
        esperado = valor_hora * Decimal('1.75') * 8
        self.assertEqual(hen, esperado)

    def test_hora_extra_dominical_nocturna(self):
        """HENDF tiene recargo del 150%"""
        valor_hora = Decimal('5931.25')
        hendf = calcular_hora_extra_nocturna_dominical(valor_hora, 6)
        esperado = valor_hora * Decimal('2.50') * 6
        self.assertEqual(hendf, esperado)

class TestSeguridadSocial(TestCase):
    def test_ibc_basico(self):
        """IBC básico sin pagos no salariales"""
        devengos = {
            'salario_basico': Decimal('2000000'),
            'auxilio_transporte': Decimal('200000'),
        }
        ibc = calcular_ibc(devengos, PARAMETROS_2025)
        # Auxilio entra en IBC
        self.assertEqual(ibc, Decimal('2200000'))

    def test_ibc_con_ley_1393(self):
        """Ley 1393/2010: máximo 40% de pagos no salariales en IBC"""
        devengos = {
            'salario_basico': Decimal('2000000'),
            'bonificaciones': Decimal('1000000'),  # No salarial
        }
        ibc = calcular_ibc(devengos, PARAMETROS_2025)
        # 2,000,000 + min(1,000,000, 2,000,000 * 0.4) = 2,800,000
        self.assertEqual(ibc, Decimal('2800000'))

    def test_salud_empleado(self):
        """Aporte salud empleado 4%"""
        ibc = Decimal('2000000')
        salud = calcular_salud_empleado(ibc)
        self.assertEqual(salud, Decimal('80000'))

    def test_pension_empleado(self):
        """Aporte pensión empleado 4%"""
        ibc = Decimal('2000000')
        pension = calcular_pension_empleado(ibc)
        self.assertEqual(pension, Decimal('80000'))

    def test_fsp_escalonado(self):
        """FSP escalonado por rangos de salario"""
        # <= 4 SMLMV: no paga
        ibc_bajo = Decimal('5000000')
        fsp_bajo = calcular_fsp(ibc_bajo, Decimal('5000000'), PARAMETROS_2025)
        self.assertEqual(fsp_bajo, Decimal('0'))

        # Entre 4 y 16 SMLMV: 1%
        ibc_medio = Decimal('8000000')
        fsp_medio = calcular_fsp(ibc_medio, Decimal('8000000'), PARAMETROS_2025)
        self.assertEqual(fsp_medio, Decimal('80000'))

class TestRetencionFuente(TestCase):
    def test_retencion_basica(self):
        """Retención en la fuente Procedimiento 1"""
        salario = Decimal('3000000')
        retencion = calcular_retencion_fuente(
            salario,
            PARAMETROS_2025,
            dependientes=0,
            metodo='PROCEDIMIENTO_1'
        )
        # Debe aplicar tabla de retención
        self.assertGreater(retencion, Decimal('0'))

class TestAportesPatronales(TestCase):
    def test_aportes_sector_publico(self):
        """Aportes patronales sector público"""
        ibc = Decimal('2000000')
        salario = Decimal('2000000')
        aportes = calcular_aportes_patronales(
            ibc,
            salario,
            clase_riesgo='I',
            parametros=PARAMETROS_2025
        )

        # Salud 8.5%
        self.assertEqual(aportes['salud'], Decimal('170000'))

        # Pensión 12%
        self.assertEqual(aportes['pension'], Decimal('240000'))

        # Caja 4%
        self.assertEqual(aportes['caja'], Decimal('80000'))

        # ICBF 3%
        self.assertEqual(aportes['icbf'], Decimal('60000'))

        # SENA 0.5%
        self.assertEqual(aportes['sena'], Decimal('10000'))

        # ESAP 0.5%
        self.assertEqual(aportes['esap'], Decimal('10000'))

        # Min. Educación 1%
        self.assertEqual(aportes['min_educacion'], Decimal('20000'))

class TestProvisiones(TestCase):
    def test_provisiones_con_efecto_cascada(self):
        """Provisiones con efecto cascada del auxilio de transporte"""
        salario = Decimal('1423500')
        auxilio = Decimal('200000')
        provisiones = calcular_provisiones_mensuales(
            salario,
            auxilio,
            otros_devengos=Decimal('0'),
            dias_trabajados=30
        )

        # Base prestacional = salario + auxilio = 1,623,500
        base_prestacional = salario + auxilio

        # Cesantías 8.33% sobre base prestacional
        cesantias_esperadas = base_prestacional * Decimal('0.0833')
        self.assertAlmostEqual(
            provisiones['cesantias'],
            cesantias_esperadas,
            places=0
        )

        # Prima 8.33% sobre base prestacional
        prima_esperada = base_prestacional * Decimal('0.0833')
        self.assertAlmostEqual(
            provisiones['prima'],
            prima_esperada,
            places=0
        )

        # Vacaciones 4.17% SOLO sobre salario (NO incluye auxilio)
        vacaciones_esperadas = salario * Decimal('0.0417')
        self.assertAlmostEqual(
            provisiones['vacaciones'],
            vacaciones_esperadas,
            places=0
        )
```

**Cobertura de Tests:**
- Cálculos básicos: salario, valor hora, auxilio transporte
- Horas extras: todos los tipos (HED, HEN, HEDDF, HENDF)
- Recargos: nocturnos y dominicales
- Seguridad social: IBC, salud, pensión, FSP
- Retención en la fuente: Procedimiento 1
- Aportes patronales: sector público (8 conceptos)
- Provisiones: cesantías, intereses, prima, vacaciones (efecto cascada)
- Edge cases: salarios mínimos, integrales, días parciales

---

## Modelos de Datos

### Modelo Empleado

```python
class Empleado(models.Model):
    """Modelo principal de empleado"""
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    codigo = models.CharField(max_length=20)

    # Identificación
    tipo_documento = models.CharField(max_length=2, choices=TIPO_DOCUMENTO_CHOICES)
    numero_documento = models.CharField(max_length=20)
    primer_nombre = models.CharField(max_length=50)
    segundo_nombre = models.CharField(max_length=50, blank=True)
    primer_apellido = models.CharField(max_length=50)
    segundo_apellido = models.CharField(max_length=50, blank=True)
    fecha_nacimiento = models.DateField()
    genero = models.CharField(max_length=1, choices=GENERO_CHOICES)
    estado_civil = models.CharField(max_length=1, choices=ESTADO_CIVIL_CHOICES)

    # Contacto
    email = models.EmailField(blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    ciudad = models.CharField(max_length=100, blank=True)

    # Laboral
    fecha_ingreso = models.DateField()
    fecha_retiro = models.DateField(null=True, blank=True)
    cargo = models.CharField(max_length=100)
    area = models.CharField(max_length=100)
    salario_basico = models.DecimalField(max_digits=15, decimal_places=2)
    tipo_salario = models.CharField(max_length=10, choices=TIPO_SALARIO_CHOICES)
    tipo_contrato = models.CharField(max_length=20, choices=TIPO_CONTRATO_CHOICES)
    estado = models.CharField(max_length=20, choices=ESTADO_EMPLEADO_CHOICES)

    # Bancaria
    banco = models.ForeignKey('BancoNomina', null=True, blank=True, on_delete=models.SET_NULL)
    tipo_cuenta = models.CharField(max_length=10, choices=TIPO_CUENTA_CHOICES, blank=True)
    numero_cuenta = models.CharField(max_length=20, blank=True)

    # Seguridad Social
    eps = models.ForeignKey('EPS', null=True, blank=True, on_delete=models.SET_NULL)
    fondo_pension = models.ForeignKey('FondoPension', null=True, blank=True, on_delete=models.SET_NULL)
    fondo_cesantias = models.ForeignKey('FondoCesantias', null=True, blank=True, on_delete=models.SET_NULL)
    caja_compensacion = models.ForeignKey('CajaCompensacion', null=True, blank=True, on_delete=models.SET_NULL)
    arl = models.ForeignKey('ARL', null=True, blank=True, on_delete=models.SET_NULL)
    clase_riesgo = models.CharField(max_length=1, choices=CLASE_RIESGO_CHOICES, default='I')

    # Auditoría
    created_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='empleados_creados')
    updated_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='empleados_actualizados')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_empleados'
        unique_together = [['empresa', 'codigo'], ['empresa', 'numero_documento']]
        ordering = ['codigo']
```

### Modelo PeriodoNomina

```python
class PeriodoNomina(models.Model):
    """Periodo de liquidación de nómina"""
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    codigo = models.CharField(max_length=20)
    year = models.IntegerField()
    mes = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    tipo_periodo = models.CharField(max_length=10, choices=TIPO_PERIODO_CHOICES)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    fecha_pago = models.DateField()
    estado = models.CharField(max_length=20, choices=ESTADO_PERIODO_CHOICES, default='ABIERTO')
    dias_laborados = models.IntegerField(default=30)

    # Totales (se calculan al aprobar)
    total_devengado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_neto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_provisiones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_aportes_patronales = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    costo_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Auditoría
    created_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='periodos_creados')
    aprobado_por = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='periodos_aprobados')
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_periodos'
        unique_together = [['empresa', 'codigo']]
        ordering = ['-year', '-mes']
```

### Modelo NominaEmpleado

```python
class NominaEmpleado(models.Model):
    """Registro de nómina por empleado"""
    periodo = models.ForeignKey('PeriodoNomina', on_delete=models.CASCADE, related_name='nominas')
    empleado = models.ForeignKey('Empleado', on_delete=models.CASCADE, related_name='nominas')
    dias_trabajados = models.IntegerField(default=30)

    # Devengos
    salario_basico = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    auxilio_transporte = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    horas_extras = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    recargos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    comisiones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    bonificaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    otros_devengos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_devengado = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Deducciones
    salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    fsp = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    retencion_fuente = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    libranzas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    embargos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    otras_deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Neto
    neto_pagar = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Provisiones (informativo)
    cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    intereses_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Aportes patronales (informativo)
    aporte_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_arl = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_caja = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_icbf = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_sena = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_esap = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_min_educacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # IBC
    ibc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_empleados_nominas'
        unique_together = [['periodo', 'empleado']]
```

### Modelo Novedad

```python
class Novedad(models.Model):
    """Novedades de nómina (horas extras, incapacidades, etc.)"""
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    empleado = models.ForeignKey('Empleado', on_delete=models.CASCADE, related_name='novedades')
    periodo = models.ForeignKey('PeriodoNomina', on_delete=models.CASCADE, related_name='novedades')
    tipo = models.CharField(max_length=50, choices=TIPO_NOVEDAD_CHOICES)
    concepto = models.ForeignKey('ConceptoNomina', on_delete=models.SET_NULL, null=True)

    # Fechas
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)

    # Cantidades
    dias = models.IntegerField(null=True, blank=True)
    horas = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    valor = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    # Información adicional
    observaciones = models.TextField(blank=True)
    documento_soporte = models.CharField(max_length=255, blank=True)

    # Estado
    estado = models.CharField(max_length=20, choices=ESTADO_NOVEDAD_CHOICES, default='PENDIENTE')
    aprobado_por = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='novedades_aprobadas')
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, related_name='novedades_creadas')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_novedades'
        ordering = ['-created_at']
```

### Catálogos Principales

**ConceptoNomina:**
- 52 conceptos predefinidos
- Clasificación: DEVENGO / DEDUCCION
- Tipo: SALARIAL / NO_SALARIAL
- Cuenta contable asociada
- Activable por empresa

**EPS, FondoPension, FondoCesantias, CajaCompensacion, ARL:**
- Código entidad
- NIT
- Nombre
- Activo/Inactivo

**ParametrosAnuales:**
- SMLMV, Auxilio Transporte, UVT por año
- Topes IBC
- Porcentajes de seguridad social (pueden variar por año)

---

## Cálculos de Nómina

### Fórmulas Principales

#### Salario Básico Proporcional
```
Salario Proporcional = (Salario Mensual / Días del Periodo) * Días Trabajados
```

#### Valor Hora Ordinaria
```
Valor Hora = Salario Básico / (Días Trabajados * 8 horas)
```

#### Auxilio de Transporte
```
Si Salario Básico <= 2 * SMLMV:
    Auxilio = (Auxilio Transporte Legal / Días Periodo) * Días Trabajados
Sino:
    Auxilio = 0
```

#### Horas Extras
```
HED = Valor Hora * 1.25 * Horas
HEN = Valor Hora * 1.75 * Horas
HEDDF = Valor Hora * 2.00 * Horas
HENDF = Valor Hora * 2.50 * Horas
RN = Valor Hora * 0.35 * Horas
RDF = Valor Hora * 0.75 * Horas
```

#### IBC (Ingreso Base de Cotización)

```python
# Base salarial
base_salarial = salario_basico + auxilio_transporte

# Pagos no salariales con tope del 40% (Ley 1393/2010)
pagos_no_salariales = bonificaciones + comisiones + otros_no_salariales
tope_no_salarial = base_salarial * 0.40
pagos_no_salariales_limitados = min(pagos_no_salariales, tope_no_salarial)

# IBC final
IBC = base_salarial + pagos_no_salariales_limitados

# Topes legales
IBC = max(IBC, SMLMV)
IBC = min(IBC, 25 * SMLMV)
```

#### Seguridad Social
```
Salud Empleado = IBC * 4%
Pensión Empleado = IBC * 4%
```

#### Fondo de Solidaridad Pensional (FSP)

```python
if IBC <= 4 * SMLMV:
    FSP = 0
elif IBC <= 16 * SMLMV:
    FSP = IBC * 1%
elif IBC <= 17 * SMLMV:
    FSP = IBC * 1.2%
elif IBC <= 18 * SMLMV:
    FSP = IBC * 1.4%
elif IBC <= 19 * SMLMV:
    FSP = IBC * 1.6%
elif IBC <= 20 * SMLMV:
    FSP = IBC * 1.8%
else:
    FSP = IBC * 2%
```

#### Aportes Patronales (Sector Público)

```
Salud Patronal = IBC * 8.5%
Pensión Patronal = IBC * 12%
ARL = IBC * Tarifa según Clase Riesgo (0.522% - 6.96%)
Caja Compensación = IBC * 4%
ICBF = IBC * 3%
SENA = IBC * 0.5%
ESAP = IBC * 0.5%
Min. Educación = IBC * 1%
```

#### Provisiones Mensuales con Efecto Cascada

```python
# Base prestacional incluye auxilio de transporte
base_prestacional = salario_basico + auxilio_transporte + otros_salariales

# Cesantías: 8.33% mensual sobre base prestacional
cesantias = base_prestacional * 0.0833

# Intereses Cesantías: 1% anual sobre cesantías acumuladas
intereses_cesantias = cesantias_acumuladas * 0.01 / 12

# Prima de Servicios: 8.33% mensual sobre base prestacional
prima = base_prestacional * 0.0833

# Vacaciones: 4.17% mensual SOLO sobre salario básico (sin auxilio)
vacaciones = salario_basico * 0.0417
```

### Retención en la Fuente (Procedimiento 1)

**Pasos:**
1. Calcular ingreso laboral gravable mensual
2. Restar deducciones (aportes obligatorios, intereses vivienda, etc.)
3. Restar 25% como renta exenta
4. Proyectar anualmente
5. Aplicar tabla de retención
6. Dividir entre 12 meses

**Tabla de Retención 2025:**
| Rango UVT | Tarifa Marginal |
|-----------|----------------|
| > 0 - 95 UVT | 0% |
| > 95 - 150 UVT | 19% |
| > 150 - 360 UVT | 28% |
| > 360 - 640 UVT | 33% |
| > 640 - 945 UVT | 35% |
| > 945 - 2300 UVT | 37% |
| > 2300 UVT | 39% |

---

## Endpoints API

### Base URL
```
/api/nomina/
```

### Empleados

**Listar empleados**
```http
GET /api/nomina/empleados/
Query Params:
  - estado: ACTIVO | RETIRADO | SUSPENDIDO
  - cargo: string
  - area: string
  - search: string (busca en nombre, documento, código)
  - ordering: codigo | salario_basico | fecha_ingreso
  - page: int
  - page_size: int
```

**Obtener empleado**
```http
GET /api/nomina/empleados/{id}/
```

**Crear empleado**
```http
POST /api/nomina/empleados/
Body: EmpleadoSerializer
```

**Actualizar empleado**
```http
PUT /api/nomina/empleados/{id}/
Body: EmpleadoSerializer (parcial)
```

**Cambiar salario**
```http
POST /api/nomina/empleados/{id}/cambiar_salario/
Body: {
  "salario_nuevo": decimal,
  "motivo": string,
  "fecha_efectiva": date
}
```

**Cambiar cargo**
```http
POST /api/nomina/empleados/{id}/cambiar_cargo/
Body: {
  "cargo_nuevo": string,
  "motivo": string,
  "fecha_efectiva": date
}
```

**Retirar empleado**
```http
POST /api/nomina/empleados/{id}/retirar/
Body: {
  "fecha_retiro": date,
  "motivo": string,
  "liquidar_prestaciones": boolean
}
```

**Reactivar empleado**
```http
POST /api/nomina/empleados/{id}/reactivar/
Body: {
  "fecha_reingreso": date,
  "cargo": string,
  "salario_basico": decimal
}
```

### Periodos de Nómina

**Listar periodos**
```http
GET /api/nomina/periodos/
Query Params:
  - year: int
  - mes: int
  - estado: ABIERTO | CALCULADO | APROBADO | CERRADO
  - tipo_periodo: MENSUAL | QUINCENAL
```

**Obtener periodo**
```http
GET /api/nomina/periodos/{id}/
```

**Crear periodo**
```http
POST /api/nomina/periodos/
Body: {
  "year": int,
  "mes": int,
  "tipo_periodo": "MENSUAL" | "QUINCENAL",
  "fecha_inicio": date,
  "fecha_fin": date,
  "fecha_pago": date,
  "dias_laborados": int
}
```

**Calcular nómina del periodo**
```http
POST /api/nomina/periodos/{id}/calcular/
Body: {
  "recalcular": boolean  // Opcional, default false
}
Response: {
  "success": true,
  "total_empleados": int,
  "total_devengado": decimal,
  "total_deducciones": decimal,
  "total_neto": decimal,
  "total_provisiones": decimal,
  "total_aportes": decimal,
  "costo_total": decimal
}
```

**Aprobar nómina**
```http
POST /api/nomina/periodos/{id}/aprobar/
Response: {
  "success": true,
  "message": "Nómina aprobada exitosamente",
  "fecha_aprobacion": datetime
}
```

**Cerrar periodo**
```http
POST /api/nomina/periodos/{id}/cerrar/
```

**Reabrir periodo**
```http
POST /api/nomina/periodos/{id}/reabrir/
Body: {
  "motivo": string
}
```

### Nóminas de Empleados

**Listar nóminas de un periodo**
```http
GET /api/nomina/nominas/?periodo={periodo_id}
```

**Obtener nómina de empleado**
```http
GET /api/nomina/nominas/{id}/
```

**Detalle completo (incluye devengos/deducciones)**
```http
GET /api/nomina/nominas/{id}/detalle/
Response: {
  "nomina": NominaEmpleadoSerializer,
  "detalles_devengos": [DetalleNominaSerializer],
  "detalles_deducciones": [DetalleNominaSerializer],
  "empleado": EmpleadoSerializer
}
```

### Novedades

**Listar novedades**
```http
GET /api/nomina/novedades/
Query Params:
  - periodo: int
  - empleado: int
  - tipo: TipoNovedad
  - estado: PENDIENTE | APROBADA | RECHAZADA | PROCESADA
```

**Crear novedad**
```http
POST /api/nomina/novedades/
Body: NovedadSerializer
```

**Aprobar novedad**
```http
POST /api/nomina/novedades/{id}/aprobar/
```

**Rechazar novedad**
```http
POST /api/nomina/novedades/{id}/rechazar/
Body: {
  "motivo": string
}
```

### Deducciones Fijas

```http
GET /api/nomina/deducciones-fijas/
POST /api/nomina/deducciones-fijas/
PUT /api/nomina/deducciones-fijas/{id}/
DELETE /api/nomina/deducciones-fijas/{id}/
```

### Préstamos

```http
GET /api/nomina/prestamos/
POST /api/nomina/prestamos/
GET /api/nomina/prestamos/{id}/
PUT /api/nomina/prestamos/{id}/
DELETE /api/nomina/prestamos/{id}/
```

### Embargos

```http
GET /api/nomina/embargos/
POST /api/nomina/embargos/
GET /api/nomina/embargos/{id}/
PUT /api/nomina/embargos/{id}/
DELETE /api/nomina/embargos/{id}/
```

### Vacaciones

**Consultar saldo**
```http
GET /api/nomina/vacaciones/control/?empleado={empleado_id}
```

**Solicitar vacaciones**
```http
POST /api/nomina/vacaciones/solicitudes/
Body: {
  "empleado": int,
  "fecha_inicio": date,
  "fecha_fin": date,
  "dias_solicitados": int
}
```

**Listar solicitudes**
```http
GET /api/nomina/vacaciones/solicitudes/
Query Params:
  - empleado: int
  - estado: PENDIENTE | APROBADA | RECHAZADA
```

### Prestaciones Sociales

**Liquidar prestaciones al retiro**
```http
POST /api/nomina/liquidaciones-prestaciones/
Body: {
  "empleado": int,
  "fecha_liquidacion": date,
  "fecha_retiro": date
}
Response: LiquidacionPrestacionesSerializer
```

**Calcular prestaciones (sin liquidar)**
```http
POST /api/nomina/liquidaciones-prestaciones/calcular/
Body: {
  "empleado": int,
  "fecha_corte": date
}
```

### Retroactivos

**Crear simulación**
```http
POST /api/nomina/retroactivos/simulaciones/
Body: {
  "tipo_incremento": "UNIFORME" | "ESCALA" | "SMLMV",
  "porcentaje": decimal (si uniforme),
  "valor_fijo": decimal (si fijo),
  "fecha_efectiva": date,
  "periodo_hasta": int,
  "incluir_retirados": boolean
}
```

**Simular cálculo**
```http
POST /api/nomina/retroactivos/simulaciones/{id}/simular/
Response: {
  "simulacion": SimulacionRetroactivoSerializer,
  "resultados": [ResultadoEmpleadoSerializer],
  "totales": {
    "total_empleados": int,
    "total_diferencias": decimal,
    "total_aportes": decimal,
    "impacto_presupuestal": decimal
  }
}
```

**Aplicar retroactivo**
```http
POST /api/nomina/retroactivos/simulaciones/{id}/aplicar/
Body: {
  "periodo_destino": int,
  "generar_pila": boolean
}
```

### Catálogos

**EPS**
```http
GET /api/nomina/catalogos/eps/
```

**Fondos de Pensión**
```http
GET /api/nomina/catalogos/fondos-pension/
```

**Fondos de Cesantías**
```http
GET /api/nomina/catalogos/fondos-cesantias/
```

**Cajas de Compensación**
```http
GET /api/nomina/catalogos/cajas-compensacion/
```

**ARL**
```http
GET /api/nomina/catalogos/arl/
```

**Bancos**
```http
GET /api/nomina/catalogos/bancos/
```

**Conceptos de Nómina**
```http
GET /api/nomina/catalogos/conceptos/
Query Params:
  - tipo: DEVENGO | DEDUCCION
  - clasificacion: SALARIAL | NO_SALARIAL
  - activo: boolean
```

### Reportes

**Archivo PILA (formato 2388)**
```http
POST /api/nomina/reportes/pila/
Body: {
  "periodo": int,
  "tipo_archivo": "TIPO_2"  // Tipo 2 para planilla normal
}
Response: {
  "archivo": base64_string,
  "nombre_archivo": string,
  "registros": int
}
```

**Dispersión bancaria**
```http
POST /api/nomina/reportes/banco/
Body: {
  "periodo": int,
  "formato": "ACH" | "CSV",
  "banco": int  // Opcional, filtra por banco
}
```

**Desprendibles de pago**
```http
POST /api/nomina/reportes/desprendibles/
Body: {
  "periodo": int,
  "empleados": [int]  // Opcional, todos si no se especifica
}
Response: {
  "archivos": [
    {
      "empleado_id": int,
      "nombre_empleado": string,
      "pdf": base64_string
    }
  ]
}
```

**Reporte de provisiones**
```http
POST /api/nomina/reportes/provisiones/
Body: {
  "periodo": int,
  "formato": "PDF" | "EXCEL"
}
```

**Consolidado de nómina**
```http
POST /api/nomina/reportes/consolidado/
Body: {
  "periodo": int,
  "formato": "PDF" | "EXCEL",
  "incluir_detalle": boolean
}
```

**Asiento contable**
```http
POST /api/nomina/reportes/contabilizacion/
Body: {
  "periodo": int
}
Response: {
  "asiento": AsientoContableSerializer,
  "detalle": [DetalleAsientoSerializer]
}
```

**Reporte de ausentismo**
```http
POST /api/nomina/reportes/ausentismo/
Body: {
  "fecha_inicio": date,
  "fecha_fin": date,
  "tipo_ausentismo": ["INCAPACIDAD_EG", "VACACIONES", ...]  // Opcional
}
```

**Reporte de horas extras**
```http
POST /api/nomina/reportes/horas_extras/
Body: {
  "periodo": int,
  "formato": "PDF" | "EXCEL"
}
```

**Costo laboral**
```http
POST /api/nomina/reportes/costo_laboral/
Body: {
  "periodo": int,
  "agrupar_por": "EMPLEADO" | "CARGO" | "AREA"
}
```

### Dashboard

**Métricas generales**
```http
GET /api/nomina/dashboard/metricas/
Response: {
  "total_empleados_activos": int,
  "total_empleados_retirados": int,
  "nomina_mes_actual": decimal,
  "provisiones_mes_actual": decimal,
  "costo_total_mes_actual": decimal,
  "variacion_vs_mes_anterior": decimal
}
```

**Datos para gráficos**
```http
GET /api/nomina/dashboard/graficos/
Query Params:
  - tipo: "COSTO_NOMINA" | "CONTRATACIONES" | "AUSENTISMO"
  - meses: int (últimos N meses, default 6)
```

---

## Normatividad Colombiana Implementada

### Constitución y Leyes Generales

1. **Constitución Política de Colombia (1991)**
   - Artículo 53: Principios mínimos fundamentales del trabajo
   - Artículo 48: Sistema de seguridad social

2. **Código Sustantivo del Trabajo**
   - Jornada laboral, descansos, horas extras
   - Salario mínimo legal
   - Prestaciones sociales

### Normatividad de Nómina

3. **Ley 50 de 1990**
   - Sistema de cesantías
   - Fondos de cesantías privados
   - Liquidación anual (31 de diciembre)
   - Pago de intereses (31 de enero)

4. **Ley 100 de 1993**
   - Sistema General de Seguridad Social en Salud
   - Sistema General de Pensiones
   - Aportes empleado y empleador

5. **Ley 1393 de 2010**
   - Artículo 30: Regla del 40% para pagos no salariales en IBC
   - Límite a inclusión de bonificaciones en base de cotización

6. **Ley 1607 de 2012**
   - Reforma tributaria
   - Retención en la fuente laboral
   - Exención de aportes ICBF/SENA para empresas privadas (NO aplica sector público)

7. **Ley 1527 de 2012**
   - Topes para libranzas y descuentos voluntarios
   - Máximo 50% del salario para libranzas

### Normatividad Específica Sector Público

8. **Decreto Ley 1045 de 1978**
   - Régimen de prestaciones sociales de empleados públicos
   - Prima de navidad
   - Prima de vacaciones
   - Prima de servicios

9. **Decreto 2351 de 2014** (derogado por Decreto 2278 de 2018)
   - Prima de servicios sector público
   - Cálculo semestral

10. **Decreto 2278 de 2018**
    - Actualización prima de servicios sector público
    - 30 días por semestre (15 días en junio, 15 días en diciembre)

11. **Decreto 330 de 2018**
    - Prima de navidad: 30 días de salario (diciembre)
    - Bonificación por recreación: 2 salarios mínimos (junio)
    - Prima de vacaciones: 15 días de salario

12. **Decreto 473 de 2022**
    - Bonificación por servicios prestados
    - 50% del salario mensual para empleados que ganen hasta 2 SMLMV
    - 35% del salario mensual para empleados que ganen más de 2 SMLMV
    - Pago en junio y diciembre (proporcional)

### Seguridad Social

13. **Resolución 2388 de 2016 (Min. Salud)**
    - Formato de planilla PILA
    - Campos obligatorios
    - Validaciones

14. **Decreto 1295 de 1994**
    - Sistema General de Riesgos Profesionales (hoy Riesgos Laborales)
    - Clasificación de empresas por clase de riesgo (I a V)
    - Tarifas de cotización ARL

15. **Ley 797 de 2003**
    - Reforma al sistema pensional
    - Incremento de aportes a pensión (16% total)

16. **Ley 1122 de 2007**
    - Reforma del sistema de salud
    - Aportes a salud (12.5% total)

### Aportes Parafiscales Sector Público

17. **Ley 21 de 1982** - ESAP
    - Aporte 0.5% del IBC para capacitación de servidores públicos

18. **Decreto 1848 de 1969** - Ministerio de Educación
    - Aporte 1% del IBC para fomento, capacitación y bienestar

19. **Ley 27 de 1974** - ICBF
    - Aporte 3% del IBC (sector público sí aporta)

20. **Ley 119 de 1994** - SENA
    - Aporte 0.5% del IBC (sector público sí aporta)

### Retención en la Fuente

21. **Estatuto Tributario (Decreto 624 de 1989)**
    - Retención en la fuente para asalariados
    - Procedimiento 1 (método ordinario)
    - Procedimiento 2 (método simplificado)

22. **Decreto 1625 de 2016**
    - Unificación normativa tributaria
    - Tabla de retención en la fuente

### Embargos

23. **Código General del Proceso (Ley 1564 de 2012)**
    - Embargos de salarios
    - Prioridades: alimentos > cooperativas > créditos civiles
    - Topes: 50% para alimentos, 20% para otros

24. **Ley 546 de 1999**
    - Embargos por créditos de vivienda

### Vacaciones

25. **Código Sustantivo del Trabajo - Artículo 186**
    - 15 días hábiles de vacaciones por año
    - Compensación en dinero solo al retiro

### Salarios y Jornadas

26. **Decreto que fija SMLMV cada año**
    - Para 2025: Decreto que establece SMLMV en $1,423,500
    - Auxilio de transporte 2025: $200,000

27. **Ley 50 de 1990 - Artículo 18**
    - Salario integral: mínimo 10 SMLMV + 30% factor prestacional

### Implementación en GESPRECON

Todas estas normas están implementadas en:
- **Cálculos:** `calculos_nomina_service.py`, `deducciones_service.py`, `embargo_service.py`
- **Constantes:** `nomina_constants.py` (PARAMETROS_2025)
- **Validaciones:** Validadores de dominio y serializers
- **Tests:** `test_calculos_nomina.py` con casos de prueba para cada norma

---

## Integración con Otros Módulos

### Integración con Módulo Presupuestal

**Objetivo:** Vincular el gasto de nómina con la ejecución presupuestal mediante Registros Presupuestales (RP) y Obligaciones Presupuestales (OP).

**Flujo:**

1. **Aprobación de Nómina → Crear RP**
   ```
   Al aprobar un periodo de nómina:
   - Se genera automáticamente un RP por el valor total de la nómina
   - Rubro presupuestal: configurado en ConfiguracionNomina
   - Valor: total_neto + aportes_patronales + provisiones
   - Beneficiario: múltiple (todos los empleados)
   - Objeto: "Pago de nómina periodo {codigo_periodo}"
   ```

2. **Generación de OP Individual por Empleado**
   ```
   Por cada empleado en la nómina aprobada:
   - Se crea una OP vinculada al RP de nómina
   - Valor: neto_pagar del empleado
   - Beneficiario: empleado (vinculado a módulo beneficiarios)
   - Estado: ELABORADA
   ```

3. **Causación de Nómina → OP a CAUSADA**
   ```
   Al cerrar el periodo de nómina:
   - Todas las OP pasan a estado CAUSADA
   - Se genera asiento contable automático
   ```

4. **Pago de Nómina → Crear PP**
   ```
   Al registrar el pago (dispersión bancaria):
   - Se crean Pagos Presupuestales (PP) por cada OP
   - Método de pago: TRANSFERENCIA
   - Banco y cuenta del empleado
   ```

**Configuración:**

```python
class ConfiguracionNomina(models.Model):
    # ... otros campos

    # Presupuestal
    rubro_presupuestal_nomina = models.ForeignKey('presupuestal.Rubro', on_delete=models.SET_NULL, null=True)
    rubro_aportes_patronales = models.ForeignKey('presupuestal.Rubro', on_delete=models.SET_NULL, null=True, related_name='rubro_aportes')
    rubro_provisiones = models.ForeignKey('presupuestal.Rubro', on_delete=models.SET_NULL, null=True, related_name='rubro_provisiones')

    generar_rp_automatico = models.BooleanField(default=True)
    generar_op_por_empleado = models.BooleanField(default=True)
```

**Endpoints de Integración:**

```python
# En PeriodoNominaViewSet
@action(methods=['POST'], detail=True)
def crear_rp_presupuestal(self, request, pk=None):
    """Crea RP en módulo presupuestal por el total de la nómina"""
    periodo = self.get_object()

    # Validar que la nómina esté aprobada
    if periodo.estado != 'APROBADO':
        return Response({'error': 'La nómina debe estar aprobada'}, status=400)

    # Crear RP
    rp_data = {
        'rubro': periodo.empresa.configuracion_nomina.rubro_presupuestal_nomina,
        'valor': periodo.costo_total,
        'objeto': f'Pago de nómina {periodo.codigo}',
        'fecha_inicio': periodo.fecha_inicio,
        'fecha_fin': periodo.fecha_fin,
        # ... otros campos
    }

    # Llamar al servicio del módulo presupuestal
    rp = presupuestal_service.crear_rp(rp_data, request.user)

    # Vincular RP al periodo
    periodo.rp_presupuestal = rp
    periodo.save()

    return Response({'rp_id': rp.id, 'rp_numero': rp.numero})

@action(methods=['POST'], detail=True)
def crear_ops_empleados(self, request, pk=None):
    """Crea OP por cada empleado vinculada al RP de nómina"""
    periodo = self.get_object()

    if not periodo.rp_presupuestal:
        return Response({'error': 'Debe crear el RP primero'}, status=400)

    ops_creadas = []
    for nomina in periodo.nominas.all():
        # Obtener o crear beneficiario en módulo beneficiarios
        beneficiario = beneficiarios_service.obtener_o_crear_empleado(nomina.empleado)

        # Crear OP
        op = presupuestal_service.crear_op({
            'rp': periodo.rp_presupuestal,
            'beneficiario': beneficiario,
            'valor': nomina.neto_pagar,
            'objeto': f'Pago nómina empleado {nomina.empleado.nombre_completo}',
        }, request.user)

        ops_creadas.append(op)

        # Vincular OP a la nómina del empleado
        nomina.op_presupuestal = op
        nomina.save()

    return Response({
        'ops_creadas': len(ops_creadas),
        'total_valor': sum(op.valor for op in ops_creadas)
    })
```

### Integración con Módulo Beneficiarios

**Objetivo:** Unificar la gestión de personas (empleados son un tipo de beneficiario).

**Mapeo:**

```python
# En EmpleadoRepository
def sincronizar_con_beneficiarios(self, empleado):
    """Sincroniza datos del empleado con el módulo de beneficiarios"""
    beneficiario_data = {
        'tipo_identificacion': empleado.tipo_documento,
        'numero_identificacion': empleado.numero_documento,
        'primer_nombre': empleado.primer_nombre,
        'segundo_nombre': empleado.segundo_nombre,
        'primer_apellido': empleado.primer_apellido,
        'segundo_apellido': empleado.segundo_apellido,
        'tipo_beneficiario': 'EMPLEADO',
        'email': empleado.email,
        'telefono': empleado.telefono,
        'direccion': empleado.direccion,
        'ciudad': empleado.ciudad,
        # Datos bancarios
        'banco': empleado.banco,
        'tipo_cuenta': empleado.tipo_cuenta,
        'numero_cuenta': empleado.numero_cuenta,
    }

    # Crear o actualizar en módulo beneficiarios
    beneficiario = beneficiarios_service.crear_o_actualizar(beneficiario_data)

    # Guardar referencia
    empleado.beneficiario_id = beneficiario.id
    empleado.save()
```

**Ventajas:**
- No duplicar información de personas
- Usar validaciones centralizadas (NIT, cédula, etc.)
- Facilitar reportes consolidados
- Simplificar dispersión bancaria (un solo archivo para todos los beneficiarios)

### Integración con Módulo Contable

**Objetivo:** Generar asientos contables automáticos por la nómina.

**Asiento Tipo:**

```
DEBE:
  510506 - Sueldos y Salarios                     $XXX
  510527 - Auxilio de Transporte                  $XXX
  510530 - Horas Extras                           $XXX
  510570 - Aportes Salud (Empleador)              $XXX
  510572 - Aportes Pensión (Empleador)            $XXX
  510575 - ARL                                     $XXX
  510578 - Caja Compensación                      $XXX
  510581 - ICBF                                    $XXX
  510584 - SENA                                    $XXX
  511025 - Cesantías                              $XXX
  511030 - Intereses sobre Cesantías              $XXX
  511035 - Prima de Servicios                     $XXX
  511040 - Vacaciones                             $XXX

HABER:
  233605 - Salud por Pagar                        $XXX
  233610 - Pensión por Pagar                      $XXX
  233615 - Fondo Solidaridad Pensional            $XXX
  233625 - Retención en la Fuente                 $XXX
  233695 - Otras Deducciones                      $XXX
  237005 - Salarios por Pagar                     $XXX (neto)
  2505xx - Salud por Pagar (Empleador)            $XXX
  2510xx - Pensión por Pagar (Empleador)          $XXX
  2515xx - ARL por Pagar                          $XXX
  2520xx - Caja por Pagar                         $XXX
  2525xx - ICBF por Pagar                         $XXX
  2530xx - SENA por Pagar                         $XXX
  261005 - Cesantías por Pagar                    $XXX
  261010 - Intereses Cesantías por Pagar          $XXX
  261015 - Prima de Servicios por Pagar           $XXX
  261020 - Vacaciones por Pagar                   $XXX
```

**Configuración de Cuentas:**

```python
class ConfiguracionContable(models.Model):
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)

    # Cuentas de gasto (DEBE)
    cuenta_sueldos = models.CharField(max_length=20, default='510506')
    cuenta_auxilio_transporte = models.CharField(max_length=20, default='510527')
    cuenta_horas_extras = models.CharField(max_length=20, default='510530')
    cuenta_aporte_salud = models.CharField(max_length=20, default='510570')
    cuenta_aporte_pension = models.CharField(max_length=20, default='510572')
    cuenta_aporte_arl = models.CharField(max_length=20, default='510575')
    cuenta_aporte_caja = models.CharField(max_length=20, default='510578')
    cuenta_aporte_icbf = models.CharField(max_length=20, default='510581')
    cuenta_aporte_sena = models.CharField(max_length=20, default='510584')
    cuenta_cesantias = models.CharField(max_length=20, default='511025')
    cuenta_intereses_cesantias = models.CharField(max_length=20, default='511030')
    cuenta_prima = models.CharField(max_length=20, default='511035')
    cuenta_vacaciones = models.CharField(max_length=20, default='511040')

    # Cuentas de pasivo (HABER)
    cuenta_salud_por_pagar = models.CharField(max_length=20, default='233605')
    cuenta_pension_por_pagar = models.CharField(max_length=20, default='233610')
    cuenta_fsp_por_pagar = models.CharField(max_length=20, default='233615')
    cuenta_retencion_por_pagar = models.CharField(max_length=20, default='233625')
    cuenta_salarios_por_pagar = models.CharField(max_length=20, default='237005')
    # ... otras cuentas de pasivo
```

---

## Trabajo Pendiente

### Frontend (Prioridad Alta)

**Páginas Principales a Desarrollar:**

1. **Dashboard de Nómina** (`/nomina/dashboard`)
   - Métricas generales (empleados activos, costo nómina, variación)
   - Gráficos de tendencias
   - Accesos rápidos

2. **Gestión de Empleados** (`/nomina/empleados`)
   - Lista con filtros y búsqueda
   - Formulario de creación/edición
   - Vista de detalle con tabs:
     - Información general
     - Historial salarial
     - Historial de cargos
     - Nóminas históricas
     - Documentos

3. **Periodos de Nómina** (`/nomina/periodos`)
   - Lista de periodos con estados
   - Creación de periodo
   - Vista de detalle con:
     - Resumen del periodo
     - Listado de empleados y cálculos
     - Acciones (calcular, aprobar, cerrar)
     - Generación de reportes

4. **Gestión de Novedades** (`/nomina/novedades`)
   - Formulario dinámico según tipo de novedad
   - Lista con filtros por periodo, empleado, tipo
   - Aprobación masiva o individual

5. **Liquidación de Prestaciones** (`/nomina/prestaciones`)
   - Formulario de liquidación al retiro
   - Consulta de saldos actuales
   - Historial de liquidaciones

6. **Retroactivos** (`/nomina/retroactivos`)
   - Wizard de simulación
   - Vista de resultados por empleado
   - Aplicación a periodos

7. **Reportes** (`/nomina/reportes`)
   - Generación de PILA
   - Dispersión bancaria
   - Desprendibles de pago
   - Consolidados
   - Asientos contables

**Componentes Reutilizables a Crear:**
- `EmpleadoSelector`: Selector de empleados con búsqueda
- `PeriodoSelector`: Selector de periodos
- `ConceptoSelector`: Selector de conceptos de nómina
- `CatalogoSelector`: Selector genérico de catálogos (EPS, AFP, etc.)
- `ResumenNomina`: Card con resumen de cálculos
- `DetalleNominaTable`: Tabla de devengos y deducciones
- `NovedadForm`: Formulario dinámico de novedades

### Testing (Prioridad Alta)

**Tests de Integración:**
```python
# test_integration_nomina.py
class TestIntegracionNominaCompleta(TestCase):
    """Tests de flujo completo de nómina"""

    def test_flujo_completo_calculo_nomina(self):
        """Test del flujo completo: crear periodo → cargar empleados →
        registrar novedades → calcular → aprobar → cerrar"""

    def test_integracion_con_presupuestal(self):
        """Test de creación de RP y OP desde nómina aprobada"""

    def test_integracion_con_beneficiarios(self):
        """Test de sincronización de empleados con beneficiarios"""
```

**Tests E2E Frontend:**
```typescript
// e2e/nomina.spec.ts
describe('Módulo de Nómina', () => {
  test('Crear periodo y calcular nómina completa', async ({ page }) => {
    // ...
  });

  test('Registrar novedades y recalcular', async ({ page }) => {
    // ...
  });

  test('Generar y descargar reporte PILA', async ({ page }) => {
    // ...
  });
});
```

### Optimización de Performance (Prioridad Media)

**Cálculo Masivo:**
- Implementar cálculo asíncrono con Celery para periodos con muchos empleados
- Progress bar en frontend
- Notificación cuando termine el cálculo

**Consultas Optimizadas:**
- `select_related` y `prefetch_related` en todos los querysets
- Índices en campos frecuentemente filtrados
- Cache de catálogos

### Data Seeding (Prioridad Media)

**Management Commands:**

```python
# crear_datos_nomina_prueba.py
class Command(BaseCommand):
    help = 'Crea datos de prueba para el módulo de nómina'

    def handle(self, *args, **options):
        # Crear 50 empleados de ejemplo
        # Crear catálogos completos
        # Crear periodo actual
        # Generar novedades aleatorias
        # Calcular nómina
```

### Documentación Adicional (Prioridad Baja)

- Manual de usuario (español)
- Video tutoriales
- FAQ
- Guía de solución de problemas

### Mejoras Futuras

**Módulo de Contratación:**
- Proceso de selección
- Firma digital de contratos
- Gestión documental

**Módulo de Evaluación de Desempeño:**
- Evaluaciones periódicas
- Feedback 360
- Planes de mejora

**Módulo de Capacitación:**
- Plan de capacitación anual
- Registro de asistencias
- Certificados

**Reportes Avanzados:**
- Indicadores de gestión (rotación, ausentismo, costo por área)
- Dashboard ejecutivo
- Alertas automáticas (contratos próximos a vencer, vacaciones no disfrutadas)

**Integración con Sistemas Externos:**
- Importación desde PILA (validar coherencia)
- Integración con relojes biométricos
- API pública para terceros

---

## Notas Técnicas

### Multi-Tenant

Todos los modelos de nómina heredan el aislamiento por `empresa`:

```python
# En todos los ViewSets
def get_queryset(self):
    user_empresa = getattr(self.request.user, 'empresa', None)
    if not user_empresa:
        return self.queryset.none()
    return self.queryset.filter(empresa=user_empresa)

def perform_create(self, serializer):
    user_empresa = getattr(self.request.user, 'empresa', None)
    serializer.save(empresa=user_empresa, created_by=self.request.user)
```

### Trazabilidad

Todos los cambios críticos se registran:

```python
# Histórico de salarios
class HistoricoSalario(models.Model):
    empleado = models.ForeignKey('Empleado', on_delete=models.CASCADE)
    salario_anterior = models.DecimalField(max_digits=15, decimal_places=2)
    salario_nuevo = models.DecimalField(max_digits=15, decimal_places=2)
    fecha_efectiva = models.DateField()
    motivo = models.CharField(max_length=200)
    created_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

# Histórico de cargos
class HistoricoCargo(models.Model):
    empleado = models.ForeignKey('Empleado', on_delete=models.CASCADE)
    cargo_anterior = models.CharField(max_length=100)
    cargo_nuevo = models.CharField(max_length=100)
    fecha_efectiva = models.DateField()
    motivo = models.CharField(max_length=200)
    created_by = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

### Manejo de Fechas

El módulo usa el sistema de fechas de Colombia (timezone America/Bogota) del proyecto principal. Ver sección "Date and Timezone Management" en CLAUDE.md principal.

```python
from apps.comun.utils.timezone_utils import get_colombia_date_today

# En modelos
fecha_elaboracion = models.DateField(default=get_colombia_date_today)

# En serializers (usar NaiveDateField)
from apps.comun.serializers.fields import NaiveDateField

class EmpleadoSerializer(serializers.ModelSerializer):
    fecha_ingreso = NaiveDateField(required=True)
    fecha_retiro = NaiveDateField(required=False, allow_null=True)
```

### Validaciones de Negocio

Las validaciones críticas están en la capa de dominio:

```python
# domain/validators/empleado_validator.py
class EmpleadoValidator:
    @staticmethod
    def validar_salario_minimo(salario, parametros):
        if salario < parametros['SMLMV']:
            raise ValidationError('El salario no puede ser inferior al SMLMV')

    @staticmethod
    def validar_edad_minima(fecha_nacimiento):
        edad = calcular_edad(fecha_nacimiento)
        if edad < 18:
            raise ValidationError('El empleado debe ser mayor de 18 años')
```

---

## Conclusión

El Módulo de Nómina de GESPRECON implementa un sistema completo y robusto de gestión de nómina para entidades públicas colombianas, con:

- Arquitectura DDD de 4 capas (Domain, Application, Infrastructure, Presentation)
- Cálculos precisos según normatividad colombiana 2025
- 94+ serializadores y múltiples ViewSets RESTful
- Integración con módulos presupuestal, beneficiarios y contable
- 50+ tests unitarios de cálculos
- Multi-tenant con aislamiento estricto por empresa
- Trazabilidad completa de cambios

**Estado Actual:** Backend completo (Fases 1-5), Frontend en progreso (Fase 6), Testing en progreso (Fase 7).

**Próximos Pasos:**
1. Completar páginas principales del frontend
2. Finalizar tests de integración
3. Optimización de performance para cálculos masivos
4. Data seeding para ambientes de prueba
5. Documentación de usuario

---

**Documento generado:** 31 de enero de 2026
**Versión:** 1.0
**Autor:** Equipo de Desarrollo GESPRECON
**Última actualización:** Fase 7 en progreso
