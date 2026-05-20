"""
Utilidades para calcular saldos agrupados por prefijo PUC.

Portado de:
  xbrl-generator/app/src/lib/xbrl/shared/baseTemplateService.ts → sumAccountsByPrefix()
  xbrl-generator/app/src/lib/services/excelParser.ts → markLeafAccounts()

Evita doble conteo cuando existen cuentas padre e hijo en el mismo dataset:
  Si el LibroMayor tiene saldo en '11' y en '1105', solo se suma '1105' (el hijo más específico).
"""
from decimal import Decimal
from typing import Dict, List

from django.db.models import Sum


def obtener_saldos_puc(empresa, vigencia: int) -> Dict[str, Decimal]:
    """
    Extrae saldos del LibroMayor al cierre de vigencia, indexados por código PUC.

    Toma el saldo_final del ÚLTIMO período disponible de la vigencia (ej: '2024-12').
    saldo_final es un saldo de cierre acumulado — NO se suma cross-period.

    Returns:
        Dict { codigo_puc: saldo_final }
    """
    from apps.contabilidad.infrastructure.models.libro_model import LibroMayor

    ultimo_periodo = (
        LibroMayor.objects
        .filter(empresa=empresa, periodo__startswith=str(vigencia))
        .order_by('-periodo')
        .values_list('periodo', flat=True)
        .first()
    )
    if not ultimo_periodo:
        return {}

    qs = LibroMayor.objects.filter(
        empresa=empresa,
        periodo=ultimo_periodo,
    ).values('cuenta__codigo').annotate(
        saldo=Sum('saldo_final')
    )

    return {
        row['cuenta__codigo']: Decimal(str(row['saldo'] or 0))
        for row in qs
        if row['cuenta__codigo']
    }


def obtener_saldos_puc_ytd(empresa, vigencia: int, trimestre: int) -> Dict[str, Decimal]:
    """
    Extrae saldos al cierre del trimestre indicado (último período del trimestre).

    Trimestre 1 → período '2024-03'
    Trimestre 2 → período '2024-06'
    Trimestre 3 → período '2024-09'
    Trimestre 4 → período '2024-12'

    saldo_final del período es el saldo acumulado YTD por naturaleza de la cuenta.
    """
    from apps.contabilidad.infrastructure.models.libro_model import LibroMayor

    mes_corte = trimestre * 3
    periodo_corte = f"{vigencia}-{mes_corte:02d}"

    qs = LibroMayor.objects.filter(
        empresa=empresa,
        periodo=periodo_corte,
    ).values('cuenta__codigo').annotate(
        saldo=Sum('saldo_final')
    )

    return {
        row['cuenta__codigo']: Decimal(str(row['saldo'] or 0))
        for row in qs
        if row['cuenta__codigo']
    }


def sum_puc_prefijos(
    saldos_puc: Dict[str, Decimal],
    prefijos: List[str],
    excluir: List[str] = None,
    usar_abs: bool = False,
) -> Decimal:
    """
    Suma saldos de cuentas cuyos códigos comiencen con alguno de `prefijos`,
    excluyendo los que comiencen con `excluir`.

    Detecta automáticamente cuentas padre/hijo para evitar doble conteo:
    si existen '11' y '1105', solo suma '1105' (el hijo es más específico).

    Algoritmo O(N log N) portado de markLeafAccounts() del xbrl-generator:
      1. Ordenar todos los códigos
      2. Marcar como "tiene hijos" cualquier código que sea prefijo del siguiente
      3. Solo sumar los que NO tienen hijos (son hojas del árbol)

    Args:
        saldos_puc:  Dict {codigo: saldo_final} del LibroMayor
        prefijos:    Prefijos PUC a incluir (ej: ['11', '12'])
        excluir:     Prefijos PUC a excluir (ej: ['1132'])
        usar_abs:    Si True, usa valor absoluto — para deterioros con saldo acreedor

    Returns:
        Decimal con la suma calculada
    """
    excluir = excluir or []
    if not saldos_puc or not prefijos:
        return Decimal('0')

    codigos_ordenados = sorted(saldos_puc.keys())

    # Marcar códigos que tienen al menos un hijo
    codigos_con_hijos: set = set()
    for i, codigo in enumerate(codigos_ordenados):
        if i + 1 < len(codigos_ordenados):
            siguiente = codigos_ordenados[i + 1]
            if siguiente.startswith(codigo):
                codigos_con_hijos.add(codigo)

    total = Decimal('0')
    for codigo, saldo in saldos_puc.items():
        # Omitir si tiene hijos (no es cuenta hoja)
        if codigo in codigos_con_hijos:
            continue
        # Debe coincidir con al menos un prefijo
        if not any(codigo.startswith(p) for p in prefijos):
            continue
        # No debe estar en los exclusiones
        if any(codigo.startswith(e) for e in excluir):
            continue

        total += abs(saldo) if usar_abs else saldo

    return total
