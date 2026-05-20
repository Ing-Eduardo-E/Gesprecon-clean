"""
Gastos de Operación Comercial - específicos de EICE
Categoría de gastos que no existe en entidades territoriales:
costo de ventas, servicios personales de producción, etc.
"""
from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator


class CategoriaGastoComercial(models.TextChoices):
    COSTO_VENTAS = 'COSTO_VENTAS', 'Costo de Ventas'
    SERVICIOS_PERSONALES = 'SERVICIOS_PERSONALES', 'Servicios Personales de Producción'
    GASTOS_GENERALES = 'GASTOS_GENERALES', 'Gastos Generales de Producción'
    DEPRECIACION = 'DEPRECIACION', 'Depreciación y Amortización'
    PROVISIONES = 'PROVISIONES', 'Provisiones'
    OTROS = 'OTROS', 'Otros Gastos de Operación'


class GastoOperacionComercialEICE(models.Model):
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='gastos_operacion_comercial',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='gastos_operacion_comercial',
    )
    rubro = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='gastos_comerciales',
    )
    categoria = models.CharField(
        max_length=25,
        choices=CategoriaGastoComercial.choices,
    )
    valor_apropiado = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    valor_comprometido = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    valor_obligado = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    valor_pagado = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_gasto_operacion_comercial'
        verbose_name = 'Gasto de Operación Comercial EICE'
        verbose_name_plural = 'Gastos de Operación Comercial EICE'
        unique_together = ['empresa', 'vigencia', 'rubro']
        ordering = ['rubro__codigo_completo']

    def __str__(self):
        return f'{self.rubro} - {self.get_categoria_display()} ({self.vigencia})'

    @property
    def saldo_disponible(self):
        return self.valor_apropiado - self.valor_comprometido
