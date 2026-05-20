"""
Use Case para importación de rubros presupuestales desde CSV
Soporta creación masiva con validación y generación de padres auxiliares
"""
import csv
import io
import logging
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Any, Optional
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.comun.models.empresa import Empresa, TipoEmpresa
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.catalogos_presupuestales import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)
from apps.presupuestal.domain.value_objects.tipos_presupuestales import (
    TipoPresupuesto,
    TipoCuenta
)

logger = logging.getLogger(__name__)


class ImportarRubrosCSVUseCase:
    """
    Use Case para importar rubros presupuestales desde archivo CSV

    Formato esperado del CSV:
    codigo,nombre,valor,contabilidad_1,contabilidad_2,contraloria,centro_costos,descripcion
    1.1.01.001,"Impuesto Predial",50000000,130101,410101,1-01,ADM,"Ingresos por impuesto predial"
    
    Campos:
    - codigo: Código presupuestal (requerido)
    - nombre: Nombre del rubro (opcional, se auto-genera si está vacío)
    - valor: Presupuesto inicial (requerido)
    - contabilidad_1: Código contable 1 (opcional)
    - contabilidad_2: Código contable 2 (opcional)
    - contraloria: Código de contraloría (opcional)
    - centro_costos: Centro de costos (opcional, solo EICE)
    - descripcion: Descripción del rubro (opcional)
    """

    def __init__(self):
        self.estadisticas = {
            'filas_procesadas': 0,
            'rubros_creados': 0,
            'rubros_actualizados': 0,
            'rubros_omitidos': 0,
            'padres_creados': 0,
            'errores': []
        }

    def _buscar_nombre_en_catalogo(
        self,
        empresa: Empresa,
        codigo: str,
        tipo_presupuesto: str
    ) -> Optional[str]:
        """
        Busca el nombre de un código presupuestal en el catálogo correspondiente
        
        Args:
            empresa: Empresa para determinar el tipo de catálogo (CCPET o EICE)
            codigo: Código presupuestal a buscar
            tipo_presupuesto: 'INGRESO' o 'GASTO'
        
        Returns:
            Nombre de la cuenta si se encuentra, None si no existe
        """
        try:
            # Determinar tipo de entidad (CCPET para PUBLICA, EICE para otros)
            tipo_entidad = 'CCPET' if empresa.tipo == TipoEmpresa.PUBLICA else 'EICE'
            
            # Seleccionar el modelo de catálogo correspondiente
            if tipo_entidad == 'CCPET' and tipo_presupuesto == TipoPresupuesto.INGRESO:
                catalogo = CatalogoCCPETIngresos.objects.filter(codigo_completo=codigo).first()
            elif tipo_entidad == 'CCPET' and tipo_presupuesto == TipoPresupuesto.GASTO:
                catalogo = CatalogoCCPETGastos.objects.filter(codigo_completo=codigo).first()
            elif tipo_entidad == 'EICE' and tipo_presupuesto == TipoPresupuesto.INGRESO:
                catalogo = CatalogoEICEIngresos.objects.filter(codigo_completo=codigo).first()
            elif tipo_entidad == 'EICE' and tipo_presupuesto == TipoPresupuesto.GASTO:
                catalogo = CatalogoEICEGastos.objects.filter(codigo_completo=codigo).first()
            else:
                return None
            
            if catalogo:
                logger.debug(f"Nombre encontrado en catálogo para {codigo}: {catalogo.nombre_cuenta}")
                return catalogo.nombre_cuenta
            
            logger.debug(f"No se encontró el código {codigo} en catálogo {tipo_entidad} {tipo_presupuesto}")
            return None
            
        except Exception as e:
            logger.warning(f"Error al buscar en catálogo para código {codigo}: {str(e)}")
            return None

    def execute(
        self,
        archivo_contenido: str,
        empresa: Empresa,
        vigencia: int,
        tipo_presupuesto: str,
        modo: str = 'solo_nuevos',  # solo_nuevos, actualizar, reemplazar
        limpiar_existentes: bool = False,
        created_by: str = 'Sistema'
    ) -> Dict[str, Any]:
        """
        Ejecutar importación de CSV

        Args:
            archivo_contenido: Contenido del CSV decodificado
            empresa: Empresa para la cual se importan los rubros
            vigencia: Año fiscal
            tipo_presupuesto: 'INGRESO' o 'GASTO'
            modo: Modo de importación
            limpiar_existentes: Si True, elimina rubros existentes antes de importar
            created_by: Usuario que realiza la importación

        Returns:
            Diccionario con estadísticas de importación
        """
        try:
            # Almacenar created_by para uso en _procesar_fila
            self.created_by = created_by
            
            # Validar tipo de presupuesto
            if tipo_presupuesto not in [TipoPresupuesto.INGRESO, TipoPresupuesto.GASTO]:
                raise ValidationError(f"Tipo de presupuesto inválido: {tipo_presupuesto}")

            # Eliminar BOM (Byte Order Mark) si existe
            # Esto soluciona problemas con archivos CSV guardados con UTF-8-BOM
            if archivo_contenido.startswith('\ufeff'):
                archivo_contenido = archivo_contenido[1:]
            
            # Parsear CSV
            csv_reader = csv.DictReader(io.StringIO(archivo_contenido))

            # Validar columnas requeridas
            columnas_requeridas = ['codigo', 'valor']
            columnas_csv = csv_reader.fieldnames or []
            columnas_faltantes = [col for col in columnas_requeridas if col not in columnas_csv]

            if columnas_faltantes:
                columnas_encontradas = ', '.join(columnas_csv) if columnas_csv else 'ninguna'
                raise ValidationError(
                    f"Columnas faltantes en CSV: {', '.join(columnas_faltantes)}. "
                    f"Columnas encontradas: {columnas_encontradas}. "
                    f"El archivo CSV debe tener al menos las columnas: codigo, valor"
                )

            # Pre-procesar: obtener todos los códigos del CSV para determinar tipos
            self.codigos_csv = set()
            csv_reader_temp = csv.DictReader(io.StringIO(archivo_contenido))
            for fila in csv_reader_temp:
                codigo = (fila.get('codigo') or '').strip()
                if codigo:
                    self.codigos_csv.add(codigo)
            
            # Reiniciar el reader para el procesamiento real
            csv_reader = csv.DictReader(io.StringIO(archivo_contenido))

            # Limpiar rubros existentes si se solicita
            if limpiar_existentes:
                RubroPresupuestal.objects.filter(
                    empresa=empresa,
                    vigencia=vigencia,
                    tipo_presupuesto=tipo_presupuesto
                ).delete()

            # Procesar filas en transacción atómica
            with transaction.atomic():
                for numero_fila, fila in enumerate(csv_reader, start=2):
                    try:
                        self._procesar_fila(
                            fila=fila,
                            numero_fila=numero_fila,
                            empresa=empresa,
                            vigencia=vigencia,
                            tipo_presupuesto=tipo_presupuesto,
                            modo=modo
                        )
                    except Exception as e:
                        error_msg = f"Fila {numero_fila}: {str(e)}"
                        self.estadisticas['errores'].append(error_msg)
                        logger.warning(error_msg)
                        continue

            return {
                'success': True,
                'estadisticas': self.estadisticas,
                'tipo_presupuesto': tipo_presupuesto,
                'vigencia': vigencia
            }

        except Exception as e:
            logger.error(f"Error en importación CSV: {str(e)}", exc_info=True)
            raise

    def _procesar_fila(
        self,
        fila: Dict[str, str],
        numero_fila: int,
        empresa: Empresa,
        vigencia: int,
        tipo_presupuesto: str,
        modo: str
    ) -> None:
        """Procesar una fila individual del CSV"""
        self.estadisticas['filas_procesadas'] += 1

        # Extraer y limpiar datos
        codigo = (fila.get('codigo') or '').strip()
        nombre = (fila.get('nombre') or '').strip()
        valor_raw = (fila.get('valor') or '0').strip()
        centro_costos = (fila.get('centro_costos') or '').strip()
        centro_costos = '' if centro_costos == '-' else centro_costos
        descripcion = (fila.get('descripcion') or '').strip()
        
        # NUEVOS CAMPOS CONTABLES
        # Normalizar: convertir '-' a string vacío para indicar campo no especificado
        contabilidad_1 = (fila.get('contabilidad_1') or '').strip()
        contabilidad_1 = '' if contabilidad_1 == '-' else contabilidad_1
        
        contabilidad_2 = (fila.get('contabilidad_2') or '').strip()
        contabilidad_2 = '' if contabilidad_2 == '-' else contabilidad_2
        
        contraloria = (fila.get('contraloria') or '').strip()
        contraloria = '' if contraloria == '-' else contraloria

        # Validar código
        if not codigo:
            raise ValidationError("Código es requerido")

        # Validar coherencia con tipo de presupuesto
        if tipo_presupuesto == TipoPresupuesto.INGRESO and not codigo.startswith('1'):
            raise ValidationError(f"Código {codigo} debe empezar con 1 para INGRESOS")
        elif tipo_presupuesto == TipoPresupuesto.GASTO and not codigo.startswith('2'):
            raise ValidationError(f"Código {codigo} debe empezar con 2 para GASTOS")

        # Convertir valor
        try:
            valor = Decimal(valor_raw.replace(',', '')) if valor_raw else Decimal('0')
        except (ValueError, InvalidOperation):
            raise ValidationError(f"Valor '{valor_raw}' no es un número válido")

        # Determinar nivel
        nivel = len(codigo.split('.'))

        # Nombre: usar del CSV o buscar en catálogo
        if not nombre:
            nombre = self._buscar_nombre_en_catalogo(
                empresa=empresa,
                codigo=codigo,
                tipo_presupuesto=tipo_presupuesto
            )
            if not nombre:
                nombre = f"Rubro {codigo}"
                logger.debug(f"Usando nombre genérico para {codigo}")

        # Crear estructura padre si no existe
        self._crear_padres_auxiliares(codigo, empresa, vigencia, tipo_presupuesto)

        # Verificar si el rubro ya existe
        rubro_existente = RubroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            codigo_completo=codigo,
            tipo_presupuesto=tipo_presupuesto
        ).first()

        if rubro_existente and modo == 'solo_nuevos':
            self.estadisticas['rubros_omitidos'] += 1
            return

        if rubro_existente and modo in ['actualizar', 'reemplazar']:
            # Actualizar rubro existente
            rubro_existente.nombre_cuenta = nombre
            rubro_existente.presupuesto_inicial = valor
            rubro_existente.presupuesto_actual = valor
            rubro_existente.disponible = valor
            if descripcion:
                rubro_existente.definicion = descripcion
            if centro_costos:
                rubro_existente.centro_costos = centro_costos
            
            # Actualizar campos contables si se proporcionan
            if contabilidad_1:
                rubro_existente.contabilidad_1 = contabilidad_1
            if contabilidad_2:
                rubro_existente.contabilidad_2 = contabilidad_2
            if contraloria:
                rubro_existente.contraloria = contraloria

            rubro_existente.save()
            self.estadisticas['rubros_actualizados'] += 1
        else:
            # Crear nuevo rubro con campos contables
            # Calcular CUIPO (código sin puntos)
            cuipo = codigo.replace('.', '')
            
            # Determinar tipo de cuenta:
            # - Tipo C (CUENTA_FINAL): Si tiene valor > 0 Y no tiene hijos en self.codigos_csv
            # - Tipo A (AUXILIAR): Si tiene valor = 0 o es un rubro padre que tendrá hijos
            tiene_hijos_en_csv = any(
                cod.startswith(codigo + '.') for cod in self.codigos_csv
            )
            tipo_cuenta = TipoCuenta.AUXILIAR if tiene_hijos_en_csv else (
                TipoCuenta.CUENTA_FINAL if valor > 0 else TipoCuenta.AUXILIAR
            )
            
            # Obtener usuario desde el contexto (si está disponible)
            from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal as RubroModel
            
            RubroModel.objects.create(
                empresa=empresa,
                vigencia=vigencia,
                codigo_completo=codigo,
                nombre_cuenta=nombre,
                definicion=descripcion or f"Importado desde CSV",
                tipo=tipo_cuenta,
                nivel=nivel,
                tipo_presupuesto=tipo_presupuesto,
                centro_costos=centro_costos if centro_costos else None,
                presupuesto_inicial=valor,
                presupuesto_actual=valor,
                ejecutado=Decimal('0'),
                disponible=valor,
                cuipo=cuipo,
                contabilidad_1=contabilidad_1 if contabilidad_1 else None,
                contabilidad_2=contabilidad_2 if contabilidad_2 else None,
                contraloria=contraloria if contraloria else None,
                creado_post_aprobacion=False,  # Importación inicial es pre-aprobación
                presupuesto_aprobado=False,  # Se aprobará después
                created_by=self.created_by  # Usuario que importa
            )
            self.estadisticas['rubros_creados'] += 1

    def _crear_padres_auxiliares(
        self,
        codigo: str,
        empresa: Empresa,
        vigencia: int,
        tipo_presupuesto: str
    ) -> None:
        """
        Crear rubros padres auxiliares si no existen
        Ejemplo: Para 1.1.01.001 crea 1, 1.1, 1.1.01
        """
        partes_codigo = codigo.split('.')

        if len(partes_codigo) <= 1:
            return  # No hay padres para códigos de nivel 1

        for i in range(1, len(partes_codigo)):
            codigo_padre = '.'.join(partes_codigo[:i])

            # Verificar si el padre ya existe
            padre_existente = RubroPresupuestal.objects.filter(
                empresa=empresa,
                vigencia=vigencia,
                codigo_completo=codigo_padre,
                tipo_presupuesto=tipo_presupuesto
            ).first()

            if not padre_existente:
                # Buscar nombre real en catálogo
                nombre_padre = self._buscar_nombre_en_catalogo(
                    empresa=empresa,
                    codigo=codigo_padre,
                    tipo_presupuesto=tipo_presupuesto
                )
                
                # Si no se encuentra en catálogo, usar nombre descriptivo
                if not nombre_padre:
                    nombre_padre = f"Cuenta {codigo_padre}"
                    logger.debug(f"Usando nombre genérico para padre {codigo_padre}")

                RubroPresupuestal.objects.create(
                    empresa=empresa,
                    vigencia=vigencia,
                    codigo_completo=codigo_padre,
                    nombre_cuenta=nombre_padre,
                    definicion=f"Rubro padre generado automáticamente",
                    tipo=TipoCuenta.AUXILIAR,  # Los padres son auxiliares
                    nivel=i,
                    tipo_presupuesto=tipo_presupuesto,
                    presupuesto_inicial=Decimal('0'),
                    presupuesto_actual=Decimal('0'),
                    ejecutado=Decimal('0'),
                    disponible=Decimal('0'),
                    creado_post_aprobacion=False,
                    presupuesto_aprobado=False,
                    created_by=self.created_by  # Usuario que importa
                )
                self.estadisticas['padres_creados'] += 1
                logger.debug(f"Creado padre auxiliar: {codigo_padre} - {nombre_padre}")
