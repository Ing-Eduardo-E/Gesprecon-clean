"""
Test: ClonarProcesoUseCase — flujo E2E básico con mocks.

No requiere BD completa, prueba la lógica del use case con mocks para
ProcesoContratacionModel y EstudioPrevioModel.
"""
from unittest.mock import MagicMock, patch, PropertyMock

from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TestCase


def _make_proceso_model(
    proceso_id: int = 1,
    empresa_id: int = 10,
    tipo: str = 'PRESTACION_SERVICIOS',
    modalidad: str = 'CONTRATACION_DIRECTA',
    objeto: str = 'Prestar servicios contables',
) -> MagicMock:
    proceso = MagicMock()
    proceso.id = proceso_id
    proceso.empresa_id = empresa_id
    proceso.tipo_contratacion = tipo
    proceso.modalidad_seleccion = modalidad
    proceso.objeto_contrato = objeto
    proceso.numero_proceso = f'PS-{proceso_id:04d}'
    proceso.estudios_previos = MagicMock()
    proceso.estudios_previos.first.return_value = None
    return proceso


class ClonarProcesoUseCaseTest(TestCase):
    """Tests unitarios del use case con mocks completos."""

    def _get_use_case(self):
        from apps.contratacion.application.use_cases.clonar_proceso_use_case import ClonarProcesoUseCase
        return ClonarProcesoUseCase()

    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.CrearProcesoDesdeCDPUseCase')
    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.ProcesoContratacionModel')
    def test_clonar_exitoso_sin_estudio_previo(self, MockProceso, MockCrearUC):
        proceso_base = _make_proceso_model()
        MockProceso.objects.select_related.return_value.prefetch_related.return_value.get.return_value = proceso_base

        mock_crear_uc = MagicMock()
        mock_crear_uc.execute.return_value = {
            'proceso': MagicMock(),
            'estudio': MagicMock(),
            'cdp': MagicMock(),
            'documentos': [],
        }
        MockCrearUC.return_value = mock_crear_uc

        use_case = self._get_use_case()
        resultado = use_case.execute(
            proceso_base_id=1,
            cdp_id=99,
            empresa_id=10,
            usuario_id=5,
        )

        self.assertIn('proceso_base', resultado)
        self.assertEqual(resultado['proceso_base']['id'], 1)
        mock_crear_uc.execute.assert_called_once()

        # Verificar datos_proceso pasados al use case
        call_kwargs = mock_crear_uc.execute.call_args.kwargs
        self.assertEqual(call_kwargs['datos_proceso']['tipo_contratacion'], 'PRESTACION_SERVICIOS')
        self.assertEqual(call_kwargs['datos_proceso']['modalidad_seleccion'], 'CONTRATACION_DIRECTA')

    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.ProcesoContratacionModel')
    def test_permiso_denegado_otro_tenant(self, MockProceso):
        proceso_base = _make_proceso_model(empresa_id=999)
        MockProceso.objects.select_related.return_value.prefetch_related.return_value.get.return_value = proceso_base

        use_case = self._get_use_case()
        with self.assertRaises(PermissionDenied):
            use_case.execute(
                proceso_base_id=1,
                cdp_id=99,
                empresa_id=10,
                usuario_id=5,
            )

    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.ProcesoContratacionModel')
    def test_proceso_no_encontrado_lanza_validation_error(self, MockProceso):
        from apps.contratacion.infrastructure.models import ProcesoContratacionModel as RealModel
        # Asignar la clase real DoesNotExist al mock para que el except la reconozca
        MockProceso.DoesNotExist = RealModel.DoesNotExist
        MockProceso.objects.select_related.return_value.prefetch_related.return_value.get.side_effect = (
            RealModel.DoesNotExist
        )

        use_case = self._get_use_case()
        with self.assertRaises(ValidationError):
            use_case.execute(
                proceso_base_id=999,
                cdp_id=1,
                empresa_id=10,
                usuario_id=5,
            )

    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.CrearProcesoDesdeCDPUseCase')
    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.ProcesoContratacionModel')
    def test_overrides_aplicados_sobre_datos_base(self, MockProceso, MockCrearUC):
        proceso_base = _make_proceso_model(objeto='Objeto original')
        MockProceso.objects.select_related.return_value.prefetch_related.return_value.get.return_value = proceso_base

        mock_crear_uc = MagicMock()
        mock_crear_uc.execute.return_value = {'proceso': MagicMock(), 'estudio': MagicMock(), 'cdp': MagicMock(), 'documentos': []}
        MockCrearUC.return_value = mock_crear_uc

        use_case = self._get_use_case()
        use_case.execute(
            proceso_base_id=1,
            cdp_id=99,
            empresa_id=10,
            usuario_id=5,
            overrides={'datos_proceso': {'objeto_contrato': 'Objeto modificado'}},
        )

        call_kwargs = mock_crear_uc.execute.call_args.kwargs
        self.assertEqual(call_kwargs['datos_proceso']['objeto_contrato'], 'Objeto modificado')

    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.CrearProcesoDesdeCDPUseCase')
    @patch('apps.contratacion.application.use_cases.clonar_proceso_use_case.ProcesoContratacionModel')
    def test_datos_estudio_heredados_del_proceso_base(self, MockProceso, MockCrearUC):
        proceso_base = _make_proceso_model()
        estudio = MagicMock()
        estudio.justificacion = 'Justificación original'
        estudio.obligaciones_contratista = 'Obligacion 1\nObligacion 2'
        estudio.forma_pago = 'Mensual'
        estudio.justificacion_tecnica = ''
        estudio.justificacion_legal = ''
        estudio.justificacion_economica = ''
        estudio.especificaciones_tecnicas = ''
        estudio.criterios_evaluacion = ''
        estudio.obligaciones_contratante = ''
        proceso_base.estudios_previos.first.return_value = estudio
        MockProceso.objects.select_related.return_value.prefetch_related.return_value.get.return_value = proceso_base

        mock_crear_uc = MagicMock()
        mock_crear_uc.execute.return_value = {'proceso': MagicMock(), 'estudio': MagicMock(), 'cdp': MagicMock(), 'documentos': []}
        MockCrearUC.return_value = mock_crear_uc

        use_case = self._get_use_case()
        use_case.execute(proceso_base_id=1, cdp_id=99, empresa_id=10, usuario_id=5)

        call_kwargs = mock_crear_uc.execute.call_args.kwargs
        self.assertEqual(call_kwargs['datos_estudio']['justificacion'], 'Justificación original')
        self.assertEqual(call_kwargs['datos_estudio']['forma_pago'], 'Mensual')
