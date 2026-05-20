# Especificación Técnica: Sistema de Herencia Automática de Cronogramas de Pagos (RP → OP)

## Tabla de Contenidos
1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Análisis del Estado Actual](#análisis-del-estado-actual)
3. [Arquitectura de Dominio](#arquitectura-de-dominio)
4. [Capa de Aplicación](#capa-de-aplicación)
5. [Capa de Infraestructura](#capa-de-infraestructura)
6. [Capa de Presentación](#capa-de-presentación)
7. [Implementación Frontend](#implementación-frontend)
8. [Validaciones y Reglas de Negocio](#validaciones-y-reglas-de-negocio)
9. [Casos de Prueba](#casos-de-prueba)
10. [Plan de Implementación](#plan-de-implementación)

---

## Resumen Ejecutivo

### Objetivo
Implementar un sistema de herencia automática del cronograma de pagos desde un Registro Presupuestal (RP) hacia las Obligaciones Presupuestales (OP) que se generen a partir de este, garantizando la exactitud en la replicación de fechas y valores, y estableciendo validaciones para evitar inconsistencias.

### Alcance
- **Backend:** Domain-Driven Design (DDD) + Clean Architecture
- **Frontend:** React + TypeScript
- **Base de Datos:** PostgreSQL (modelos Django ORM)

### Características Principales
1. Herencia automática del cronograma completo del RP al crear una OP
2. Replicación exacta de fechas de pago programadas
3. Distribución proporcional o directa de valores de cuotas
4. Validaciones de integridad entre RP y OP
5. Trazabilidad completa del cronograma heredado

---

## Análisis del Estado Actual

### Modelos Existentes

#### `RegistroPresupuestal` (RP)
```python
# backend/apps/presupuestal/infrastructure/models/rp/rp_model.py

class RegistroPresupuestal(models.Model):
    # ... campos básicos ...
    valor_contrato = DecimalField(max_digits=18, decimal_places=2)
    tiene_cronograma = BooleanField(default=False)
    # Relación: cronograma_pagos (related_name en CronogramaPago)
```

#### `CronogramaPago`
```python
# backend/apps/presupuestal/infrastructure/models/rp/rp_detalle_model.py

class CronogramaPago(models.Model):
    rp = ForeignKey('RegistroPresupuestal', related_name='cronograma_pagos')
    numero_cuota = PositiveIntegerField()
    valor_cuota = DecimalField(max_digits=18, decimal_places=2)
    porcentaje_cuota = DecimalField(max_digits=5, decimal_places=2)
    descripcion = TextField(blank=True, null=True)
    fecha_pago_programada = DateField()
    fecha_pago_real = DateField(blank=True, null=True)
    estado = CharField(choices=EstadoCronograma.choices, default='PENDIENTE')
    obligacion = OneToOneField('ObligacionPresupuestal', null=True, blank=True)
    config_dias_laborales_snapshot = JSONField(null=True, blank=True)
```

#### `ObligacionPresupuestal` (OP)
```python
# backend/apps/presupuestal/infrastructure/models/op/op_model.py

class ObligacionPresupuestal(models.Model):
    rp = ForeignKey(RegistroPresupuestal, related_name='obligaciones')
    cuota_cronograma = ForeignKey('CronogramaPago', null=True, blank=True,
                                   related_name='obligacion_generada')
    valor_total = DecimalField(max_digits=18, decimal_places=2)
    documento_tipo = CharField(max_length=50)
    documento_numero = CharField(max_length=50)
    documento_fecha = DateField()
    objeto_obligacion = TextField()
    estado = CharField(choices=EstadoOP.choices, default='ELABORADA')
```

### Flujo Actual
El flujo actual permite:
1. Crear un RP con o sin cronograma
2. Generar un cronograma de pagos para un RP (cuotas)
3. Crear OPs vinculadas a cuotas específicas del cronograma

**Limitaciones detectadas:**
- No existe herencia automática del cronograma completo
- Cada OP se crea individualmente vinculada a una cuota
- No hay un modelo de "cronograma heredado" en la OP
- La relación es 1:1 entre CronogramaPago y OP (a través de cuota_cronograma)

---

## Arquitectura de Dominio

### 1. Nuevo Modelo: `CronogramaPagoOP`

Necesitamos un nuevo modelo que represente las cuotas del cronograma **heredadas por la OP**.

```python
# backend/apps/presupuestal/domain/entities/cronograma_pago_op_entity.py

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from typing import Optional

@dataclass
class CronogramaPagoOPEntity:
    """
    Entidad de dominio para cuotas de cronograma heredadas en OP

    Representa una cuota del cronograma del RP que fue heredada por una OP.
    Esta es una copia inmutable del cronograma original al momento de crear la OP.
    """

    # Identificación
    id: Optional[int]
    op_id: int
    cuota_origen_rp_id: int  # FK a CronogramaPago del RP

    # Datos de la cuota (copiados del RP)
    numero_cuota: int
    valor_cuota: Decimal
    porcentaje_cuota: Decimal
    descripcion: str
    fecha_pago_programada: date

    # Estado en la OP
    estado: str  # 'PENDIENTE', 'PAGADA', 'VENCIDA'
    fecha_pago_real: Optional[date]

    # Snapshot de configuración (preservar contexto histórico)
    config_dias_laborales_snapshot: Optional[dict]

    # Auditoría
    created_at: Optional[date]

    def esta_vencida(self, fecha_actual: date) -> bool:
        """Verifica si la cuota está vencida"""
        if self.estado == 'PAGADA':
            return False
        return fecha_actual > self.fecha_pago_programada

    def puede_pagarse(self) -> bool:
        """Verifica si la cuota puede ser pagada"""
        return self.estado == 'PENDIENTE'

    def marcar_pagada(self, fecha_pago: date) -> None:
        """Marca la cuota como pagada"""
        if not self.puede_pagarse():
            raise ValueError('La cuota no puede ser pagada en su estado actual')
        self.estado = 'PAGADA'
        self.fecha_pago_real = fecha_pago
```

### 2. Value Objects

```python
# backend/apps/presupuestal/domain/value_objects/cronograma_herencia.py

from dataclasses import dataclass
from decimal import Decimal
from typing import List

@dataclass(frozen=True)
class ConfiguracionHerenciaCronograma:
    """
    Configuración para la herencia de cronograma
    """
    heredar_fechas: bool = True
    heredar_valores: bool = True
    heredar_descripciones: bool = True
    heredar_configuracion_dias: bool = True
    validar_suma_valores: bool = True

    def validar(self) -> None:
        """Validaciones de la configuración"""
        if not self.heredar_fechas and not self.heredar_valores:
            raise ValueError('Debe heredar al menos fechas o valores')


@dataclass
class ResumenHerenciaCronograma:
    """
    Resumen del proceso de herencia
    """
    total_cuotas_heredadas: int
    valor_total_heredado: Decimal
    cuotas_creadas: List[int]  # IDs de las cuotas creadas
    advertencias: List[str]

    def tiene_advertencias(self) -> bool:
        return len(self.advertencias) > 0
```

### 3. Validadores de Dominio

```python
# backend/apps/presupuestal/domain/validators/cronograma_herencia_validator.py

from decimal import Decimal
from typing import List
from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity

class CronogramaHerenciaValidator:
    """
    Validador de reglas de negocio para herencia de cronogramas
    """

    @staticmethod
    def validar_suma_valores(cuotas: List[CronogramaPagoOPEntity],
                            valor_total_op: Decimal,
                            tolerancia: Decimal = Decimal('0.01')) -> None:
        """
        Valida que la suma de valores de cuotas coincida con el valor total de la OP

        Args:
            cuotas: Lista de cuotas heredadas
            valor_total_op: Valor total de la OP
            tolerancia: Tolerancia permitida en la diferencia (default: 0.01)

        Raises:
            ValueError: Si la suma no coincide dentro de la tolerancia
        """
        suma_cuotas = sum(cuota.valor_cuota for cuota in cuotas)
        diferencia = abs(suma_cuotas - valor_total_op)

        if diferencia > tolerancia:
            raise ValueError(
                f'La suma de valores de cuotas ({suma_cuotas}) no coincide con '
                f'el valor total de la OP ({valor_total_op}). Diferencia: {diferencia}'
            )

    @staticmethod
    def validar_numero_cuotas(cuotas: List[CronogramaPagoOPEntity]) -> None:
        """
        Valida que los números de cuota sean consecutivos y únicos
        """
        if not cuotas:
            raise ValueError('Debe haber al menos una cuota')

        numeros = [cuota.numero_cuota for cuota in cuotas]

        # Verificar duplicados
        if len(numeros) != len(set(numeros)):
            raise ValueError('Números de cuota duplicados detectados')

        # Verificar consecutivos
        numeros_ordenados = sorted(numeros)
        esperados = list(range(1, len(numeros) + 1))

        if numeros_ordenados != esperados:
            raise ValueError(
                f'Los números de cuota deben ser consecutivos desde 1. '
                f'Se encontró: {numeros_ordenados}'
            )

    @staticmethod
    def validar_fechas_cronologicas(cuotas: List[CronogramaPagoOPEntity]) -> None:
        """
        Valida que las fechas de pago sean cronológicas
        """
        cuotas_ordenadas = sorted(cuotas, key=lambda c: c.numero_cuota)

        for i in range(len(cuotas_ordenadas) - 1):
            fecha_actual = cuotas_ordenadas[i].fecha_pago_programada
            fecha_siguiente = cuotas_ordenadas[i + 1].fecha_pago_programada

            if fecha_actual >= fecha_siguiente:
                raise ValueError(
                    f'La cuota {cuotas_ordenadas[i].numero_cuota} tiene fecha '
                    f'{fecha_actual} que no es anterior a la cuota '
                    f'{cuotas_ordenadas[i + 1].numero_cuota} ({fecha_siguiente})'
                )

    @staticmethod
    def validar_valores_positivos(cuotas: List[CronogramaPagoOPEntity]) -> None:
        """
        Valida que todos los valores sean positivos
        """
        for cuota in cuotas:
            if cuota.valor_cuota <= 0:
                raise ValueError(
                    f'La cuota {cuota.numero_cuota} tiene valor no positivo: '
                    f'{cuota.valor_cuota}'
                )

    @staticmethod
    def validar_herencia_completa(cuotas_rp: List['CronogramaPago'],
                                  cuotas_op: List[CronogramaPagoOPEntity]) -> None:
        """
        Valida que todas las cuotas del RP estén reflejadas en la OP
        """
        if len(cuotas_rp) != len(cuotas_op):
            raise ValueError(
                f'El número de cuotas del RP ({len(cuotas_rp)}) no coincide con '
                f'el número de cuotas heredadas en la OP ({len(cuotas_op)})'
            )
```

### 4. Interfaces de Repositorio

```python
# backend/apps/presupuestal/domain/interfaces/cronograma_op_repository.py

from abc import ABC, abstractmethod
from typing import List, Optional
from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity

class ICronogramaPagoOPRepository(ABC):
    """
    Interfaz del repositorio para cronogramas de pago de OP
    """

    @abstractmethod
    def crear(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """Crea una nueva cuota en el cronograma de la OP"""
        pass

    @abstractmethod
    def crear_lote(self, cuotas: List[CronogramaPagoOPEntity]) -> List[CronogramaPagoOPEntity]:
        """Crea múltiples cuotas en una sola transacción"""
        pass

    @abstractmethod
    def obtener_por_op(self, op_id: int) -> List[CronogramaPagoOPEntity]:
        """Obtiene todas las cuotas de una OP"""
        pass

    @abstractmethod
    def obtener_por_id(self, cuota_id: int) -> Optional[CronogramaPagoOPEntity]:
        """Obtiene una cuota por su ID"""
        pass

    @abstractmethod
    def actualizar(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """Actualiza una cuota existente"""
        pass

    @abstractmethod
    def eliminar_por_op(self, op_id: int) -> int:
        """Elimina todas las cuotas de una OP. Retorna el número de cuotas eliminadas"""
        pass

    @abstractmethod
    def contar_por_op(self, op_id: int) -> int:
        """Cuenta las cuotas de una OP"""
        pass
```

---

## Capa de Aplicación

### 1. DTOs (Data Transfer Objects)

```python
# backend/apps/presupuestal/application/dtos/cronograma_herencia_dto.py

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from typing import List, Optional

@dataclass
class CuotaCronogramaDTO:
    """DTO para datos de una cuota de cronograma"""
    numero_cuota: int
    valor_cuota: Decimal
    porcentaje_cuota: Decimal
    descripcion: str
    fecha_pago_programada: date
    cuota_origen_id: int
    config_snapshot: Optional[dict] = None


@dataclass
class HeredarCronogramaInputDTO:
    """DTO de entrada para heredar cronograma"""
    rp_id: int
    op_id: int
    usuario_id: int
    configuracion: Optional[dict] = None  # ConfiguracionHerenciaCronograma


@dataclass
class HeredarCronogramaOutputDTO:
    """DTO de salida para heredar cronograma"""
    exito: bool
    op_id: int
    cuotas_heredadas: List[CuotaCronogramaDTO]
    total_cuotas: int
    valor_total: Decimal
    advertencias: List[str]
    mensaje: str
```

### 2. Use Case: Heredar Cronograma

```python
# backend/apps/presupuestal/application/use_cases/obligaciones/heredar_cronograma_use_case.py

from decimal import Decimal
from typing import List
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.domain.validators.cronograma_herencia_validator import CronogramaHerenciaValidator
from apps.presupuestal.domain.value_objects.cronograma_herencia import (
    ConfiguracionHerenciaCronograma,
    ResumenHerenciaCronograma
)
from apps.presupuestal.domain.interfaces.cronograma_op_repository import ICronogramaPagoOPRepository
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, CronogramaPago
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal
from apps.presupuestal.application.dtos.cronograma_herencia_dto import (
    HeredarCronogramaInputDTO,
    HeredarCronogramaOutputDTO,
    CuotaCronogramaDTO
)
from apps.autenticacion.models import Usuario


class HeredarCronogramaRPaOPUseCase:
    """
    Use Case: Heredar cronograma de pagos desde RP hacia OP

    Este caso de uso implementa la lógica de negocio para copiar el cronograma
    de pagos de un RP hacia una OP recién creada, garantizando la exactitud
    de fechas y valores.

    Flujo:
    1. Validar que el RP tenga cronograma
    2. Validar que la OP no tenga cronograma previo
    3. Copiar todas las cuotas del RP a la OP
    4. Validar integridad de valores y fechas
    5. Persistir las cuotas heredadas
    """

    def __init__(self, cronograma_op_repository: ICronogramaPagoOPRepository):
        self.cronograma_op_repository = cronograma_op_repository
        self.validator = CronogramaHerenciaValidator()

    @transaction.atomic
    def ejecutar(self, input_dto: HeredarCronogramaInputDTO) -> HeredarCronogramaOutputDTO:
        """
        Ejecuta el caso de uso de herencia de cronograma

        Args:
            input_dto: Datos de entrada con RP, OP y configuración

        Returns:
            HeredarCronogramaOutputDTO: Resultado de la operación

        Raises:
            ValidationError: Si hay errores de validación
        """

        # 1. Obtener entidades
        try:
            rp = RegistroPresupuestal.objects.get(id=input_dto.rp_id)
            op = ObligacionPresupuestal.objects.get(id=input_dto.op_id)
            usuario = Usuario.objects.get(id=input_dto.usuario_id)
        except (RegistroPresupuestal.DoesNotExist, ObligacionPresupuestal.DoesNotExist):
            raise ValidationError('RP u OP no encontrado')

        # 2. Validaciones previas
        self._validar_precondiciones(rp, op)

        # 3. Obtener cronograma del RP
        cuotas_rp = CronogramaPago.objects.filter(rp=rp).order_by('numero_cuota')

        if not cuotas_rp.exists():
            raise ValidationError('El RP no tiene cronograma de pagos definido')

        # 4. Crear configuración
        config = ConfiguracionHerenciaCronograma(**(input_dto.configuracion or {}))
        config.validar()

        # 5. Heredar cuotas
        cuotas_op_entities = self._crear_cuotas_heredadas(
            cuotas_rp=list(cuotas_rp),
            op=op,
            config=config
        )

        # 6. Validar cuotas heredadas
        self._validar_cuotas_heredadas(cuotas_op_entities, op.valor_total)

        # 7. Persistir cuotas
        cuotas_guardadas = self.cronograma_op_repository.crear_lote(cuotas_op_entities)

        # 8. Marcar OP como con cronograma heredado
        op.tiene_cronograma_heredado = True
        op.save(update_fields=['tiene_cronograma_heredado'])

        # 9. Crear resumen
        resumen = ResumenHerenciaCronograma(
            total_cuotas_heredadas=len(cuotas_guardadas),
            valor_total_heredado=sum(c.valor_cuota for c in cuotas_guardadas),
            cuotas_creadas=[c.id for c in cuotas_guardadas],
            advertencias=[]
        )

        # 10. Retornar resultado
        return HeredarCronogramaOutputDTO(
            exito=True,
            op_id=op.id,
            cuotas_heredadas=[
                CuotaCronogramaDTO(
                    numero_cuota=c.numero_cuota,
                    valor_cuota=c.valor_cuota,
                    porcentaje_cuota=c.porcentaje_cuota,
                    descripcion=c.descripcion,
                    fecha_pago_programada=c.fecha_pago_programada,
                    cuota_origen_id=c.cuota_origen_rp_id,
                    config_snapshot=c.config_dias_laborales_snapshot
                )
                for c in cuotas_guardadas
            ],
            total_cuotas=len(cuotas_guardadas),
            valor_total=resumen.valor_total_heredado,
            advertencias=resumen.advertencias,
            mensaje=f'Cronograma heredado exitosamente: {len(cuotas_guardadas)} cuotas'
        )

    def _validar_precondiciones(self, rp: RegistroPresupuestal,
                                op: ObligacionPresupuestal) -> None:
        """Validaciones antes de heredar"""

        # RP debe tener cronograma
        if not rp.tiene_cronograma:
            raise ValidationError(
                'El RP no tiene cronograma de pagos. '
                'Debe crear un cronograma antes de generar OPs.'
            )

        # OP no debe tener cronograma previo
        if hasattr(op, 'tiene_cronograma_heredado') and op.tiene_cronograma_heredado:
            raise ValidationError('La OP ya tiene un cronograma heredado')

        # OP debe pertenecer al RP
        if op.rp_id != rp.id:
            raise ValidationError('La OP no pertenece al RP especificado')

        # OP debe estar en estado que permita modificaciones
        from apps.presupuestal.infrastructure.models.op import EstadoOP
        if op.estado not in [EstadoOP.ELABORADA]:
            raise ValidationError(
                f'La OP debe estar en estado ELABORADA para heredar cronograma. '
                f'Estado actual: {op.estado}'
            )

    def _crear_cuotas_heredadas(
        self,
        cuotas_rp: List[CronogramaPago],
        op: ObligacionPresupuestal,
        config: ConfiguracionHerenciaCronograma
    ) -> List[CronogramaPagoOPEntity]:
        """Crea las entidades de cuotas heredadas"""

        cuotas_op = []

        for cuota_rp in cuotas_rp:
            cuota_op = CronogramaPagoOPEntity(
                id=None,
                op_id=op.id,
                cuota_origen_rp_id=cuota_rp.id,
                numero_cuota=cuota_rp.numero_cuota,
                valor_cuota=cuota_rp.valor_cuota if config.heredar_valores else Decimal('0'),
                porcentaje_cuota=cuota_rp.porcentaje_cuota,
                descripcion=cuota_rp.descripcion if config.heredar_descripciones else '',
                fecha_pago_programada=cuota_rp.fecha_pago_programada if config.heredar_fechas else None,
                estado='PENDIENTE',
                fecha_pago_real=None,
                config_dias_laborales_snapshot=(
                    cuota_rp.config_dias_laborales_snapshot
                    if config.heredar_configuracion_dias else None
                ),
                created_at=None
            )
            cuotas_op.append(cuota_op)

        return cuotas_op

    def _validar_cuotas_heredadas(self, cuotas: List[CronogramaPagoOPEntity],
                                  valor_total_op: Decimal) -> None:
        """Validaciones de las cuotas heredadas"""

        self.validator.validar_numero_cuotas(cuotas)
        self.validator.validar_valores_positivos(cuotas)
        self.validator.validar_fechas_cronologicas(cuotas)
        self.validator.validar_suma_valores(cuotas, valor_total_op)
```

---

## Capa de Infraestructura

### 1. Modelo Django: `CronogramaPagoOP`

```python
# backend/apps/presupuestal/infrastructure/models/op/cronograma_op_model.py

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import CronogramaPago


class EstadoCuotaOP(models.TextChoices):
    """Estados de cuota en cronograma de OP"""
    PENDIENTE = 'PENDIENTE', 'Pendiente de Pago'
    PAGADA = 'PAGADA', 'Pagada'
    VENCIDA = 'VENCIDA', 'Vencida'
    ANULADA = 'ANULADA', 'Anulada'


class CronogramaPagoOP(models.Model):
    """
    Cronograma de pagos heredado en una Obligación Presupuestal

    Este modelo representa las cuotas del cronograma que la OP heredó del RP.
    Es una copia inmutable del cronograma original al momento de crear la OP,
    lo que permite mantener trazabilidad e independencia entre RP y OP.

    Flujo:
    - Al crear una OP desde un RP con cronograma, se copian todas las cuotas
    - Cada cuota mantiene referencia a su cuota origen en el RP
    - Las modificaciones al cronograma del RP no afectan al de la OP
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIONES ===
    op = models.ForeignKey(
        ObligacionPresupuestal,
        on_delete=models.CASCADE,
        related_name='cronograma_pagos_op',
        verbose_name='Obligación Presupuestal'
    )

    cuota_origen_rp = models.ForeignKey(
        CronogramaPago,
        on_delete=models.PROTECT,
        related_name='cuotas_heredadas_en_ops',
        verbose_name='Cuota Origen en RP',
        help_text='Cuota del cronograma del RP que originó esta cuota en la OP'
    )

    # === INFORMACIÓN DE CUOTA (HEREDADA DEL RP) ===
    numero_cuota = models.PositiveIntegerField(
        verbose_name='Número de Cuota'
    )

    valor_cuota = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor de la Cuota'
    )

    porcentaje_cuota = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Porcentaje de la Cuota',
        help_text='Porcentaje que representa esta cuota del total de la OP'
    )

    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción',
        help_text='Descripción heredada de la cuota original del RP'
    )

    # === FECHAS ===
    fecha_pago_programada = models.DateField(
        verbose_name='Fecha de Pago Programada',
        help_text='Fecha heredada del cronograma del RP'
    )

    fecha_pago_real = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Pago Real'
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoCuotaOP.choices,
        default=EstadoCuotaOP.PENDIENTE,
        verbose_name='Estado'
    )

    # === SNAPSHOT DE CONFIGURACIÓN ===
    config_dias_laborales_snapshot = models.JSONField(
        null=True,
        blank=True,
        verbose_name='Snapshot Config Días Laborales',
        help_text='Configuración de días laborales heredada del RP'
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Actualización'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_cronograma_pago_op'
        verbose_name = 'Cronograma de Pago de OP'
        verbose_name_plural = 'Cronogramas de Pago de OP'
        ordering = ['op', 'numero_cuota']
        indexes = [
            models.Index(fields=['op', 'numero_cuota']),
            models.Index(fields=['cuota_origen_rp']),
            models.Index(fields=['fecha_pago_programada']),
            models.Index(fields=['estado']),
        ]
        unique_together = [['op', 'numero_cuota']]

    def __str__(self):
        return f"OP {self.op.numero_op} - Cuota {self.numero_cuota} (${self.valor_cuota})"

    @property
    def esta_vencida(self) -> bool:
        """Verifica si la cuota está vencida"""
        if self.estado == EstadoCuotaOP.PAGADA:
            return False
        return timezone.now().date() > self.fecha_pago_programada

    @property
    def dias_hasta_pago(self) -> int:
        """Calcula días hasta el pago programado"""
        hoy = timezone.now().date()
        if hoy > self.fecha_pago_programada:
            return 0
        return (self.fecha_pago_programada - hoy).days

    def marcar_pagada(self, fecha_pago=None) -> None:
        """Marca la cuota como pagada"""
        if self.estado == EstadoCuotaOP.PAGADA:
            raise ValidationError('Esta cuota ya está pagada')

        self.estado = EstadoCuotaOP.PAGADA
        self.fecha_pago_real = fecha_pago or timezone.now().date()
        self.save()

    def marcar_vencida(self) -> None:
        """Marca la cuota como vencida"""
        if self.estado in [EstadoCuotaOP.PAGADA, EstadoCuotaOP.ANULADA]:
            return

        if self.esta_vencida:
            self.estado = EstadoCuotaOP.VENCIDA
            self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar valor positivo
        if self.valor_cuota <= 0:
            raise ValidationError({
                'valor_cuota': 'El valor de la cuota debe ser mayor a cero'
            })

        # Validar porcentaje
        if self.porcentaje_cuota < 0 or self.porcentaje_cuota > 100:
            raise ValidationError({
                'porcentaje_cuota': 'El porcentaje debe estar entre 0 y 100'
            })

        # Validar que la cuota pertenezca al RP de la OP
        if self.cuota_origen_rp and self.op:
            if self.cuota_origen_rp.rp_id != self.op.rp_id:
                raise ValidationError({
                    'cuota_origen_rp': 'La cuota origen no pertenece al RP de la OP'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
```

### 2. Agregar Campo al Modelo OP

```python
# backend/apps/presupuestal/infrastructure/models/op/op_model.py

class ObligacionPresupuestal(models.Model):
    # ... campos existentes ...

    # === CRONOGRAMA HEREDADO ===
    tiene_cronograma_heredado = models.BooleanField(
        default=False,
        verbose_name='Tiene Cronograma Heredado',
        help_text='Indica si esta OP heredó el cronograma del RP'
    )

    @property
    def total_cuotas_cronograma(self) -> int:
        """Retorna el número de cuotas en el cronograma heredado"""
        if hasattr(self, 'cronograma_pagos_op'):
            return self.cronograma_pagos_op.count()
        return 0

    @property
    def cuotas_pendientes_pago(self) -> int:
        """Retorna el número de cuotas pendientes de pago"""
        if hasattr(self, 'cronograma_pagos_op'):
            from apps.presupuestal.infrastructure.models.op.cronograma_op_model import EstadoCuotaOP
            return self.cronograma_pagos_op.filter(estado=EstadoCuotaOP.PENDIENTE).count()
        return 0
```

### 3. Repositorio

```python
# backend/apps/presupuestal/infrastructure/repositories/cronograma_op_repository.py

from typing import List, Optional
from django.db import transaction

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.domain.interfaces.cronograma_op_repository import ICronogramaPagoOPRepository
from apps.presupuestal.infrastructure.models.op.cronograma_op_model import CronogramaPagoOP
from apps.presupuestal.infrastructure.mappers.cronograma_op_mapper import CronogramaPagoOPMapper


class CronogramaPagoOPRepository(ICronogramaPagoOPRepository):
    """
    Implementación del repositorio para cronogramas de pago de OP
    """

    def __init__(self):
        self.mapper = CronogramaPagoOPMapper()

    @transaction.atomic
    def crear(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """Crea una nueva cuota en el cronograma de la OP"""
        model = self.mapper.to_model(cuota)
        model.save()
        return self.mapper.to_entity(model)

    @transaction.atomic
    def crear_lote(self, cuotas: List[CronogramaPagoOPEntity]) -> List[CronogramaPagoOPEntity]:
        """Crea múltiples cuotas en una sola transacción"""
        models = [self.mapper.to_model(cuota) for cuota in cuotas]
        created_models = CronogramaPagoOP.objects.bulk_create(models)
        return [self.mapper.to_entity(model) for model in created_models]

    def obtener_por_op(self, op_id: int) -> List[CronogramaPagoOPEntity]:
        """Obtiene todas las cuotas de una OP"""
        models = CronogramaPagoOP.objects.filter(op_id=op_id).order_by('numero_cuota')
        return [self.mapper.to_entity(model) for model in models]

    def obtener_por_id(self, cuota_id: int) -> Optional[CronogramaPagoOPEntity]:
        """Obtiene una cuota por su ID"""
        try:
            model = CronogramaPagoOP.objects.get(id=cuota_id)
            return self.mapper.to_entity(model)
        except CronogramaPagoOP.DoesNotExist:
            return None

    @transaction.atomic
    def actualizar(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """Actualiza una cuota existente"""
        model = CronogramaPagoOP.objects.get(id=cuota.id)
        model = self.mapper.update_model(model, cuota)
        model.save()
        return self.mapper.to_entity(model)

    @transaction.atomic
    def eliminar_por_op(self, op_id: int) -> int:
        """Elimina todas las cuotas de una OP"""
        return CronogramaPagoOP.objects.filter(op_id=op_id).delete()[0]

    def contar_por_op(self, op_id: int) -> int:
        """Cuenta las cuotas de una OP"""
        return CronogramaPagoOP.objects.filter(op_id=op_id).count()
```

### 4. Mapper

```python
# backend/apps/presupuestal/infrastructure/mappers/cronograma_op_mapper.py

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.infrastructure.models.op.cronograma_op_model import CronogramaPagoOP


class CronogramaPagoOPMapper:
    """
    Mapper para convertir entre entidades de dominio y modelos de infraestructura
    """

    @staticmethod
    def to_entity(model: CronogramaPagoOP) -> CronogramaPagoOPEntity:
        """Convierte un modelo Django a entidad de dominio"""
        return CronogramaPagoOPEntity(
            id=model.id,
            op_id=model.op_id,
            cuota_origen_rp_id=model.cuota_origen_rp_id,
            numero_cuota=model.numero_cuota,
            valor_cuota=model.valor_cuota,
            porcentaje_cuota=model.porcentaje_cuota,
            descripcion=model.descripcion or '',
            fecha_pago_programada=model.fecha_pago_programada,
            estado=model.estado,
            fecha_pago_real=model.fecha_pago_real,
            config_dias_laborales_snapshot=model.config_dias_laborales_snapshot,
            created_at=model.created_at.date() if model.created_at else None
        )

    @staticmethod
    def to_model(entity: CronogramaPagoOPEntity) -> CronogramaPagoOP:
        """Convierte una entidad de dominio a modelo Django"""
        return CronogramaPagoOP(
            id=entity.id,
            op_id=entity.op_id,
            cuota_origen_rp_id=entity.cuota_origen_rp_id,
            numero_cuota=entity.numero_cuota,
            valor_cuota=entity.valor_cuota,
            porcentaje_cuota=entity.porcentaje_cuota,
            descripcion=entity.descripcion,
            fecha_pago_programada=entity.fecha_pago_programada,
            estado=entity.estado,
            fecha_pago_real=entity.fecha_pago_real,
            config_dias_laborales_snapshot=entity.config_dias_laborales_snapshot
        )

    @staticmethod
    def update_model(model: CronogramaPagoOP, entity: CronogramaPagoOPEntity) -> CronogramaPagoOP:
        """Actualiza un modelo existente con datos de la entidad"""
        model.numero_cuota = entity.numero_cuota
        model.valor_cuota = entity.valor_cuota
        model.porcentaje_cuota = entity.porcentaje_cuota
        model.descripcion = entity.descripcion
        model.fecha_pago_programada = entity.fecha_pago_programada
        model.estado = entity.estado
        model.fecha_pago_real = entity.fecha_pago_real
        model.config_dias_laborales_snapshot = entity.config_dias_laborales_snapshot
        return model
```

---

## Capa de Presentación

### 1. Serializers

```python
# backend/apps/presupuestal/presentation/serializers/op/cronograma_op_serializers.py

from rest_framework import serializers
from apps.presupuestal.infrastructure.models.op.cronograma_op_model import CronogramaPagoOP, EstadoCuotaOP
from apps.comun.serializers.fields import NaiveDateField


class CronogramaPagoOPSerializer(serializers.ModelSerializer):
    """Serializer para cronograma de pago de OP"""

    # Información de la cuota origen en el RP
    numero_cuota_rp = serializers.ReadOnlyField(source='cuota_origen_rp.numero_cuota')

    # Indicadores de negocio
    esta_vencida = serializers.ReadOnlyField()
    dias_hasta_pago = serializers.ReadOnlyField()

    # Campos de fecha con NaiveDateField
    fecha_pago_programada = NaiveDateField(required=True)
    fecha_pago_real = NaiveDateField(read_only=True)

    class Meta:
        model = CronogramaPagoOP
        fields = [
            'id', 'op', 'cuota_origen_rp', 'numero_cuota', 'numero_cuota_rp',
            'valor_cuota', 'porcentaje_cuota', 'descripcion',
            'fecha_pago_programada', 'fecha_pago_real', 'estado',
            'config_dias_laborales_snapshot', 'esta_vencida', 'dias_hasta_pago',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class HeredarCronogramaSerializer(serializers.Serializer):
    """Serializer para heredar cronograma desde RP"""

    rp_id = serializers.IntegerField(required=True)
    op_id = serializers.IntegerField(required=True)
    heredar_fechas = serializers.BooleanField(default=True)
    heredar_valores = serializers.BooleanField(default=True)
    heredar_descripciones = serializers.BooleanField(default=True)
    heredar_configuracion_dias = serializers.BooleanField(default=True)
    validar_suma_valores = serializers.BooleanField(default=True)


class ResumenCronogramaOPSerializer(serializers.Serializer):
    """Serializer para resumen de cronograma de OP"""

    total_cuotas = serializers.IntegerField()
    cuotas_pendientes = serializers.IntegerField()
    cuotas_pagadas = serializers.IntegerField()
    cuotas_vencidas = serializers.IntegerField()
    valor_total = serializers.DecimalField(max_digits=18, decimal_places=2)
    valor_pagado = serializers.DecimalField(max_digits=18, decimal_places=2)
    valor_pendiente = serializers.DecimalField(max_digits=18, decimal_places=2)
    proxima_cuota_fecha = NaiveDateField(allow_null=True)
    proxima_cuota_valor = serializers.DecimalField(
        max_digits=18, decimal_places=2, allow_null=True
    )
```

### 2. Views / ViewSets

```python
# backend/apps/presupuestal/presentation/api/op/cronograma_views.py

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Count, Q
from decimal import Decimal

from apps.presupuestal.infrastructure.models.op.cronograma_op_model import (
    CronogramaPagoOP, EstadoCuotaOP
)
from apps.presupuestal.presentation.serializers.op.cronograma_op_serializers import (
    CronogramaPagoOPSerializer,
    HeredarCronogramaSerializer,
    ResumenCronogramaOPSerializer
)
from apps.presupuestal.application.use_cases.obligaciones.heredar_cronograma_use_case import (
    HeredarCronogramaRPaOPUseCase
)
from apps.presupuestal.application.dtos.cronograma_herencia_dto import HeredarCronogramaInputDTO
from apps.presupuestal.infrastructure.repositories.cronograma_op_repository import (
    CronogramaPagoOPRepository
)
from apps.comun.utils.empresa_context import get_user_empresa


class CronogramaPagoOPViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestionar cronogramas de pago heredados en OPs

    Endpoints:
    - GET /api/ops/cronogramas/ - Listar todas las cuotas
    - GET /api/ops/cronogramas/{id}/ - Detalle de una cuota
    - POST /api/ops/cronogramas/heredar/ - Heredar cronograma desde RP
    - GET /api/ops/cronogramas/por_op/{op_id}/ - Cuotas de una OP
    - GET /api/ops/cronogramas/resumen/{op_id}/ - Resumen del cronograma de una OP
    """

    queryset = CronogramaPagoOP.objects.all()
    serializer_class = CronogramaPagoOPSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['op', 'estado', 'numero_cuota']

    def get_queryset(self):
        """Filtrar por empresa del usuario"""
        empresa = get_user_empresa(self.request)
        return super().get_queryset().filter(op__empresa=empresa)

    @action(detail=False, methods=['post'])
    def heredar(self, request):
        """
        Heredar cronograma desde RP a OP

        POST /api/ops/cronogramas/heredar/
        Body: {
            "rp_id": 1,
            "op_id": 1,
            "heredar_fechas": true,
            "heredar_valores": true,
            "heredar_descripciones": true,
            "heredar_configuracion_dias": true,
            "validar_suma_valores": true
        }
        """
        serializer = HeredarCronogramaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Crear DTO de entrada
        input_dto = HeredarCronogramaInputDTO(
            rp_id=serializer.validated_data['rp_id'],
            op_id=serializer.validated_data['op_id'],
            usuario_id=request.user.id,
            configuracion={
                'heredar_fechas': serializer.validated_data.get('heredar_fechas', True),
                'heredar_valores': serializer.validated_data.get('heredar_valores', True),
                'heredar_descripciones': serializer.validated_data.get('heredar_descripciones', True),
                'heredar_configuracion_dias': serializer.validated_data.get('heredar_configuracion_dias', True),
                'validar_suma_valores': serializer.validated_data.get('validar_suma_valores', True),
            }
        )

        # Ejecutar use case
        try:
            repository = CronogramaPagoOPRepository()
            use_case = HeredarCronogramaRPaOPUseCase(repository)
            resultado = use_case.ejecutar(input_dto)

            return Response({
                'success': resultado.exito,
                'message': resultado.mensaje,
                'data': {
                    'op_id': resultado.op_id,
                    'total_cuotas': resultado.total_cuotas,
                    'valor_total': str(resultado.valor_total),
                    'cuotas': [
                        {
                            'numero_cuota': cuota.numero_cuota,
                            'valor_cuota': str(cuota.valor_cuota),
                            'fecha_pago_programada': cuota.fecha_pago_programada.isoformat(),
                            'descripcion': cuota.descripcion
                        }
                        for cuota in resultado.cuotas_heredadas
                    ]
                },
                'advertencias': resultado.advertencias
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al heredar cronograma: {str(e)}',
                'errors': [str(e)]
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], url_path='por_op/(?P<op_id>[^/.]+)')
    def por_op(self, request, op_id=None):
        """
        Obtener todas las cuotas de una OP

        GET /api/ops/cronogramas/por_op/{op_id}/
        """
        empresa = get_user_empresa(request)
        cuotas = self.get_queryset().filter(
            op_id=op_id,
            op__empresa=empresa
        ).order_by('numero_cuota')

        serializer = self.get_serializer(cuotas, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'total': cuotas.count()
        })

    @action(detail=False, methods=['get'], url_path='resumen/(?P<op_id>[^/.]+)')
    def resumen(self, request, op_id=None):
        """
        Obtener resumen del cronograma de una OP

        GET /api/ops/cronogramas/resumen/{op_id}/
        """
        empresa = get_user_empresa(request)
        cuotas = self.get_queryset().filter(
            op_id=op_id,
            op__empresa=empresa
        )

        if not cuotas.exists():
            return Response({
                'success': False,
                'message': 'No se encontró cronograma para esta OP'
            }, status=status.HTTP_404_NOT_FOUND)

        # Estadísticas
        total_cuotas = cuotas.count()
        cuotas_pendientes = cuotas.filter(estado=EstadoCuotaOP.PENDIENTE).count()
        cuotas_pagadas = cuotas.filter(estado=EstadoCuotaOP.PAGADA).count()
        cuotas_vencidas = cuotas.filter(estado=EstadoCuotaOP.VENCIDA).count()

        valor_total = cuotas.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0')
        valor_pagado = cuotas.filter(estado=EstadoCuotaOP.PAGADA).aggregate(
            total=Sum('valor_cuota')
        )['total'] or Decimal('0')
        valor_pendiente = valor_total - valor_pagado

        # Próxima cuota
        proxima_cuota = cuotas.filter(
            estado=EstadoCuotaOP.PENDIENTE
        ).order_by('fecha_pago_programada').first()

        resumen = {
            'total_cuotas': total_cuotas,
            'cuotas_pendientes': cuotas_pendientes,
            'cuotas_pagadas': cuotas_pagadas,
            'cuotas_vencidas': cuotas_vencidas,
            'valor_total': valor_total,
            'valor_pagado': valor_pagado,
            'valor_pendiente': valor_pendiente,
            'proxima_cuota_fecha': proxima_cuota.fecha_pago_programada if proxima_cuota else None,
            'proxima_cuota_valor': proxima_cuota.valor_cuota if proxima_cuota else None
        }

        serializer = ResumenCronogramaOPSerializer(data=resumen)
        serializer.is_valid()

        return Response({
            'success': True,
            'data': serializer.data
        })
```

### 3. URLs

```python
# backend/apps/presupuestal/presentation/api/op/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .op_views import ObligacionPresupuestalViewSet
from .cronograma_views import CronogramaPagoOPViewSet

router = DefaultRouter()
router.register(r'obligaciones', ObligacionPresupuestalViewSet, basename='obligacion')
router.register(r'cronogramas', CronogramaPagoOPViewSet, basename='cronograma-op')

urlpatterns = [
    path('', include(router.urls)),
]
```

---

## Implementación Frontend

### 1. Tipos TypeScript

```typescript
// frontend/src/modules/presupuestal/obligaciones/types/cronograma.types.ts

export interface CuotaCronogramaOP {
  id: number;
  op: number;
  cuota_origen_rp: number;
  numero_cuota: number;
  numero_cuota_rp: number;
  valor_cuota: string;
  porcentaje_cuota: string;
  descripcion: string;
  fecha_pago_programada: string;
  fecha_pago_real: string | null;
  estado: 'PENDIENTE' | 'PAGADA' | 'VENCIDA' | 'ANULADA';
  esta_vencida: boolean;
  dias_hasta_pago: number;
  config_dias_laborales_snapshot: any;
  created_at: string;
  updated_at: string;
}

export interface ResumenCronogramaOP {
  total_cuotas: number;
  cuotas_pendientes: number;
  cuotas_pagadas: number;
  cuotas_vencidas: number;
  valor_total: string;
  valor_pagado: string;
  valor_pendiente: string;
  proxima_cuota_fecha: string | null;
  proxima_cuota_valor: string | null;
}

export interface HeredarCronogramaRequest {
  rp_id: number;
  op_id: number;
  heredar_fechas?: boolean;
  heredar_valores?: boolean;
  heredar_descripciones?: boolean;
  heredar_configuracion_dias?: boolean;
  validar_suma_valores?: boolean;
}

export interface HeredarCronogramaResponse {
  success: boolean;
  message: string;
  data: {
    op_id: number;
    total_cuotas: number;
    valor_total: string;
    cuotas: Array<{
      numero_cuota: number;
      valor_cuota: string;
      fecha_pago_programada: string;
      descripcion: string;
    }>;
  };
  advertencias: string[];
}
```

### 2. Servicio API

```typescript
// frontend/src/modules/presupuestal/obligaciones/services/cronogramaOPService.ts

import api from '@/services/api';
import type {
  CuotaCronogramaOP,
  ResumenCronogramaOP,
  HeredarCronogramaRequest,
  HeredarCronogramaResponse,
} from '../types/cronograma.types';

export const cronogramaOPService = {
  /**
   * Heredar cronograma desde RP a OP
   */
  heredarCronograma: async (
    data: HeredarCronogramaRequest
  ): Promise<HeredarCronogramaResponse> => {
    const response = await api.post<HeredarCronogramaResponse>(
      '/ops/cronogramas/heredar/',
      data
    );
    return response.data;
  },

  /**
   * Obtener cuotas de una OP
   */
  obtenerCuotasPorOP: async (opId: number): Promise<CuotaCronogramaOP[]> => {
    const response = await api.get<{
      success: boolean;
      data: CuotaCronogramaOP[];
    }>(`/ops/cronogramas/por_op/${opId}/`);
    return response.data.data;
  },

  /**
   * Obtener resumen de cronograma de una OP
   */
  obtenerResumenCronograma: async (opId: number): Promise<ResumenCronogramaOP> => {
    const response = await api.get<{
      success: boolean;
      data: ResumenCronogramaOP;
    }>(`/ops/cronogramas/resumen/${opId}/`);
    return response.data.data;
  },

  /**
   * Obtener detalle de una cuota
   */
  obtenerCuota: async (cuotaId: number): Promise<CuotaCronogramaOP> => {
    const response = await api.get<CuotaCronogramaOP>(
      `/ops/cronogramas/${cuotaId}/`
    );
    return response.data;
  },

  /**
   * Listar todas las cuotas (con filtros)
   */
  listar: async (params?: {
    op?: number;
    estado?: string;
    numero_cuota?: number;
  }): Promise<CuotaCronogramaOP[]> => {
    const response = await api.get<{ results: CuotaCronogramaOP[] }>(
      '/ops/cronogramas/',
      { params }
    );
    return response.data.results;
  },
};
```

### 3. Componente: Tabla de Cronograma

```typescript
// frontend/src/modules/presupuestal/obligaciones/components/TablaCronogramaOP.tsx

import React from 'react';
import { Badge } from '@/components/ui/badge';
import { formatDate, formatCurrency } from '@/utils/formatting';
import type { CuotaCronogramaOP } from '../types/cronograma.types';

interface Props {
  cuotas: CuotaCronogramaOP[];
  loading?: boolean;
}

const getEstadoBadge = (estado: string, estaVencida: boolean) => {
  if (estado === 'PAGADA') {
    return <Badge variant="success">Pagada</Badge>;
  }
  if (estaVencida || estado === 'VENCIDA') {
    return <Badge variant="destructive">Vencida</Badge>;
  }
  if (estado === 'PENDIENTE') {
    return <Badge variant="warning">Pendiente</Badge>;
  }
  if (estado === 'ANULADA') {
    return <Badge variant="secondary">Anulada</Badge>;
  }
  return <Badge>{estado}</Badge>;
};

export const TablaCronogramaOP: React.FC<Props> = ({ cuotas, loading }) => {
  if (loading) {
    return <div className="text-center py-8">Cargando cronograma...</div>;
  }

  if (!cuotas || cuotas.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        No hay cuotas en el cronograma
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Cuota
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Descripción
            </th>
            <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">
              Valor
            </th>
            <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">
              %
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Fecha Programada
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Fecha Real
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Estado
            </th>
            <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">
              Días
            </th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {cuotas.map((cuota) => (
            <tr
              key={cuota.id}
              className={cuota.esta_vencida ? 'bg-red-50' : ''}
            >
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {cuota.numero_cuota}
              </td>
              <td className="px-6 py-4 text-sm text-gray-900">
                {cuota.descripcion}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-900">
                {formatCurrency(parseFloat(cuota.valor_cuota))}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-600">
                {parseFloat(cuota.porcentaje_cuota).toFixed(2)}%
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                {formatDate(cuota.fecha_pago_programada)}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                {cuota.fecha_pago_real
                  ? formatDate(cuota.fecha_pago_real)
                  : '-'}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm">
                {getEstadoBadge(cuota.estado, cuota.esta_vencida)}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-600">
                {cuota.dias_hasta_pago > 0 ? cuota.dias_hasta_pago : '-'}
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot className="bg-gray-50">
          <tr>
            <td
              colSpan={2}
              className="px-6 py-4 text-sm font-medium text-gray-900"
            >
              Total
            </td>
            <td className="px-6 py-4 text-sm text-right font-bold text-gray-900">
              {formatCurrency(
                cuotas.reduce(
                  (sum, cuota) => sum + parseFloat(cuota.valor_cuota),
                  0
                )
              )}
            </td>
            <td className="px-6 py-4 text-sm text-right font-medium text-gray-600">
              {cuotas
                .reduce(
                  (sum, cuota) => sum + parseFloat(cuota.porcentaje_cuota),
                  0
                )
                .toFixed(2)}
              %
            </td>
            <td colSpan={4}></td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
};
```

### 4. Componente: Resumen de Cronograma

```typescript
// frontend/src/modules/presupuestal/obligaciones/components/ResumenCronogramaOP.tsx

import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { formatCurrency, formatDate } from '@/utils/formatting';
import type { ResumenCronogramaOP } from '../types/cronograma.types';

interface Props {
  resumen: ResumenCronogramaOP;
}

export const ResumenCronogramaOP: React.FC<Props> = ({ resumen }) => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-gray-600">
            Total Cuotas
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{resumen.total_cuotas}</div>
          <div className="text-xs text-gray-500 mt-1">
            Pendientes: {resumen.cuotas_pendientes} | Pagadas:{' '}
            {resumen.cuotas_pagadas}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-gray-600">
            Valor Total
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">
            {formatCurrency(parseFloat(resumen.valor_total))}
          </div>
          <div className="text-xs text-gray-500 mt-1">
            Cronograma completo
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-gray-600">
            Valor Pagado
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-green-600">
            {formatCurrency(parseFloat(resumen.valor_pagado))}
          </div>
          <div className="text-xs text-gray-500 mt-1">
            {resumen.cuotas_pagadas} cuotas
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-gray-600">
            Próxima Cuota
          </CardTitle>
        </CardHeader>
        <CardContent>
          {resumen.proxima_cuota_fecha ? (
            <>
              <div className="text-lg font-bold">
                {formatDate(resumen.proxima_cuota_fecha)}
              </div>
              <div className="text-sm text-gray-600 mt-1">
                {formatCurrency(parseFloat(resumen.proxima_cuota_valor || '0'))}
              </div>
            </>
          ) : (
            <div className="text-sm text-gray-500">No hay cuotas pendientes</div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
```

### 5. Hook Custom

```typescript
// frontend/src/modules/presupuestal/obligaciones/hooks/useCronogramaOP.ts

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { cronogramaOPService } from '../services/cronogramaOPService';
import type { HeredarCronogramaRequest } from '../types/cronograma.types';
import { toast } from '@/hooks/use-toast';

export const useCronogramaOP = (opId?: number) => {
  const queryClient = useQueryClient();

  // Query para obtener cuotas por OP
  const cuotasQuery = useQuery({
    queryKey: ['cronograma-op', opId],
    queryFn: () => cronogramaOPService.obtenerCuotasPorOP(opId!),
    enabled: !!opId,
  });

  // Query para obtener resumen
  const resumenQuery = useQuery({
    queryKey: ['cronograma-op-resumen', opId],
    queryFn: () => cronogramaOPService.obtenerResumenCronograma(opId!),
    enabled: !!opId,
  });

  // Mutation para heredar cronograma
  const heredarMutation = useMutation({
    mutationFn: (data: HeredarCronogramaRequest) =>
      cronogramaOPService.heredarCronograma(data),
    onSuccess: (data) => {
      toast({
        title: 'Cronograma heredado',
        description: data.message,
        variant: 'default',
      });

      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['cronograma-op', data.data.op_id] });
      queryClient.invalidateQueries({ queryKey: ['cronograma-op-resumen', data.data.op_id] });
      queryClient.invalidateQueries({ queryKey: ['obligaciones'] });
    },
    onError: (error: any) => {
      toast({
        title: 'Error al heredar cronograma',
        description: error.response?.data?.message || error.message,
        variant: 'destructive',
      });
    },
  });

  return {
    cuotas: cuotasQuery.data || [],
    resumen: resumenQuery.data,
    isLoadingCuotas: cuotasQuery.isLoading,
    isLoadingResumen: resumenQuery.isLoading,
    heredarCronograma: heredarMutation.mutate,
    isHeredando: heredarMutation.isPending,
  };
};
```

---

## Validaciones y Reglas de Negocio

### 1. Validaciones en Backend

```python
# backend/apps/presupuestal/domain/validators/reglas_cronograma.py

from decimal import Decimal
from typing import List
from django.core.exceptions import ValidationError

class ReglasNegocioCronograma:
    """
    Reglas de negocio para cronogramas de pago
    """

    @staticmethod
    def validar_rp_tiene_cronograma(rp: 'RegistroPresupuestal') -> None:
        """El RP debe tener cronograma definido"""
        if not rp.tiene_cronograma:
            raise ValidationError(
                'El RP no tiene cronograma de pagos. '
                'Debe crear un cronograma antes de heredarlo.'
            )

    @staticmethod
    def validar_op_sin_cronograma_previo(op: 'ObligacionPresupuestal') -> None:
        """La OP no debe tener cronograma previo"""
        if hasattr(op, 'tiene_cronograma_heredado') and op.tiene_cronograma_heredado:
            raise ValidationError('La OP ya tiene un cronograma heredado')

    @staticmethod
    def validar_op_pertenece_a_rp(op: 'ObligacionPresupuestal', rp: 'RegistroPresupuestal') -> None:
        """La OP debe pertenecer al RP"""
        if op.rp_id != rp.id:
            raise ValidationError('La OP no pertenece al RP especificado')

    @staticmethod
    def validar_estado_op_permite_modificacion(op: 'ObligacionPresupuestal') -> None:
        """La OP debe estar en estado que permita modificaciones"""
        from apps.presupuestal.infrastructure.models.op.op_model import EstadoOP

        if op.estado not in [EstadoOP.ELABORADA]:
            raise ValidationError(
                f'La OP debe estar en estado ELABORADA para heredar cronograma. '
                f'Estado actual: {op.estado}'
            )

    @staticmethod
    def validar_suma_cuotas_igual_valor_total(
        cuotas: List['CronogramaPagoOPEntity'],
        valor_total: Decimal,
        tolerancia: Decimal = Decimal('0.01')
    ) -> None:
        """La suma de cuotas debe ser igual al valor total de la OP"""
        suma = sum(cuota.valor_cuota for cuota in cuotas)
        diferencia = abs(suma - valor_total)

        if diferencia > tolerancia:
            raise ValidationError(
                f'La suma de valores de cuotas ({suma}) no coincide con '
                f'el valor total de la OP ({valor_total}). Diferencia: {diferencia}'
            )

    @staticmethod
    def validar_fechas_cronologicas(cuotas: List['CronogramaPagoOPEntity']) -> None:
        """Las fechas de pago deben ser cronológicas"""
        cuotas_ordenadas = sorted(cuotas, key=lambda c: c.numero_cuota)

        for i in range(len(cuotas_ordenadas) - 1):
            if cuotas_ordenadas[i].fecha_pago_programada >= cuotas_ordenadas[i + 1].fecha_pago_programada:
                raise ValidationError(
                    f'La cuota {cuotas_ordenadas[i].numero_cuota} tiene fecha '
                    f'que no es anterior a la cuota {cuotas_ordenadas[i + 1].numero_cuota}'
                )

    @staticmethod
    def validar_numeros_cuota_consecutivos(cuotas: List['CronogramaPagoOPEntity']) -> None:
        """Los números de cuota deben ser consecutivos desde 1"""
        numeros = sorted([cuota.numero_cuota for cuota in cuotas])
        esperados = list(range(1, len(cuotas) + 1))

        if numeros != esperados:
            raise ValidationError(
                f'Los números de cuota deben ser consecutivos desde 1. '
                f'Se encontró: {numeros}'
            )
```

### 2. Reglas de Integridad

- **R1:** El RP debe tener cronograma definido (`tiene_cronograma = True`)
- **R2:** La OP no debe tener cronograma heredado previamente
- **R3:** La OP debe pertenecer al RP desde el cual se hereda
- **R4:** La OP debe estar en estado `ELABORADA` para permitir herencia
- **R5:** La suma de valores de cuotas debe coincidir con el valor total de la OP (tolerancia ±0.01)
- **R6:** Los números de cuota deben ser consecutivos desde 1
- **R7:** Las fechas de pago deben ser cronológicas
- **R8:** Todos los valores de cuotas deben ser positivos
- **R9:** Los porcentajes de cuotas deben sumar 100% (tolerancia ±0.01)
- **R10:** Cada cuota heredada debe mantener referencia a su cuota origen en el RP

---

## Casos de Prueba

### 1. Tests Unitarios - Validadores

```python
# backend/apps/presupuestal/tests/test_cronograma_herencia_validator.py

import pytest
from decimal import Decimal
from datetime import date
from django.core.exceptions import ValidationError

from apps.presupuestal.domain.validators.cronograma_herencia_validator import CronogramaHerenciaValidator
from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity


class TestCronogramaHerenciaValidator:

    def test_validar_suma_valores_exitoso(self):
        """Debe validar correctamente cuando la suma coincide"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=1, numero_cuota=1,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 1', fecha_pago_programada=date(2025, 1, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=2, numero_cuota=2,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 2', fecha_pago_programada=date(2025, 2, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
        ]

        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('100.00'))

    def test_validar_suma_valores_falla_diferencia_excede_tolerancia(self):
        """Debe fallar cuando la diferencia excede la tolerancia"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=1, numero_cuota=1,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 1', fecha_pago_programada=date(2025, 1, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
        ]

        with pytest.raises(ValueError, match='no coincide'):
            CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('100.00'))

    def test_validar_numero_cuotas_consecutivos_exitoso(self):
        """Debe validar cuotas consecutivas correctamente"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=i, numero_cuota=i,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion=f'Cuota {i}', fecha_pago_programada=date(2025, i, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            )
            for i in range(1, 4)
        ]

        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)

    def test_validar_numero_cuotas_falla_no_consecutivos(self):
        """Debe fallar con números no consecutivos"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=1, numero_cuota=1,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 1', fecha_pago_programada=date(2025, 1, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=3, numero_cuota=3,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 3', fecha_pago_programada=date(2025, 3, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
        ]

        with pytest.raises(ValueError, match='consecutivos'):
            CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)

    def test_validar_fechas_cronologicas_exitoso(self):
        """Debe validar fechas cronológicas correctamente"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=1, numero_cuota=1,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 1', fecha_pago_programada=date(2025, 1, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=2, numero_cuota=2,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 2', fecha_pago_programada=date(2025, 2, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
        ]

        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)

    def test_validar_fechas_cronologicas_falla_orden_incorrecto(self):
        """Debe fallar con fechas en orden incorrecto"""
        cuotas = [
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=1, numero_cuota=1,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 1', fecha_pago_programada=date(2025, 2, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
            CronogramaPagoOPEntity(
                id=None, op_id=1, cuota_origen_rp_id=2, numero_cuota=2,
                valor_cuota=Decimal('50.00'), porcentaje_cuota=Decimal('50.00'),
                descripcion='Cuota 2', fecha_pago_programada=date(2025, 1, 15),
                estado='PENDIENTE', fecha_pago_real=None,
                config_dias_laborales_snapshot=None, created_at=None
            ),
        ]

        with pytest.raises(ValueError, match='no es anterior'):
            CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
```

### 2. Tests de Integración - Use Case

```python
# backend/apps/presupuestal/tests/test_heredar_cronograma_use_case.py

import pytest
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model

from apps.presupuestal.application.use_cases.obligaciones.heredar_cronograma_use_case import (
    HeredarCronogramaRPaOPUseCase
)
from apps.presupuestal.application.dtos.cronograma_herencia_dto import HeredarCronogramaInputDTO
from apps.presupuestal.infrastructure.repositories.cronograma_op_repository import (
    CronogramaPagoOPRepository
)
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, CronogramaPago
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal
from apps.comun.models import Empresa

User = get_user_model()


@pytest.mark.django_db
class TestHeredarCronogramaUseCase(TestCase):

    def setUp(self):
        """Setup de datos de prueba"""
        # Crear empresa
        self.empresa = Empresa.objects.create(
            razon_social='Empresa Test',
            nit='123456789'
        )

        # Crear usuario
        self.usuario = User.objects.create_user(
            email='test@test.com',
            password='test123',
            empresa=self.empresa
        )

        # Crear RP con cronograma
        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_rp='RP-2025-0001',
            vigencia_fiscal=2025,
            valor_contrato=Decimal('1000.00'),
            valor_cdp_total=Decimal('1000.00'),
            tiene_cronograma=True,
            created_by=self.usuario
        )

        # Crear cuotas del cronograma del RP
        self.cuotas_rp = [
            CronogramaPago.objects.create(
                rp=self.rp,
                numero_cuota=1,
                valor_cuota=Decimal('500.00'),
                porcentaje_cuota=Decimal('50.00'),
                descripcion='Primera cuota',
                fecha_pago_programada=date(2025, 1, 15),
                created_by=self.usuario
            ),
            CronogramaPago.objects.create(
                rp=self.rp,
                numero_cuota=2,
                valor_cuota=Decimal('500.00'),
                porcentaje_cuota=Decimal('50.00'),
                descripcion='Segunda cuota',
                fecha_pago_programada=date(2025, 2, 15),
                created_by=self.usuario
            ),
        ]

        # Crear OP
        self.op = ObligacionPresupuestal.objects.create(
            empresa=self.empresa,
            rp=self.rp,
            numero_op='OP-2025-0001',
            vigencia_fiscal=2025,
            valor_total=Decimal('1000.00'),
            documento_tipo='FACTURA',
            documento_numero='F-001',
            documento_fecha=date(2025, 1, 10),
            objeto_obligacion='Test',
            estado='ELABORADA',
            created_by=self.usuario
        )

        # Instanciar use case
        repository = CronogramaPagoOPRepository()
        self.use_case = HeredarCronogramaRPaOPUseCase(repository)

    def test_heredar_cronograma_exitoso(self):
        """Debe heredar el cronograma correctamente"""
        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        resultado = self.use_case.ejecutar(input_dto)

        assert resultado.exito is True
        assert resultado.total_cuotas == 2
        assert resultado.valor_total == Decimal('1000.00')
        assert len(resultado.cuotas_heredadas) == 2

        # Verificar que la OP se marcó con cronograma heredado
        self.op.refresh_from_db()
        assert self.op.tiene_cronograma_heredado is True

    def test_heredar_cronograma_falla_rp_sin_cronograma(self):
        """Debe fallar si el RP no tiene cronograma"""
        self.rp.tiene_cronograma = False
        self.rp.save()

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        with pytest.raises(ValidationError, match='no tiene cronograma'):
            self.use_case.ejecutar(input_dto)

    def test_heredar_cronograma_falla_op_ya_tiene_cronograma(self):
        """Debe fallar si la OP ya tiene cronograma heredado"""
        self.op.tiene_cronograma_heredado = True
        self.op.save()

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        with pytest.raises(ValidationError, match='ya tiene un cronograma'):
            self.use_case.ejecutar(input_dto)

    def test_heredar_cronograma_falla_op_no_pertenece_a_rp(self):
        """Debe fallar si la OP no pertenece al RP"""
        # Crear otro RP
        otro_rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_rp='RP-2025-0002',
            vigencia_fiscal=2025,
            valor_contrato=Decimal('500.00'),
            valor_cdp_total=Decimal('500.00'),
            tiene_cronograma=True,
            created_by=self.usuario
        )

        input_dto = HeredarCronogramaInputDTO(
            rp_id=otro_rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        with pytest.raises(ValidationError, match='no pertenece al RP'):
            self.use_case.ejecutar(input_dto)
```

### 3. Tests E2E - Frontend

```typescript
// frontend/src/modules/presupuestal/obligaciones/__tests__/cronograma.e2e.test.ts

import { test, expect } from '@playwright/test';

test.describe('Herencia de Cronograma RP a OP', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', 'admin@test.com');
    await page.fill('input[name="password"]', 'admin123');
    await page.click('button[type="submit"]');

    // Esperar a que cargue el dashboard
    await page.waitForURL('/dashboard');
  });

  test('Debe heredar cronograma al crear OP desde RP', async ({ page }) => {
    // Navegar a crear OP
    await page.goto('/obligaciones/crear');

    // Seleccionar RP con cronograma
    await page.click('select[name="rp"]');
    await page.selectOption('select[name="rp"]', { label: 'RP-2025-0001' });

    // Completar formulario
    await page.fill('input[name="documento_numero"]', 'F-001');
    await page.fill('input[name="valor_total"]', '1000000');
    await page.fill('textarea[name="objeto_obligacion"]', 'Test obligación');

    // Marcar checkbox de heredar cronograma
    await page.check('input[name="heredar_cronograma"]');

    // Crear OP
    await page.click('button:has-text("Crear Obligación")');

    // Esperar notificación de éxito
    await expect(page.locator('.toast-success')).toBeVisible();
    await expect(page.locator('.toast-success')).toContainText(
      'Cronograma heredado exitosamente'
    );

    // Verificar que se muestra el cronograma heredado
    await expect(page.locator('table.cronograma-op')).toBeVisible();
    await expect(page.locator('table.cronograma-op tbody tr')).toHaveCount(12);
  });

  test('Debe mostrar resumen de cronograma heredado', async ({ page }) => {
    // Navegar a detalle de OP con cronograma
    await page.goto('/obligaciones/1');

    // Verificar tarjeta de resumen
    await expect(page.locator('.resumen-cronograma')).toBeVisible();
    await expect(page.locator('.resumen-cronograma .total-cuotas')).toContainText('12');
    await expect(page.locator('.resumen-cronograma .valor-total')).toContainText('$1,000,000');
  });

  test('Debe validar que suma de cuotas coincida con valor OP', async ({ page }) => {
    // Navegar a crear OP
    await page.goto('/obligaciones/crear');

    // Seleccionar RP
    await page.selectOption('select[name="rp"]', { label: 'RP-2025-0001' });

    // Ingresar valor diferente al del cronograma
    await page.fill('input[name="valor_total"]', '500000');
    await page.check('input[name="heredar_cronograma"]');

    // Intentar crear
    await page.click('button:has-text("Crear Obligación")');

    // Verificar mensaje de error
    await expect(page.locator('.toast-error')).toBeVisible();
    await expect(page.locator('.toast-error')).toContainText(
      'no coincide con el valor total'
    );
  });
});
```

---

## Plan de Implementación

### Fase 1: Dominio (Semana 1)
1. Crear entidad `CronogramaPagoOPEntity`
2. Crear value objects de configuración
3. Implementar validadores de dominio
4. Definir interfaces de repositorio
5. Escribir tests unitarios de dominio

**Entregable:** Capa de dominio completa con tests ✅

### Fase 2: Aplicación (Semana 2)
1. Crear DTOs
2. Implementar use case `HeredarCronogramaRPaOPUseCase`
3. Escribir tests de use case
4. Documentar flujos de negocio

**Entregable:** Use case funcional con tests ✅

### Fase 3: Infraestructura (Semana 3)
1. Crear modelo Django `CronogramaPagoOP`
2. Crear migración de base de datos
3. Implementar repositorio
4. Implementar mapper
5. Actualizar modelo `ObligacionPresupuestal`
6. Escribir tests de integración

**Entregable:** Modelos y repositorios con persistencia ✅

### Fase 4: Presentación (Semana 4)
1. Crear serializers DRF
2. Implementar ViewSet `CronogramaPagoOPViewSet`
3. Configurar URLs
4. Escribir tests de API
5. Documentar endpoints en Swagger

**Entregable:** API REST completa ✅

### Fase 5: Frontend (Semana 5-6)
1. Definir tipos TypeScript
2. Crear servicio API
3. Implementar hook `useCronogramaOP`
4. Crear componente `TablaCronogramaOP`
5. Crear componente `ResumenCronogramaOP`
6. Integrar en formulario de crear OP
7. Escribir tests E2E

**Entregable:** UI completa con interacciones ✅

### Fase 6: Testing y Documentación (Semana 7)
1. Pruebas de integración completas
2. Pruebas de rendimiento
3. Documentación de usuario
4. Documentación técnica
5. Capacitación a usuarios

**Entregable:** Sistema probado y documentado ✅

### Fase 7: Despliegue (Semana 8)
1. Deploy en ambiente de staging
2. Pruebas de aceptación
3. Correcciones finales
4. Deploy en producción
5. Monitoreo post-despliegue

**Entregable:** Sistema en producción ✅

---

## Consideraciones Técnicas

### Rendimiento
- Usar `bulk_create()` para crear múltiples cuotas en una sola transacción
- Indexar campos de búsqueda frecuente (`op_id`, `estado`, `fecha_pago_programada`)
- Implementar paginación en listados de cuotas

### Seguridad
- Validar permisos por empresa (multi-tenant)
- Usar `@transaction.atomic` en operaciones críticas
- Sanitizar inputs en frontend y backend

### Mantenibilidad
- Seguir principios SOLID
- Documentar código con docstrings
- Usar tipos estrictos en TypeScript
- Mantener tests actualizados

### Escalabilidad
- Diseño preparado para múltiples empresas
- Soporte para grandes volúmenes de cronogramas
- Arquitectura que permite extensiones futuras

---

## Conclusiones

Esta especificación técnica provee una implementación completa del sistema de herencia de cronogramas de pagos desde RP hacia OP, siguiendo los principios de DDD y Clean Architecture. El diseño garantiza:

1. ✅ **Exactitud:** Replicación precisa de fechas y valores
2. ✅ **Integridad:** Validaciones robustas en todas las capas
3. ✅ **Trazabilidad:** Referencia completa entre cuotas heredadas y originales
4. ✅ **Independencia:** Cambios en RP no afectan OPs existentes
5. ✅ **Mantenibilidad:** Código limpio y bien estructurado
6. ✅ **Escalabilidad:** Preparado para crecimiento

El sistema está listo para ser implementado siguiendo el plan de fases propuesto.
