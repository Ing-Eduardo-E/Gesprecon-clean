"""
Caso de uso: Crear Solicitud de Modificación Presupuestal
Implementa la lógica de negocio para crear una nueva solicitud
Decreto 111/1996 y Decreto 115/1996 - Modificaciones Presupuestales
Soporta creación de rubros nuevos post-aprobación con saldo inicial cero
"""
from decimal import Decimal
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoModificacion, EstadoModificacion, TipoMovimiento
from apps.presupuestal.domain.value_objects.tipos_presupuestales import TipoCuenta, TipoPresupuesto
from apps.presupuestal.domain.validators.validacion_modificacion_service import ValidacionModificacionService
# from apps.presupuestal.application.decorators import requiere_presupuesto_aprobado


class CrearSolicitudModificacionUseCase:
    """
    Caso de uso: Crear Solicitud de Modificación Presupuestal
    
    Valida el equilibrio presupuestal según normativa colombiana:
    - Adiciones/Reducciones: Mismo monto en Ingresos y Gastos
    - Créditos/Contracréditos: Solo afectan Gastos
    
    Permite crear rubros nuevos durante modificaciones post-aprobación:
    - El rubro se crea con saldo inicial = 0
    - Se marca con creado_post_aprobacion = True
    - Solo permite movimientos de INCREMENTO
    """
    
    @staticmethod
    def _actualizar_presupuesto_rubros(detalles):
        """
        Actualiza el presupuesto_actual de los rubros afectados por la modificación.

        Delega en `modificaciones_rubro_service.aplicar_movimiento`, que
        encapsula:
        - El mapeo de TipoMovimiento (AUMENTO/CREDITO/DISMINUCION/CONTRACREDITO/
          APLAZAMIENTO/DESAPLAZAMIENTO) a la mutación correcta.
        - El recalculo de `disponible` con la invariante completa
          (presupuesto_actual - ejecutado - cdps_certificados).

        BUGFIX (bloque 10): la versión anterior calculaba
        `disponible = presupuesto_actual - ejecutado` (sin restar
        cdps_certificados), violando la invariante presupuestal.

        Args:
            detalles: Lista de DetalleModificacionPresupuestal ya creados.
        """
        from apps.presupuestal.domain.services import modificaciones_rubro_service

        for detalle in detalles:
            rubro = detalle.rubro
            muto = modificaciones_rubro_service.aplicar_movimiento(
                rubro,
                detalle.tipo_movimiento,
                detalle.monto,
                # En la fase de creación la disponibilidad se valida en
                # ValidacionModificacionService antes de llamar a este método,
                # así que aquí no relanzamos.
                validar_saldo_para_disminucion=False,
            )
            if muto:
                rubro.save(
                    update_fields=modificaciones_rubro_service.UPDATE_FIELDS_MODIFICACION,
                )
    
    @staticmethod
    def _crear_rubro_nuevo(empresa, vigencia_fiscal, detalle_data, usuario):
        """
        Crea un nuevo rubro post-aprobación con saldo inicial cero
        
        Args:
            empresa: Instancia de Empresa
            vigencia_fiscal: Instancia de VigenciaFiscal
            detalle_data: Dict con datos del rubro (codigo_rubro_nuevo, nombre_rubro_nuevo, etc.)
            usuario: Usuario que crea el rubro
            
        Returns:
            RubroPresupuestal: Rubro creado
            
        Raises:
            ValidationError: Si faltan datos o el código ya existe
        """
        codigo = detalle_data.get('codigo_rubro_nuevo')
        nombre = detalle_data.get('nombre_rubro_nuevo')
        nivel = detalle_data.get('nivel_rubro_nuevo')
        tipo_cuenta = detalle_data.get('tipo_cuenta_nuevo')
        presupuesto_afectado = detalle_data.get('presupuesto_afectado')
        
        # Validar que el código no exista
        if RubroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia=vigencia_fiscal.anio,
            codigo_completo=codigo
        ).exists():
            raise ValidationError(
                f'Ya existe un rubro con código {codigo} para la empresa {empresa.nombre} en la vigencia {vigencia_fiscal.anio}'
            )
        
        # Determinar tipo_presupuesto según presupuesto_afectado
        tipo_presupuesto = TipoPresupuesto.INGRESO if presupuesto_afectado == 'INGRESOS' else TipoPresupuesto.GASTO
        
        # Crear rubro con saldo inicial cero
        rubro = RubroPresupuestal.objects.create(
            empresa=empresa,
            vigencia=vigencia_fiscal.anio,
            codigo_completo=codigo,
            nivel=nivel,
            tipo=tipo_cuenta,
            nombre_cuenta=nombre,
            tipo_presupuesto=tipo_presupuesto,
            presupuesto_inicial=Decimal('0.00'),
            presupuesto_actual=Decimal('0.00'),
            ejecutado=Decimal('0.00'),
            disponible=Decimal('0.00'),
            presupuesto_aprobado=True,  # El presupuesto de la vigencia ya está aprobado
            creado_post_aprobacion=True,  # Marca que se creó después de aprobación
            activo=True,
            created_by=str(usuario)
        )
        
        return rubro
    
    @staticmethod
    # @requiere_presupuesto_aprobado(['INGRESO', 'GASTO'])  # Temporalmente comentado
    def execute(empresa, vigencia_fiscal, tipo_modificacion, justificacion, detalles, solicitado_por, tiene_documento=False, documento_acto=None, numero_acto=None, tipo_acto=None, fecha_acto=None):
        """
        Ejecuta la creación de una nueva solicitud
        
        Args:
            empresa: Instancia de Empresa
            vigencia_fiscal: Instancia de VigenciaFiscal
            tipo_modificacion: Valor de TipoModificacion (ADICION, REDUCCION, etc.)
            justificacion: Texto justificando la modificación
            detalles: Lista de diccionarios con {rubro, tipo_movimiento, presupuesto_afectado, monto, justificacion}
            solicitado_por: Usuario que solicita
            tiene_documento: Boolean indicando si se adjuntó PDF del acto administrativo
            documento_acto: Archivo PDF del acto administrativo (opcional)
            numero_acto: Número del acto administrativo (requerido si tiene_documento=True)
            tipo_acto: Tipo de acto administrativo (requerido si tiene_documento=True)
            fecha_acto: Fecha del acto administrativo (formato YYYY-MM-DD, requerido si tiene_documento=True)
            
        Returns:
            SolicitudModificacionPresupuestal: Solicitud creada
            
        Raises:
            ValidationError: Si los datos son inválidos
        """
        # Validar tipo de modificación
        if tipo_modificacion not in [choice[0] for choice in TipoModificacion.choices]:
            raise ValidationError(f'Tipo de modificación inválido: {tipo_modificacion}')
        
        # Validar justificación
        if not justificacion or len(justificacion.strip()) < 10:
            raise ValidationError('La justificación debe tener al menos 10 caracteres')
        
        # Validar detalles
        if not detalles or len(detalles) == 0:
            raise ValidationError('Se debe especificar al menos un detalle de modificación')
        
        # Calcular montos por presupuesto y validar disponibilidad (CDP)
        # IMPORTANTE: Para balance fiscal, solo contar ADICIONES/REDUCCIONES
        # Los CRÉDITOS/CONTRACRÉDITOS son traslados internos que no afectan el balance
        monto_ingresos = Decimal('0.00')
        monto_gastos = Decimal('0.00')
        monto_ingresos_adiciones_reducciones = Decimal('0.00')
        monto_gastos_adiciones_reducciones = Decimal('0.00')
        
        for detalle in detalles:
            monto = Decimal(str(detalle['monto']))
            if monto <= 0:
                raise ValidationError('Todos los montos deben ser mayores a cero')
            
            # Validar disponibilidad para DISMINUCIONES y CONTRACREDITOS
            # (Paso 3 del procedimiento: Verificación de disponibilidad presupuestal)
            tipo_mov = detalle.get('tipo_movimiento')
            if tipo_mov in [TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO]:
                # Solo validar si es rubro existente (no nuevo)
                if 'rubro' in detalle and detalle['rubro']:
                    try:
                        rubro = RubroPresupuestal.objects.get(id=detalle['rubro'])
                        
                        # ✅ CORRECCIÓN: Para CONTRACRÉDITOS validar contra presupuesto_actual, no disponible
                        # Los traslados afectan el presupuesto modificado, no el disponible (que descuenta ejecutado)
                        if tipo_mov == TipoMovimiento.CONTRACREDITO:
                            # Para traslados: validar que no exceda el presupuesto actual
                            if rubro.presupuesto_actual < monto:
                                raise ValidationError(
                                    f'El rubro {rubro.codigo_completo} - {rubro.nombre_cuenta} no tiene presupuesto suficiente para el traslado. '
                                    f'Presupuesto Actual: ${rubro.presupuesto_actual:,.2f}, Contracrédito solicitado: ${monto:,.2f}.'
                                )
                        else:
                            # Para DISMINUCIONES: validar contra disponible (requiere CDP)
                            if rubro.disponible < monto:
                                raise ValidationError(
                                    f'El rubro {rubro.codigo_completo} - {rubro.nombre_cuenta} no tiene saldo disponible suficiente. '
                                    f'Disponible: ${rubro.disponible:,.2f}, Solicitado: ${monto:,.2f}. '
                                    f'Se requiere Certificado de Disponibilidad Presupuestal (CDP) válido.'
                                )
                    except RubroPresupuestal.DoesNotExist:
                        raise ValidationError(f'El rubro con ID {detalle["rubro"]} no existe')
            
            # Normalizar presupuesto_afectado (aceptar singular y plural)
            presupuesto_afectado = detalle['presupuesto_afectado'].upper()
            
            # Sumar todos los montos (para totales generales)
            if presupuesto_afectado in ['INGRESO', 'INGRESOS']:
                monto_ingresos += monto
            elif presupuesto_afectado in ['GASTO', 'GASTOS']:
                monto_gastos += monto
            
            # Sumar SOLO adiciones/reducciones para validación de equilibrio fiscal
            # Los créditos/contracréditos son traslados internos que se cancelan entre sí
            if tipo_mov in [TipoMovimiento.AUMENTO, TipoMovimiento.DISMINUCION]:
                if presupuesto_afectado in ['INGRESO', 'INGRESOS']:
                    monto_ingresos_adiciones_reducciones += monto
                elif presupuesto_afectado in ['GASTO', 'GASTOS']:
                    monto_gastos_adiciones_reducciones += monto
        
        # Validar equilibrio según tipo de modificación
        if tipo_modificacion in [TipoModificacion.ADICION, TipoModificacion.REDUCCION]:
            # Para adiciones/reducciones, validar SOLO los montos de adiciones/reducciones
            # (excluir créditos/contracréditos que son traslados internos)
            if monto_ingresos_adiciones_reducciones != monto_gastos_adiciones_reducciones:
                raise ValidationError(
                    f'Para {tipo_modificacion}, los montos de ingresos (${monto_ingresos_adiciones_reducciones:,.2f}) '
                    f'y gastos (${monto_gastos_adiciones_reducciones:,.2f}) deben ser iguales (principio de equilibrio fiscal). '
                    f'Los créditos y contracréditos son traslados internos y no afectan este balance.'
                )
        
        elif tipo_modificacion in [TipoModificacion.CREDITO, TipoModificacion.CONTRACREDITO]:
            if monto_ingresos > 0:
                raise ValidationError(
                    f'Para {tipo_modificacion}, solo deben afectarse rubros de gastos'
                )
            if monto_gastos == 0:
                raise ValidationError(
                    f'Para {tipo_modificacion}, debe haber al menos un rubro de gastos afectado'
                )
            
            # Validar que traslados solo se hagan entre cuentas del mismo tipo
            # (Inversión con Inversión, Funcionamiento con Funcionamiento)
            ValidacionModificacionService.validar_traslado_mismo_tipo_cuenta(detalles)
            
            # Validar equilibrio de créditos y contracréditos
            ValidacionModificacionService.validar_equilibrio_traslados(detalles)
        
        elif tipo_modificacion in [TipoModificacion.APLAZAMIENTO, TipoModificacion.DESAPLAZAMIENTO]:
            # Validación para aplazamientos/desaplazamientos
            if monto_ingresos > 0:
                raise ValidationError(
                    f'Para {tipo_modificacion}, solo deben afectarse rubros de gastos (no ingresos)'
                )
            if monto_gastos == 0:
                raise ValidationError(
                    f'Para {tipo_modificacion}, debe haber al menos un rubro de gastos afectado'
                )
        
        # Crear solicitud con transacción
        with transaction.atomic():
            # Extraer año de la vigencia fiscal
            vigencia_anio = vigencia_fiscal.anio
            
            # Generar número de solicitud basado en el máximo existente
            # Usa MAX en lugar de COUNT para evitar colisiones tras eliminaciones
            from django.db.models import Max
            ultimo = SolicitudModificacionPresupuestal.objects.filter(
                empresa=empresa,
                vigencia_fiscal=vigencia_anio
            ).aggregate(max_num=Max('numero_solicitud'))
            
            if ultimo['max_num']:
                try:
                    ultimo_numero = int(ultimo['max_num'].split('-')[-1])
                except (ValueError, IndexError):
                    ultimo_numero = 0
            else:
                ultimo_numero = 0
            numero_solicitud = f'MOD-{vigencia_anio}-{ultimo_numero + 1:04d}'
            
            # Determinar estado según si tiene documento adjunto
            # Si tiene PDF → EJECUTADO (se aplica inmediatamente)
            # Si NO tiene PDF → BORRADOR (no se puede guardar desde frontend)
            estado_inicial = EstadoModificacion.EJECUTADO if tiene_documento else EstadoModificacion.ELABORACION
            
            # Si tiene documento, crear ActoAdministrativo
            acto_administrativo = None
            if tiene_documento:
                from apps.presupuestal.infrastructure.models.acto_administrativo_model import ActoAdministrativo
                from datetime import date, datetime
                
                # Validar datos del acto
                if not numero_acto:
                    raise ValidationError('Se requiere número_acto cuando se adjunta documento')
                if not tipo_acto:
                    raise ValidationError('Se requiere tipo_acto cuando se adjunta documento')
                if not fecha_acto:
                    raise ValidationError('Se requiere fecha_acto cuando se adjunta documento')
                
                # Parsear fecha del acto (viene como string 'YYYY-MM-DD' desde el frontend)
                # IMPORTANTE: Maneja correctamente fechas sin conversión de timezone para evitar 
                # que se guarde un día anterior (problema común cuando servidor está en UTC)
                if isinstance(fecha_acto, str):
                    try:
                        # Parsear string a datetime y luego extraer solo año/mes/día
                        # Esto evita problemas de timezone
                        parsed_datetime = datetime.strptime(fecha_acto, '%Y-%m-%d')
                        fecha_generacion = date(parsed_datetime.year, parsed_datetime.month, parsed_datetime.day)
                    except ValueError:
                        raise ValidationError(f'Formato de fecha inválido: {fecha_acto}. Use YYYY-MM-DD')
                elif isinstance(fecha_acto, datetime):
                    # Si es datetime, extraer solo año/mes/día SIN conversión de timezone
                    fecha_generacion = date(fecha_acto.year, fecha_acto.month, fecha_acto.day)
                elif isinstance(fecha_acto, date):
                    # Si ya es date, usarlo directamente
                    fecha_generacion = fecha_acto
                else:
                    raise ValidationError(f'Tipo de fecha inválido: {type(fecha_acto)}')
                
                # Crear acto administrativo con la fecha del formulario
                acto_administrativo = ActoAdministrativo.objects.create(
                    empresa=empresa,
                    numero_acto=numero_acto,
                    tipo_acto=tipo_acto,
                    descripcion=justificacion,
                    fecha_generacion=fecha_generacion,
                    generado_por=solicitado_por,
                    archivo_adjunto=documento_acto
                )
            
            # Crear solicitud
            solicitud = SolicitudModificacionPresupuestal.objects.create(
                empresa=empresa,
                vigencia_fiscal=vigencia_anio,
                numero_solicitud=numero_solicitud,
                tipo_modificacion=tipo_modificacion,
                estado=estado_inicial,
                justificacion=justificacion,
                monto_total_ingresos=monto_ingresos,
                monto_total_gastos=monto_gastos,
                solicitado_por=solicitado_por,
                acto_administrativo=acto_administrativo
            )
            
            # Crear detalles (crear rubros si es necesario)
            detalles_creados = []
            for detalle_data in detalles:
                # Determinar si se usa rubro existente o se crea uno nuevo
                if 'rubro' in detalle_data and detalle_data['rubro']:
                    # Usar rubro existente
                    rubro_id = detalle_data['rubro']
                elif 'codigo_rubro_nuevo' in detalle_data and detalle_data['codigo_rubro_nuevo']:
                    # Crear rubro nuevo
                    rubro_nuevo = CrearSolicitudModificacionUseCase._crear_rubro_nuevo(
                        empresa=empresa,
                        vigencia_fiscal=vigencia_fiscal,
                        detalle_data=detalle_data,
                        usuario=solicitado_por
                    )
                    rubro_id = rubro_nuevo.id
                    # Actualizar empresa en detalle_data para el modelo
                    detalle_data['empresa'] = empresa
                else:
                    raise ValidationError('Cada detalle debe tener rubro o codigo_rubro_nuevo')
                
                # Crear detalle
                detalle = DetalleModificacionPresupuestal.objects.create(
                    empresa=empresa,
                    solicitud=solicitud,
                    rubro_id=rubro_id,
                    tipo_movimiento=detalle_data['tipo_movimiento'],
                    presupuesto_afectado=detalle_data['presupuesto_afectado'],
                    monto=Decimal(str(detalle_data['monto'])),
                    saldo_anterior=Decimal(str(detalle_data.get('saldo_anterior', 0))),
                    saldo_posterior=Decimal(str(detalle_data.get('saldo_posterior', 0))),
                    justificacion=detalle_data.get('justificacion', '')
                )
                detalles_creados.append(detalle)
            
            # Si tiene documento PDF adjunto, actualizar inmediatamente los rubros
            if tiene_documento:
                CrearSolicitudModificacionUseCase._actualizar_presupuesto_rubros(detalles_creados)
            
            return solicitud
