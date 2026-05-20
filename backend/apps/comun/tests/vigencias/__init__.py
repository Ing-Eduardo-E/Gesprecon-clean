"""
Paquete de pruebas unitarias para el módulo de Vigencias Fiscales

Este paquete contiene pruebas exhaustivas para:
- Modelo VigenciaFiscal
- Serializadores de VigenciaFiscal
- Views/Endpoints de VigenciaFiscal

Ejecutar todas las pruebas:
    pytest apps/comun/tests/vigencias/ -v

Ejecutar pruebas específicas:
    pytest apps/comun/tests/vigencias/test_vigencia_fiscal.py -v
    pytest apps/comun/tests/vigencias/test_vigencia_views.py -v
    pytest apps/comun/tests/vigencias/test_vigencia_serializers.py -v

Ejecutar con coverage:
    pytest apps/comun/tests/vigencias/ --cov=apps.comun.models.vigencia_fiscal --cov=apps.comun.api.vigencia_views -v
"""
