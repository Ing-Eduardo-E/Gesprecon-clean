import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import transaction
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.comun.models import Empresa

def test():
    empresa = Empresa.objects.first()
    try:
        with transaction.atomic():
            for i in range(2):
                cdp = CertificadoDisponibilidadPresupuestal(
                    empresa=empresa, 
                    vigencia_fiscal=2025, 
                    valor_total=1000, 
                    objeto_gasto='test', 
                    dependencia_solicitante='RRHH', 
                    tipo_operacion='TP1'
                )
                cdp.save()
                print('Saved:', cdp.id, cdp.numero_cdp)
            raise Exception("Rollback")
    except Exception as e:
        print("Done:", e)

if __name__ == '__main__':
    test()
