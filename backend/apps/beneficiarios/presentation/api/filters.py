"""
F3.6.2 — FilterSet avanzado para Beneficiarios.

Expone filtros declarativos que pueden combinarse libremente:

  ?tipo_beneficiario=EMPLEADO
  ?tipo_persona=NATURAL
  ?estado=ACTIVO
  ?ciudad=Bogotá           (icontains)
  ?departamento=Cundinamarca
  ?banco=12                 (FK id)
  ?creado_desde=2026-01-01  (created_at__date__gte)
  ?creado_hasta=2026-12-31  (created_at__date__lte)
  ?responsable=true         (puede_ser_responsable: EMPLEADO + ACTIVO)
  ?search=...               (lo maneja SearchFilter del ViewSet)

Compatible con DjangoFilterBackend.
"""

from __future__ import annotations

import django_filters
from django.db.models import Q

from apps.beneficiarios.models import (
    Beneficiario,
    EstadoBeneficiario,
    TipoBeneficiario,
)


class BeneficiarioFilter(django_filters.FilterSet):
    """FilterSet avanzado para el ViewSet de Beneficiarios."""

    ciudad = django_filters.CharFilter(field_name="ciudad", lookup_expr="icontains")
    departamento = django_filters.CharFilter(field_name="departamento", lookup_expr="icontains")
    creado_desde = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    creado_hasta = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")
    responsable = django_filters.BooleanFilter(method="filter_responsable")
    tipos = django_filters.BaseInFilter(field_name="tipo_beneficiario")

    class Meta:
        model = Beneficiario
        fields = {
            "tipo_beneficiario": ["exact"],
            "tipo_persona": ["exact"],
            "estado": ["exact"],
            "tipo_identificacion": ["exact"],
            "banco": ["exact"],
        }

    def filter_responsable(self, queryset, name, value):
        """``?responsable=true`` → solo EMPLEADO + ACTIVO."""
        if value is True:
            return queryset.filter(
                Q(tipo_beneficiario=TipoBeneficiario.EMPLEADO) & Q(estado=EstadoBeneficiario.ACTIVO)
            )
        if value is False:
            return queryset.exclude(
                Q(tipo_beneficiario=TipoBeneficiario.EMPLEADO) & Q(estado=EstadoBeneficiario.ACTIVO)
            )
        return queryset
