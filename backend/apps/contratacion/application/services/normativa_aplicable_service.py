"""
Servicio que devuelve las normas contractuales aplicables a un proceso
según el régimen contractual de la empresa, el tipo de contratación y la modalidad.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.comun.models import Empresa
    from apps.contratacion.infrastructure.models import NormativaContractual


class NormativaAplicableService:
    """
    Consulta el catálogo NormativaContractual y filtra por:
    1. regimen_contractual de la empresa (ESTATUTO_GENERAL | DERECHO_PRIVADO_SPD | AMBOS)
    2. tipo_contratacion_aplicable (["*"] o lista explícita)
    3. modalidad_aplicable (["*"] o lista explícita)
    4. vigente=True
    """

    def obtener(
        self,
        empresa: 'Empresa',
        tipo_contratacion: str,
        modalidad: str,
    ) -> list['NormativaContractual']:
        """
        Retorna normas vigentes aplicables al proceso ordenadas por `orden`.

        Args:
            empresa: instancia de Empresa (se lee empresa.regimen_contractual)
            tipo_contratacion: código de TipoContratacion (ej. 'PRESTACION_SERVICIOS')
            modalidad: código de ModalidadSeleccion (ej. 'CONTRATACION_DIRECTA')

        Returns:
            Lista ordenada de NormativaContractual.
        """
        from apps.contratacion.infrastructure.models import NormativaContractual

        regimen = empresa.regimen_contractual
        regimenes_validos = [regimen, 'AMBOS']

        candidatas = NormativaContractual.objects.filter(
            vigente=True,
            regimen_contractual__in=regimenes_validos,
        ).order_by('orden')

        return [n for n in candidatas if n.aplica_a(tipo_contratacion, modalidad)]

    def obtener_codigos(
        self,
        empresa: 'Empresa',
        tipo_contratacion: str,
        modalidad: str,
    ) -> list[str]:
        """Versión liviana: retorna solo los códigos."""
        return [n.codigo for n in self.obtener(empresa, tipo_contratacion, modalidad)]
