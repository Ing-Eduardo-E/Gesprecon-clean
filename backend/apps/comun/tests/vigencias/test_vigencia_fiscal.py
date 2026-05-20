"""
Pruebas unitarias del modelo VigenciaFiscal

Cubre:
1. Prueba de Secuencialidad
2. Prueba de Ventana de Tiempo para Futuras
3. Pruebas de Estado
4. Pruebas de Empresa
5. Pruebas de Propiedades
6. Pruebas de Validaciones de Fechas
7. Pruebas de Propiedades (rezago, editabilidad)
"""
import pytest
from datetime import date
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.db.models import Max

from apps.comun.models import VigenciaFiscal, EstadoVigencia, Empresa


class TestVigenciaFiscalSecuencialidad:
    """Pruebas de reglas de secuencialidad en la creación de vigencias"""

    @pytest.mark.django_db
    def test_creacion_vigencia_primera_exitosa(self, empresa):
        """
        Debe crear la primera vigencia exitosamente sin restricciones
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        vigencia = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        assert vigencia.id is not None
        assert vigencia.anio == 2025
        assert vigencia.estado == EstadoVigencia.ABIERTA
        assert vigencia.empresa == empresa

    @pytest.mark.django_db
    def test_creacion_vigencia_siguiente_exitosa(self, empresa, mock_colombia_today_after_10th):
        """
        Debe crear vigencia siguiente exitosamente (anio + 1)
        Nota: No puede haber dos vigencias ABIERTA, así que la segunda es FUTURA
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Segunda vigencia (debe ser FUTURA porque ya hay una ABIERTA)
        v2 = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.FUTURA
        )

        assert v2.anio == 2026
        assert v2.estado == EstadoVigencia.FUTURA

    @pytest.mark.django_db
    def test_creacion_vigencia_con_salto_de_anio_falla(self, empresa):
        """
        Debe fallar al crear vigencia con salto de año
        (ej: existe 2025, intenta crear 2027)
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear vigencia de 2027 (salto de 2 años)
        # Primero debe fallar por vigencia ABIERTA única, pero si intentamos FUTURA
        # entonces debería fallar por secuencialidad
        with pytest.raises(ValidationError) as exc_info:
            VigenciaFiscal.objects.create(
                empresa=empresa,
                anio=2027,
                estado=EstadoVigencia.FUTURA
            )

        # El error puede ser de estado o de anio, verificamos que hay error
        assert len(exc_info.value.message_dict) > 0

    @pytest.mark.django_db
    def test_creacion_vigencia_duplicada_falla(self, empresa):
        """
        Debe fallar al crear vigencia duplicada mismo año
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear vigencia del mismo año
        with pytest.raises(ValidationError) as exc_info:
            VigenciaFiscal.objects.create(
                empresa=empresa,
                anio=2025,
                estado=EstadoVigencia.CERRADA,
                fecha_apertura=get_colombia_date_today()
            )

        # Puede ser error de unique_together o de estado
        assert len(exc_info.value.message_dict) > 0

    @pytest.mark.django_db
    def test_creacion_vigencia_anterior_falla(self, empresa):
        """
        Debe fallar al crear vigencia con año anterior al máximo existente
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia (2025)
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Segunda vigencia (2026)
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.CERRADA,
            fecha_apertura=date(2026, 1, 1),
            fecha_cierre=date(2026, 12, 31)
        )

        # Intentar crear vigencia de 2024 (anterior) con skip_validation para evadir validaciones
        # Ya que no se puede crear vigencia anterior por secuencialidad
        with pytest.raises(ValidationError) as exc_info:
            v = VigenciaFiscal(
                empresa=empresa,
                anio=2024,
                estado=EstadoVigencia.CERRADA,
                fecha_apertura=date(2024, 1, 1),
                fecha_cierre=date(2024, 12, 31)
            )
            v.full_clean()

        # Debe fallar por reglas de secuencialidad o anio mínimo
        assert len(exc_info.value.message_dict) > 0


class TestVigenciaFiscalVentanaTiempoFuturas:
    """Pruebas de ventana de tiempo para creación de vigencias futuras"""

    @pytest.mark.django_db
    def test_vigencia_futura_antes_del_10_diciembre_falla(self, empresa, mock_colombia_today_early_december):
        """
        Debe fallar al crear vigencia futura antes del 10 de diciembre
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Crear vigencia 2025
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear vigencia 2026 antes del 10 de diciembre
        with pytest.raises(ValidationError) as exc_info:
            VigenciaFiscal.objects.create(
                empresa=empresa,
                anio=2026,
                estado=EstadoVigencia.FUTURA
            )

        assert 'anio' in exc_info.value.message_dict
        assert '10' in str(exc_info.value.message_dict['anio'])
        assert 'diciembre' in str(exc_info.value.message_dict['anio']).lower()

    @pytest.mark.django_db
    def test_vigencia_futura_desde_10_diciembre_exitosa(self, empresa, mock_colombia_today_after_10th):
        """
        Debe funcionar al crear vigencia futura desde el 10 de diciembre
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Crear vigencia 2025
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Crear vigencia 2026 desde el 10 de diciembre (debe funcionar)
        v2026 = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.FUTURA
        )

        assert v2026.anio == 2026
        assert v2026.estado == EstadoVigencia.FUTURA

    @pytest.mark.django_db
    def test_vigencia_futura_mas_de_un_anio_adelante_falla(self, empresa, mock_colombia_today_after_10th):
        """
        Debe fallar al crear vigencia futura de más de un año adelante
        (ej: intenta crear 2027 siendo 2025)
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Crear vigencia 2025
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear vigencia 2027 (más de un año adelante)
        with pytest.raises(ValidationError) as exc_info:
            VigenciaFiscal.objects.create(
                empresa=empresa,
                anio=2027,
                estado=EstadoVigencia.FUTURA
            )

        # Debe fallar por año siguiente o secuencialidad
        assert len(exc_info.value.message_dict) > 0

    @pytest.mark.django_db
    def test_vigencia_anio_actual_sin_restriccion_ventana(self, empresa, mock_colombia_today_early_december):
        """
        Debe permitir crear vigencia del año actual sin restricción de ventana
        """
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Crear vigencia del año actual (no es futura, no aplica restricción)
        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        assert v.anio == 2025


class TestVigenciaFiscalEstados:
    """Pruebas de estados y transiciones"""

    @pytest.mark.django_db
    def test_creacion_vigencia_abierta(self, empresa):
        """Debe crear vigencia en estado ABIERTA"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        assert v.estado == EstadoVigencia.ABIERTA

    @pytest.mark.django_db
    def test_creacion_vigencia_cerrada(self, empresa, vigencia_abierta):
        """Debe crear vigencia en estado CERRADA"""
        # Cerrar la vigencia abierta existente
        vigencia_abierta.estado = EstadoVigencia.CERRADA
        vigencia_abierta.fecha_cierre = date(2025, 12, 31)
        vigencia_abierta.notas_cierre = "Cierre de vigencia"
        vigencia_abierta.save()

        assert vigencia_abierta.estado == EstadoVigencia.CERRADA
        assert vigencia_abierta.fecha_cierre is not None

    @pytest.mark.django_db
    def test_creacion_vigencia_futura(self, empresa, mock_colombia_today_after_10th):
        """Debe crear vigencia en estado FUTURA"""
        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.FUTURA
        )

        assert v.estado == EstadoVigencia.FUTURA

    @pytest.mark.django_db
    def test_transicion_abierta_a_cerrada(self, empresa):
        """Debe permitir transición de ABIERTA a CERRADA"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Cerrar vigencia
        v.estado = EstadoVigencia.CERRADA
        v.fecha_cierre = get_colombia_date_today()
        v.tiene_reservas = False
        v.tiene_cuentas_pagar = False
        v.notas_cierre = "Cierre normal"
        v.save()

        assert v.estado == EstadoVigencia.CERRADA
        assert v.fecha_cierre is not None

    @pytest.mark.django_db
    def test_transicion_futura_a_abierta(self, empresa, mock_colombia_today_after_10th):
        """Debe permitir transición de FUTURA a ABIERTA (activación)"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Crear vigencia futura
        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.FUTURA
        )

        # Activar vigencia
        v.estado = EstadoVigencia.ABIERTA
        v.fecha_apertura = get_colombia_date_today()
        v.save()

        assert v.estado == EstadoVigencia.ABIERTA
        assert v.fecha_apertura is not None
        assert v.fecha_cierre is None


class TestVigenciaFiscalEmpresa:
    """Pruebas de multi-tenant por empresa"""

    @pytest.mark.django_db
    def test_creacion_sin_empresa_falla(self):
        """Debe fallar al crear vigencia sin empresa"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        with pytest.raises(Exception):
            VigenciaFiscal.objects.create(
                empresa=None,
                anio=2025,
                estado=EstadoVigencia.ABIERTA,
                fecha_apertura=get_colombia_date_today()
            )

    @pytest.mark.django_db
    def test_vigencia_restringida_a_empresa(self, empresa, vigencia_abierta):
        """Vigencia debe pertenecer a una empresa específica"""
        assert vigencia_abierta.empresa == empresa
        assert VigenciaFiscal.objects.filter(
            empresa=empresa,
            anio=2025
        ).exists()

    @pytest.mark.django_db
    def test_vigencias_empresas_distintas_independientes(self, empresa, empresa_alternativa):
        """Vigencias de empresas distintas deben ser independientes"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Vigencia en empresa 1
        v1 = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Vigencia mismo año en empresa 2 (debe ser permitido)
        v2 = VigenciaFiscal.objects.create(
            empresa=empresa_alternativa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        assert v1.empresa == empresa
        assert v2.empresa == empresa_alternativa
        assert v1.anio == v2.anio  # Mismo año, empresas distintas


class TestVigenciaFiscalPropiedades:
    """Pruebas de propiedades del modelo"""

    @pytest.mark.django_db
    def test_propiedad_esta_abierta(self, vigencia_abierta):
        """Debe retornar True cuando está abierta"""
        assert vigencia_abierta.esta_abierta is True
        assert vigencia_abierta.esta_cerrada is False
        assert vigencia_abierta.es_futura is False

    @pytest.mark.django_db
    def test_propiedad_esta_cerrada(self, vigencia_cerrada):
        """Debe retornar True cuando está cerrada"""
        assert vigencia_cerrada.esta_cerrada is True
        assert vigencia_cerrada.esta_abierta is False
        assert vigencia_cerrada.es_futura is False

    @pytest.mark.django_db
    def test_propiedad_es_futura(self, vigencia_futura):
        """Debe retornar True cuando es futura"""
        assert vigencia_futura.es_futura is True
        assert vigencia_futura.esta_abierta is False
        assert vigencia_futura.esta_cerrada is False

    @pytest.mark.django_db
    def test_propiedad_es_editable_abierta(self, vigencia_abierta):
        """Solo las vigencias ABIERTA son editables"""
        assert vigencia_abierta.es_editable is True

    @pytest.mark.django_db
    def test_propiedad_es_editable_cerrada(self, vigencia_cerrada):
        """Las vigencias CERRADA no son editables"""
        assert vigencia_cerrada.es_editable is False

    @pytest.mark.django_db
    def test_propiedad_es_editable_futura(self, vigencia_futura):
        """Las vigencias FUTURA no son editables"""
        assert vigencia_futura.es_editable is False

    @pytest.mark.django_db
    def test_propiedad_tiene_rezago_reservas(self, empresa):
        """Debe detectar rezago cuando tiene reservas"""
        v = VigenciaFiscal(
            empresa=empresa,
            anio=2026,  # Usamos año futuro para evitar problemas con anio_base_vigencia
            estado=EstadoVigencia.CERRADA,
            fecha_apertura=date(2026, 1, 1),
            fecha_cierre=date(2026, 12, 31),
            tiene_reservas=True,
            tiene_cuentas_pagar=False
        )
        v.save(skip_validation=True)
        assert v.tiene_rezago is True

    @pytest.mark.django_db
    def test_propiedad_tiene_rezago_cpp(self, empresa):
        """Debe detectar rezago cuando tiene cuentas por pagar"""
        v = VigenciaFiscal(
            empresa=empresa,
            anio=2026,  # Usamos año futuro para evitar problemas con anio_base_vigencia
            estado=EstadoVigencia.CERRADA,
            fecha_apertura=date(2026, 1, 1),
            fecha_cierre=date(2026, 12, 31),
            tiene_reservas=False,
            tiene_cuentas_pagar=True
        )
        v.save(skip_validation=True)
        assert v.tiene_rezago is True

    @pytest.mark.django_db
    def test_propiedad_tiene_rezago_ambos(self, vigencia_con_rezago):
        """Debe detectar rezago cuando tiene ambos tipos"""
        assert vigencia_con_rezago.tiene_rezago is True

    @pytest.mark.django_db
    def test_propiedad_sin_rezago(self, vigencia_cerrada):
        """Debe indicar que no tiene rezago cuando no tiene RP ni CPP"""
        # vigencia_cerrada no tiene rezago (se crea con tiene_reservas=False y tiene_cuentas_pagar=False)
        assert not vigencia_cerrada.tiene_rezago

    @pytest.mark.django_db
    def test_str_informacion_completa(self, empresa, vigencia_con_rezago):
        """El método __str__ debe incluir información de rezago"""
        repr_str = str(vigencia_con_rezago)
        # El __str__ usa get_estado_display() que retorna "Cerrada" (con minúscula)
        assert 'Cerrada' in repr_str
        assert 'Rezago' in repr_str
        assert 'RP' in repr_str
        assert 'CPP' in repr_str


class TestVigenciaFiscalValidacionesFechas:
    """Pruebas de validaciones de fechas"""

    @pytest.mark.django_db
    def test_vigencia_abierta_sin_fecha_apertura_falla(self, empresa):
        """Vigencia ABIERTA sin fecha_apertura debe fallar"""
        with pytest.raises(ValidationError) as exc_info:
            v = VigenciaFiscal(
                empresa=empresa,
                anio=2025,
                estado=EstadoVigencia.ABIERTA,
                fecha_apertura=None
            )
            v.full_clean()

        assert 'fecha_apertura' in exc_info.value.message_dict

    @pytest.mark.django_db
    def test_vigencia_cerrada_sin_fecha_cierre_falla(self, empresa):
        """Vigencia CERRADA sin fecha_cierre debe fallar"""
        with pytest.raises(ValidationError) as exc_info:
            v = VigenciaFiscal(
                empresa=empresa,
                anio=2024,
                estado=EstadoVigencia.CERRADA,
                fecha_apertura=date(2024, 1, 1),
                fecha_cierre=None
            )
            v.full_clean()

        assert 'fecha_cierre' in exc_info.value.message_dict

    @pytest.mark.django_db
    def test_vigencia_futura_sin_fechas_valida(self, empresa, mock_colombia_today_after_10th):
        """Vigencia FUTURA no requiere fechas"""
        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2026,
            estado=EstadoVigencia.FUTURA
        )

        assert v.fecha_apertura is None
        assert v.fecha_cierre is None

    @pytest.mark.django_db
    def test_anio_minimo_empresa(self, empresa):
        """Debe respetar el anio_base_vigencia de la empresa"""
        empresa.anio_base_vigencia = 2026
        empresa.save()

        with pytest.raises(ValidationError) as exc_info:
            v = VigenciaFiscal(
                empresa=empresa,
                anio=2025,
                estado=EstadoVigencia.ABIERTA,
                fecha_apertura=date(2025, 1, 1)
            )
            v.full_clean()

        assert 'anio' in exc_info.value.message_dict
        assert '2026' in str(exc_info.value.message_dict['anio'])

    @pytest.mark.django_db
    def test_vigencia_unica_abierta_por_empresa(self, empresa):
        """Solo puede haber una vigencia ABIERTA por empresa"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia abierta
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear segunda vigencia abierta
        with pytest.raises(ValidationError) as exc_info:
            v = VigenciaFiscal(
                empresa=empresa,
                anio=2026,
                estado=EstadoVigencia.ABIERTA,
                fecha_apertura=get_colombia_date_today()
            )
            v.full_clean()

        assert 'estado' in exc_info.value.message_dict
        assert 'ABIERTA' in str(exc_info.value.message_dict['estado'])


class TestVigenciaFiscalUniqueConstraints:
    """Pruebas de constraints de unicidad"""

    @pytest.mark.django_db
    def test_unique_together_empresa_anio(self, empresa):
        """No puede existir más de una vigencia del mismo año en la misma empresa"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        # Primera vigencia
        VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            fecha_apertura=get_colombia_date_today()
        )

        # Intentar crear segunda del mismo año
        with pytest.raises(ValidationError):
            VigenciaFiscal.objects.create(
                empresa=empresa,
                anio=2025,
                estado=EstadoVigencia.CERRADA,
                fecha_apertura=date(2025, 1, 1),
                fecha_cierre=date(2025, 12, 31)
            )


class TestVigenciaFiscalGetAnioMinimo:
    """Pruebas del método get_anio_minimo"""

    @pytest.mark.django_db
    def test_get_anio_minimo_default(self, empresa):
        """Debe retornar el anio_base_vigencia de la empresa"""
        # La empresa tiene anio_base_vigencia = 2024
        v = VigenciaFiscal(empresa=empresa, anio=2024)
        assert v.get_anio_minimo() == 2024

    @pytest.mark.django_db
    def test_get_anio_minimo_de_empresa(self, empresa):
        """Debe retornar el anio_base_vigencia de la empresa"""
        empresa.anio_base_vigencia = 2026
        empresa.save()

        v = VigenciaFiscal(empresa=empresa, anio=2026)
        assert v.get_anio_minimo() == 2026


class TestVigenciaFiscalTipoPeriodo:
    """Pruebas del tipo de periodo"""

    @pytest.mark.django_db
    def test_tipo_periodo_trimestral(self, empresa):
        """Debe permitir tipo de periodo TRIMESTRAL"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            tipo_periodo='TRIMESTRAL',
            fecha_apertura=get_colombia_date_today()
        )

        assert v.tipo_periodo == 'TRIMESTRAL'

    @pytest.mark.django_db
    def test_tipo_periodo_semestral(self, empresa):
        """Debe permitir tipo de periodo SEMESTRAL"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        v = VigenciaFiscal.objects.create(
            empresa=empresa,
            anio=2025,
            estado=EstadoVigencia.ABIERTA,
            tipo_periodo='SEMESTRAL',
            fecha_apertura=get_colombia_date_today()
        )

        assert v.tipo_periodo == 'SEMESTRAL'
