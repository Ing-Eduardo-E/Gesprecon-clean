"""
Django Admin para el Módulo de Nómina - Sector Público Colombiano
Versión simplificada para evitar errores de campos inexistentes
"""

from apps.nomina.infrastructure.models import (
    ARL,
    # Catálogos
    EPS,
    # Sistema
    Alerta,
    AuditLog,
    Banco,
    CajaCompensacion,
    ConfiguracionNomina,
    # Empleados
    Empleado,
    FactorSalarial,
    Festivo,
    FondoCesantias,
    FondoPension,
    NominaEmpleado,
    Novedad,
    # Nómina
    PeriodoNomina,
    Prestacion,
    # Prestaciones
    PrestacionesSociales,
    # Retroactivos
    Retroactivo,
    TipoNovedad,
)
from django.contrib import admin

# =============================================================================
# REGISTROS BÁSICOS SIN CONFIGURACIÓN
# =============================================================================

# Catálogos
admin.site.register(EPS)
admin.site.register(FondoPension)
admin.site.register(FondoCesantias)
admin.site.register(CajaCompensacion)
admin.site.register(Banco)
admin.site.register(ARL)
admin.site.register(Festivo)
admin.site.register(ConfiguracionNomina)
admin.site.register(TipoNovedad)

# Empleados
admin.site.register(Empleado)

# Nómina
admin.site.register(PeriodoNomina)
admin.site.register(NominaEmpleado)
admin.site.register(Novedad)

# Retroactivos
admin.site.register(Retroactivo)

# Prestaciones
admin.site.register(PrestacionesSociales)
admin.site.register(Prestacion)
admin.site.register(FactorSalarial)

# Sistema
admin.site.register(Alerta)
admin.site.register(AuditLog)
