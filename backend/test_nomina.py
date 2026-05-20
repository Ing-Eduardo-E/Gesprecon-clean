import os
import django
from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.nomina.infrastructure.models.nomina import PeriodoNomina
from apps.nomina.application.use_cases.calcular_nomina_use_case import CalcularNominaUseCase
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal

def test():
    periodos = PeriodoNomina.objects.all().order_by('-id')
    if not periodos.exists():
        print("NO HAY PERIODOS")
        return

    periodo = periodos.first()
    periodo.estado = 'borrador'
    periodo.save()
    if periodo.estado == 'borrador':
        print("Calculando Nomina...")
        try:
            res = CalcularNominaUseCase(periodo_id=periodo.id).ejecutar()
            print("Calculo terminado:")
            print(res)
        except Exception as e:
            print(f"Error calculando nomina: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("El periodo no es borrador.")

    cdps = CertificadoDisponibilidadPresupuestal.objects.all().order_by('-id')[:5]
    print(f"\nUltimos CDPs generados ({len(cdps)} mostrados):")
    for cdp in cdps:
        print(f"  CDP {cdp.id} {cdp.numero_cdp}: {cdp.objeto_gasto[:80]}")
    
    rps = RegistroPresupuestal.objects.all().order_by('-id')[:5]
    print(f"\nUltimos RPs generados ({len(rps)} mostrados):")
    for rp in rps:
        print(f"  RP {rp.numero_rp}: {rp.objeto_contrato[:80]}")

if __name__ == '__main__':
    test()
