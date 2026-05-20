from apps.presupuestal.models import AprobacionPresupuestalInicial
print('Registros:')
for a in AprobacionPresupuestalInicial.objects.all():
    print(f'{a.tipo_presupuesto} - Vig {a.vigencia_fiscal} - Estado: {a.estado}')
