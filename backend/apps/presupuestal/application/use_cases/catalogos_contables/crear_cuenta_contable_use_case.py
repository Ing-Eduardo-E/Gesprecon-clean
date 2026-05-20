"""
Use Case: Crear cuenta contable individual
"""
import logging
from typing import Dict
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

logger = logging.getLogger(__name__)


class CrearCuentaContableUseCase:
    """
    Use Case para crear una cuenta contable individual
    Retorna el objeto CatalogoContable creado
    """

    def _calcular_naturaleza(self, clase_contable: int) -> str:
        """
        Calcular naturaleza contable según normativa CGN colombiana
        Clase 1 (Activo): Débito
        Clase 2 (Pasivo): Crédito
        Clase 3 (Patrimonio): Crédito
        Clase 4 (Ingresos): Crédito
        Clase 5 (Gastos): Débito
        Clase 6 (Cuentas Orden Deudoras): Débito
        Clase 7 (Cuentas Orden Acreedoras): Crédito
        Clase 8 (Cuentas Control): Débito
        Clase 9 (Cuentas Contingentes): Débito
        """
        naturaleza_por_clase = {
            1: 'DEBITO',   # Activo
            2: 'CREDITO',  # Pasivo
            3: 'CREDITO',  # Patrimonio
            4: 'CREDITO',  # Ingresos
            5: 'DEBITO',   # Gastos
            6: 'DEBITO',   # Cuentas Orden Deudoras
            7: 'CREDITO',  # Cuentas Orden Acreedoras
            8: 'DEBITO',   # Cuentas Control
            9: 'DEBITO',   # Cuentas Contingentes
        }
        return naturaleza_por_clase.get(clase_contable, 'DEBITO')

    def execute(self, data: Dict) -> CatalogoContable:
        logger.info(f"Creando cuenta contable: {data.get('codigo')}")

        tipo_entidad = data.get('tipo_entidad')
        codigo = data.get('codigo')

        if tipo_entidad not in ['PUBLICA', 'EICE']:
            raise ValidationError(f"Tipo de entidad inválido: {tipo_entidad}")

        # Verificar que no exista
        if CatalogoContable.objects.filter(codigo=codigo, tipo_entidad=tipo_entidad).exists():
            raise ValidationError(f"Ya existe una cuenta con código {codigo} para {tipo_entidad}")

        try:
            with transaction.atomic():
                # Calcular clase y nivel automáticamente
                codigo_limpio = codigo.replace('.', '').strip()
                clase_contable = int(codigo_limpio[0])
                nivel = len(codigo_limpio)

                # Calcular naturaleza automáticamente si no se especifica
                naturaleza = data.get('naturaleza')
                if not naturaleza:
                    naturaleza = self._calcular_naturaleza(clase_contable)
                    logger.info(f"Naturaleza calculada automáticamente: {naturaleza} para clase {clase_contable}")

                cuenta = CatalogoContable.objects.create(
                    codigo=codigo,
                    denominacion=data['denominacion'],
                    tipo_entidad=tipo_entidad,
                    clase_contable=clase_contable,
                    nivel=nivel,
                    naturaleza=naturaleza,
                    descripcion=data.get('descripcion', '')
                )

                logger.info(f"Cuenta contable creada exitosamente: {cuenta.id} - {cuenta.codigo} ({cuenta.naturaleza})")

                # Retornar el objeto del modelo completo para serialización
                return cuenta

        except Exception as e:
            logger.error(f"Error creando cuenta: {e}")
            raise ValidationError(f"Error al crear cuenta: {str(e)}")
