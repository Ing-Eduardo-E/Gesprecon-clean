"""
Use Case: Importar Catálogos Contables de forma masiva desde CSV
"""
import csv
import logging
from typing import Dict, List, Any
from io import TextIOWrapper
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.catalogos_contables import (
    CatalogoContable,
    TipoEntidadContable
)

logger = logging.getLogger(__name__)


class ImportarCatalogosContablesUseCase:
    """
    Use Case para importar catálogos contables desde archivo CSV
    
    Modos disponibles:
    - AGREGAR_NUEVOS: Solo importa cuentas que NO existen
    - AGREGAR: Actualiza cuentas existentes y agrega las nuevas
    
    Formato CSV esperado:
    CÓDIGO,DENOMINACIÓN
    1,ACTIVOS
    """

    def execute(
        self,
        tipo_entidad: str,
        archivo_csv,
        modo: str = 'AGREGAR_NUEVOS',
        validar_solo: bool = False
    ) -> Dict[str, Any]:
        logger.info(f"Iniciando importación de catálogo contable {tipo_entidad}")

        if tipo_entidad not in ['PUBLICA', 'EICE']:
            raise ValidationError(f"Tipo de entidad inválido: {tipo_entidad}")

        cuentas_validadas, errores = self._leer_y_validar_csv(archivo_csv, tipo_entidad)
        total_filas = len(cuentas_validadas) + len(errores)
        exitosos = 0
        omitidos = 0

        if validar_solo:
            mensaje = f"Validación completada: {len(cuentas_validadas)} válidas, {len(errores)} errores"
            return {
                'tipo_entidad': tipo_entidad,
                'modo': modo,
                'total_filas': total_filas,
                'exitosos': len(cuentas_validadas),
                'omitidos': 0,
                'errores': len(errores),
                'validacion_solo': True,
                'detalles_errores': errores,
                'mensaje': mensaje
            }

        try:
            with transaction.atomic():
                codigos_existentes = set()
                if modo == 'AGREGAR_NUEVOS':
                    codigos_existentes = set(
                        CatalogoContable.objects.filter(
                            tipo_entidad=tipo_entidad
                        ).values_list('codigo', flat=True)
                    )

                for cuenta_data in cuentas_validadas:
                    codigo = cuenta_data.get('codigo', 'N/A')
                    fila_numero = cuenta_data.pop('_fila_numero', 'N/A')
                    
                    try:
                        if modo == 'AGREGAR_NUEVOS' and codigo in codigos_existentes:
                            omitidos += 1
                            continue

                        cuenta_existente = CatalogoContable.objects.filter(
                            codigo=codigo,
                            tipo_entidad=tipo_entidad
                        ).first()

                        if cuenta_existente:
                            cuenta_existente.denominacion = cuenta_data['denominacion']
                            cuenta_existente.clase_contable = cuenta_data['clase_contable']
                            cuenta_existente.nivel = cuenta_data['nivel']
                            cuenta_existente.naturaleza = cuenta_data['naturaleza']
                            cuenta_existente.save()
                            omitidos += 1
                        else:
                            CatalogoContable.objects.create(**cuenta_data)
                            exitosos += 1

                    except Exception as e:
                        logger.error(f"Error guardando cuenta {codigo}: {e}")
                        errores.append({
                            'fila': fila_numero,
                            'codigo': codigo,
                            'error': str(e)
                        })

            mensaje = f"Importación completada: {exitosos} creados, {omitidos} omitidos, {len(errores)} errores"
            return {
                'tipo_entidad': tipo_entidad,
                'modo': modo,
                'total_filas': total_filas,
                'exitosos': exitosos,
                'omitidos': omitidos,
                'errores': len(errores),
                'validacion_solo': False,
                'detalles_errores': errores if errores else None,
                'mensaje': mensaje
            }

        except Exception as e:
            logger.error(f"Error en importación: {e}")
            raise ValidationError(f"Error en importación: {str(e)}")

    def _leer_y_validar_csv(self, archivo_csv, tipo_entidad: str) -> tuple:
        cuentas_validadas = []
        errores = []

        try:
            archivo_texto = TextIOWrapper(archivo_csv.file, encoding='utf-8-sig')
            csv_reader = csv.DictReader(archivo_texto)

            fieldnames_lower = [f.lower() for f in (csv_reader.fieldnames or [])]
            if 'código' not in fieldnames_lower and 'codigo' not in fieldnames_lower:
                raise ValidationError("El CSV debe tener la columna 'CÓDIGO'")
            if 'denominación' not in fieldnames_lower and 'denominacion' not in fieldnames_lower:
                raise ValidationError("El CSV debe tener la columna 'DENOMINACIÓN'")

            for idx, fila in enumerate(csv_reader, start=2):
                try:
                    cuenta_data = self._validar_fila(fila, idx, tipo_entidad)
                    cuenta_data['_fila_numero'] = idx
                    cuentas_validadas.append(cuenta_data)
                except ValidationError as e:
                    errores.append({
                        'fila': idx,
                        'codigo': fila.get('CÓDIGO', fila.get('codigo', 'N/A')),
                        'error': str(e)
                    })

        except Exception as e:
            raise ValidationError(f"Error procesando CSV: {str(e)}")

        return cuentas_validadas, errores

    def _validar_fila(self, fila: Dict[str, str], numero_fila: int, tipo_entidad: str) -> Dict[str, Any]:
        codigo = fila.get('CÓDIGO', fila.get('codigo', '')).strip()
        denominacion = fila.get('DENOMINACIÓN', fila.get('denominacion', '')).strip()

        if not codigo:
            raise ValidationError("Código contable es requerido")
        if not denominacion:
            raise ValidationError("Denominación es requerida")

        codigo_limpio = codigo.replace('.', '').strip()
        if not codigo_limpio:
            raise ValidationError(f"Código inválido: {codigo}")

        try:
            clase_contable = int(codigo_limpio[0])
        except (ValueError, IndexError):
            raise ValidationError(f"Código inválido: {codigo}")

        if clase_contable < 1 or clase_contable > 9:
            raise ValidationError(f"Clase contable debe estar entre 1 y 9")

        nivel = len(codigo_limpio)

        # Naturaleza según clase: 1,5,6,7,9=DEBITO / 2,3,4,8=CREDITO
        naturaleza = 'DEBITO' if clase_contable in [1, 5, 6, 7, 9] else 'CREDITO'

        return {
            'codigo': codigo,
            'denominacion': denominacion,
            'tipo_entidad': tipo_entidad,
            'clase_contable': clase_contable,
            'nivel': nivel,
            'naturaleza': naturaleza,
        }
