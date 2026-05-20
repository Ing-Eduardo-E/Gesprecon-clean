"""
Script de limpieza de datos de prueba para entorno de desarrollo.
Elimina registros transaccionales manteniendo parámetros, empleados y configuración.
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.db import transaction

print("Iniciando limpieza de datos de desarrollo...")

with transaction.atomic():
    # ── 1. PILA y dependientes de NominaEmpleado ──
    try:
        from apps.nomina.infrastructure.models.rp_planilla_pila import DetalleEmpleadoPILA, PlanillaPILA
        c = DetalleEmpleadoPILA.objects.all().delete()
        print(f"  DetalleEmpleadoPILA: {c[0]}")
        c = PlanillaPILA.objects.all().delete()
        print(f"  PlanillaPILA: {c[0]}")
    except Exception as e:
        print(f"  PILA (skip): {e}")

    # Buscar otros modelos que referencian NominaEmpleado
    from django.apps import apps as dj_apps
    from apps.nomina.infrastructure.models.nomina import NominaEmpleado
    for model in dj_apps.get_models():
        for field in model._meta.get_fields():
            if (
                hasattr(field, 'related_model')
                and field.related_model == NominaEmpleado
                and hasattr(field, 'on_delete')
            ):
                count = model.objects.count()
                if count > 0:
                    try:
                        deleted = model.objects.all().delete()
                        print(f"  {model.__name__}: {deleted[0]}")
                    except Exception as e:
                        print(f"  {model.__name__} ERROR: {e}")

    # ── 2. Retroactivos ──
    from apps.nomina.infrastructure.models.retroactivos import DetalleRetroactivo, SimulacionRetroactivo
    c = DetalleRetroactivo.objects.all().delete()
    print(f"  DetalleRetroactivo: {c[0]}")
    c = SimulacionRetroactivo.objects.all().delete()
    print(f"  SimulacionRetroactivo: {c[0]}")

    # ── 3. NominaEmpleado y PeriodoNomina ──
    from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
    c = NominaEmpleado.objects.all().delete()
    print(f"  NominaEmpleado: {c[0]}")
    c = PeriodoNomina.objects.all().delete()
    print(f"  PeriodoNomina: {c[0]}")

    # ── 4. Contabilidad vinculada ──
    from apps.contabilidad.infrastructure.models import (
        DetalleEgresoNomina, ComprobanteEgresoNomina, ComprobanteContable,
    )
    c = DetalleEgresoNomina.objects.all().delete()
    print(f"  DetalleEgresoNomina: {c[0]}")
    c = ComprobanteEgresoNomina.objects.all().delete()
    print(f"  ComprobanteEgresoNomina: {c[0]}")
    c = ComprobanteContable.objects.all().delete()
    print(f"  ComprobanteContable: {c[0]}")

    # ── 5. Presupuestal — hijos antes que padres ──
    from apps.presupuestal.infrastructure.models import (
        PPDetalleRubro, PagoPresupuestal,
        OPDetalleRubro, ObligacionPresupuestal,
        RPDetalleRubro, RPDetalleCDP, RegistroPresupuestal,
        CDPDetalle, CertificadoDisponibilidadPresupuestal,
    )
    for Model, label in [
        (PPDetalleRubro,         "PPDetalleRubro"),
        (PagoPresupuestal,       "PagoPresupuestal (PP)"),
        (OPDetalleRubro,         "OPDetalleRubro"),
        (ObligacionPresupuestal, "ObligacionPresupuestal (OP)"),
        (RPDetalleRubro,         "RPDetalleRubro"),
        (RPDetalleCDP,           "RPDetalleCDP"),
        (RegistroPresupuestal,   "RegistroPresupuestal (RP)"),
        (CDPDetalle,             "CDPDetalle"),
        (CertificadoDisponibilidadPresupuestal, "CDP"),
    ]:
        c = Model.objects.all().delete()
        print(f"  {label}: {c[0]}")

print()
print("=== LIMPIEZA COMPLETADA ===")
print()

# Verificación final
from apps.presupuestal.infrastructure.models import CertificadoDisponibilidadPresupuestal, RegistroPresupuestal
from apps.nomina.infrastructure.models.nomina import PeriodoNomina, NominaEmpleado
from apps.nomina.infrastructure.models.retroactivos import SimulacionRetroactivo
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.configuracion import ParametrosAnuales

print("=== VERIFICACIÓN ===")
print(f"CDP restantes:              {CertificadoDisponibilidadPresupuestal.objects.count()}")
print(f"RP restantes:               {RegistroPresupuestal.objects.count()}")
print(f"PeriodoNomina restantes:    {PeriodoNomina.objects.count()}")
print(f"NominaEmpleado restantes:   {NominaEmpleado.objects.count()}")
print(f"SimulacionRetroactivo:      {SimulacionRetroactivo.objects.count()}")
print(f"Empleados (CONSERVADOS):    {Empleado.objects.count()}")
print(f"ParametrosAnuales (CONS.):  {ParametrosAnuales.objects.count()}")
