"""
Use Case: Importar Catálogos Maestros de forma masiva desde CSV
"""
import csv
import logging
from typing import Dict, List, Any
from io import TextIOWrapper
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)

logger = logging.getLogger(__name__)


class ImportarCatalogosMasivoUseCase:
    """
    Use Case para importar catálogos presupuestales maestros desde archivo CSV

    Modos disponibles:
    - AGREGAR_NUEVOS: Compara códigos e importa solo los que NO existen (recomendado)
    - AGREGAR: Actualiza rubros existentes y agrega los nuevos
    
    IMPORTANTE: 
    - Ya NO existe el modo "REEMPLAZAR"
    - Si el superadmin desea "empezar de cero", debe:
      1. Eliminar todos los rubros existentes del catálogo
      2. Importar la nueva plantilla (los IDs comenzarán desde 1)

    Formato CSV esperado:
    codigo_completo,nombre_cuenta,nivel,tipo
    1,INGRESOS,1,A
    1.1,INGRESOS CORRIENTES,2,A
    1.1.1,INGRESOS TRIBUTARIOS,3,C
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(
        self,
        tipo_catalogo: str,
        archivo_csv,
        modo: str = 'AGREGAR',
        validar_solo: bool = False
    ) -> Dict[str, Any]:
        """
        Ejecutar importación masiva

        Args:
            tipo_catalogo: Tipo de catálogo a importar
            archivo_csv: Archivo CSV con datos
            modo: REEMPLAZAR o AGREGAR
            validar_solo: Si True, solo valida sin guardar

        Returns:
            Dict con resultados de la importación
        """
        logger.info(f"Iniciando importación de {tipo_catalogo} en modo {modo}")

        # Obtener modelo correspondiente
        model = self.MODEL_MAP.get(tipo_catalogo)
        if not model:
            raise ValidationError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Leer y validar CSV
        rubros_validados, errores = self._leer_y_validar_csv(archivo_csv, model)

        total_filas = len(rubros_validados) + len(errores)
        exitosos = 0
        omitidos = 0

        # Si solo es validación, retornar resultados
        if validar_solo:
            mensaje = f"Validación completada: {len(rubros_validados)} filas válidas, {len(errores)} con errores"
            return {
                'tipo_catalogo': tipo_catalogo,
                'modo': modo,
                'total_filas': total_filas,
                'exitosos': len(rubros_validados),
                'omitidos': 0,
                'errores': len(errores),
                'validacion_solo': True,
                'detalles_errores': errores,
                'mensaje': mensaje
            }

        # Guardar datos
        try:
            with transaction.atomic():
                # Modo AGREGAR_NUEVOS: Obtener códigos existentes para comparación
                codigos_existentes = set()
                if modo == 'AGREGAR_NUEVOS':
                    codigos_existentes = set(
                        model.objects.values_list('codigo_completo', flat=True)
                    )
                    logger.info(f"Códigos existentes en BD: {len(codigos_existentes)}")

                # Crear o actualizar rubros
                for rubro_data in rubros_validados:
                    codigo = rubro_data.get('codigo_completo', 'N/A')
                    fila_numero = rubro_data.pop('_fila_numero', 'N/A')  # Extraer y eliminar
                    
                    try:
                        # Modo AGREGAR_NUEVOS: Saltar si ya existe
                        if modo == 'AGREGAR_NUEVOS' and codigo in codigos_existentes:
                            omitidos += 1
                            logger.debug(f"Código {codigo} ya existe, omitido")
                            continue

                        # Verificar si existe
                        rubro_existente = model.objects.filter(codigo_completo=codigo).first()

                        if rubro_existente:
                            # Actualizar existente (solo en modo AGREGAR)
                            rubro_existente.nombre_cuenta = rubro_data['nombre_cuenta']
                            rubro_existente.nivel = rubro_data['nivel']
                            rubro_existente.tipo = rubro_data['tipo']
                            rubro_existente.save()
                            omitidos += 1
                        else:
                            # Crear nuevo (rubro_data ya no tiene _fila_numero)
                            model.objects.create(**rubro_data)
                            exitosos += 1

                    except Exception as e:
                        logger.error(f"Error guardando rubro {codigo}: {e}")
                        errores.append({
                            'fila': fila_numero,
                            'codigo': codigo,
                            'error': str(e)
                        })

            mensaje = f"Importación completada: {exitosos} creados, {omitidos} actualizados, {len(errores)} errores"
            logger.info(mensaje)

            return {
                'tipo_catalogo': tipo_catalogo,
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
            logger.error(f"Error en importación masiva: {e}")
            raise ValidationError(f"Error en importación: {str(e)}")

    def _leer_y_validar_csv(self, archivo_csv, model) -> tuple:
        """
        Leer archivo CSV y validar cada fila

        Returns:
            Tuple (rubros_validados: List[Dict], errores: List[Dict])
        """
        rubros_validados = []
        errores = []

        try:
            # Decodificar archivo
            archivo_texto = TextIOWrapper(archivo_csv.file, encoding='utf-8-sig')
            csv_reader = csv.DictReader(archivo_texto)

            # Validar columnas requeridas
            columnas_requeridas = {'codigo_completo', 'nombre_cuenta', 'nivel', 'tipo'}
            if not columnas_requeridas.issubset(set(csv_reader.fieldnames or [])):
                raise ValidationError(
                    f"El CSV debe tener las columnas: {', '.join(columnas_requeridas)}"
                )

            # Procesar cada fila
            for idx, fila in enumerate(csv_reader, start=2):  # Start=2 por header en fila 1
                try:
                    rubro_data = self._validar_fila(fila, idx)
                    rubro_data['_fila_numero'] = idx
                    rubros_validados.append(rubro_data)
                except ValidationError as e:
                    errores.append({
                        'fila': idx,
                        'codigo': fila.get('codigo_completo', 'N/A'),
                        'error': str(e)
                    })

        except Exception as e:
            logger.error(f"Error leyendo CSV: {e}")
            raise ValidationError(f"Error procesando archivo CSV: {str(e)}")

        return rubros_validados, errores

    def _validar_fila(self, fila: Dict[str, str], numero_fila: int) -> Dict[str, Any]:
        """
        Validar una fila individual del CSV

        Returns:
            Dict con datos validados y transformados
        """
        # Extraer y limpiar datos
        codigo = fila.get('codigo_completo', '').strip()
        nombre = fila.get('nombre_cuenta', '').strip()
        nivel_str = fila.get('nivel', '').strip()
        tipo = fila.get('tipo', '').strip().upper()

        # Validaciones
        if not codigo:
            raise ValidationError("Código presupuestal es requerido")

        if not nombre:
            raise ValidationError("Nombre de cuenta es requerido")

        if not nivel_str:
            raise ValidationError("Nivel es requerido")

        try:
            nivel = int(nivel_str)
        except ValueError:
            raise ValidationError(f"Nivel debe ser un número entero, recibido: {nivel_str}")

        if nivel < 1 or nivel > 10:
            raise ValidationError(f"Nivel debe estar entre 1 y 10, recibido: {nivel}")

        if tipo not in ['A', 'C']:
            raise ValidationError(f"Tipo debe ser 'A' o 'C', recibido: {tipo}")

        # Validar estructura básica del código
        partes_codigo = codigo.split('.')
        
        # Validar que cada parte sea numérica (solo validación de formato)
        for parte in partes_codigo:
            if not parte.isdigit():
                raise ValidationError(f"Código inválido: {codigo} (todas las partes deben ser números)")

        # NOTA: No validamos que nivel == len(partes_codigo) porque en CCPET
        # el nivel es una numeración lógica que puede no coincidir con el número de segmentos

        return {
            'codigo_completo': codigo,
            'nombre_cuenta': nombre,
            'nivel': nivel,
            'tipo': tipo,
        }

