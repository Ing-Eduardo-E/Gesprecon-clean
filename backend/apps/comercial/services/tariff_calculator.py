from decimal import Decimal
from django.db.models import Q
from ..models import (
    Tarifa, ConceptoFacturacion, Micromedicion, ClaseUso, TipoConcepto,
    ParametrosFacturacion
)

class TariffCalculator:
    """
    Servicio para calcular cargos de servicios públicos según normatividad CRA.

    Resoluciones implementadas:
    - CRA 825/2017: Acueducto y Alcantarillado
    - CRA 853/2018: Aseo
    - CRA 750/2016: Rangos de consumo básico por altitud
    - Ley 142/1994: Subsidios y contribuciones por estrato
    """

    def __init__(self, suscriptor, periodo):
        self.suscriptor = suscriptor
        self.periodo = periodo
        self.empresa = suscriptor.deudor.empresa
        self.estrato = suscriptor.deudor.estrato
        self.clase_uso = suscriptor.clase_uso

        # Cargar parámetros de facturación
        self.parametros = ParametrosFacturacion.objects.filter(
            empresa=self.empresa
        ).first()

        if not self.parametros:
            raise ValueError(
                f"No se encontraron parámetros de facturación para {self.empresa.nombre}. "
                "Cree los parámetros en el administrador."
            )

    def get_consumo_basico_limite(self):
        """
        Retorna el tope de consumo básico según CRA 750/2016 y altitud de la zona.
        - Clima frío (>2000 msnm): 11 m³
        - Clima templado (1000-2000 msnm): 13 m³
        - Clima cálido (<1000 msnm): 16 m³
        """
        if self.suscriptor.altitud_zona >= 2000:
            return Decimal('11.0')
        elif self.suscriptor.altitud_zona >= 1000:
            return Decimal('13.0')
        else:
            return Decimal('16.0')

    def calculate_charges(self):
        """
        Calcula todos los conceptos aplicables al suscriptor para el periodo.
        Retorna una lista de diccionarios con el detalle de cobros.

        Incluye:
        - Cargos fijos
        - Consumo de agua (básico, complementario, suntuario)
        - Subsidios/contribuciones según estrato
        - Alcantarillado (% del agua)
        - Aseo
        - Mínimo vital (si aplica)
        """
        charges = []
        total_agua = Decimal('0')

        # 1. Obtener conceptos fijos asignados al suscriptor
        conceptos_fijos = self.suscriptor.servicios.all()

        for concepto in conceptos_fijos:
            tarifa = self._get_tarifa_vigente(concepto)
            if tarifa:
                charges.append({
                    'concepto': concepto,
                    'cantidad': Decimal('1.0'),
                    'valor_unitario': tarifa.valor,
                    'subtotal': tarifa.valor,
                    'tipo': 'cargo_fijo'
                })

        # 2. Manejo de Consumo (Acueducto)
        if self.suscriptor.tiene_micromedicion:
            consumo = self._get_consumo_micromedicion()
        else:
            consumo = self.suscriptor.consumo_promedio

        # 3. Aplicar mínimo vital si está habilitado
        consumo_facturable = consumo
        if self.suscriptor.tiene_minimo_vital and self.suscriptor.metros_minimo_vital > 0:
            consumo_facturable = max(Decimal('0'), consumo - self.suscriptor.metros_minimo_vital)

        # 4. Calcular consumo por bandas
        if consumo_facturable > 0:
            bandas_agua = self._calculate_consumption_bands(consumo_facturable)
            charges.extend(bandas_agua)

            # Calcular total de agua para subsidios/contribuciones
            total_agua = sum(item['subtotal'] for item in bandas_agua)

        # 5. Aplicar subsidios o contribuciones (solo sobre consumo básico)
        if total_agua > 0 and self.clase_uso == ClaseUso.RESIDENCIAL:
            subsidio_contribucion = self._calcular_subsidio_contribucion(total_agua)
            if subsidio_contribucion != 0:
                charges.append(subsidio_contribucion)

        # 6. Alcantarillado (porcentaje del cargo de agua)
        if total_agua > 0:
            alcantarillado = self._calcular_alcantarillado(total_agua)
            if alcantarillado:
                charges.append(alcantarillado)

        # 7. Aseo (cargo fijo + variable si aplica)
        aseo_charges = self._calcular_aseo()
        charges.extend(aseo_charges)

        return charges

    def _get_tarifa_vigente(self, concepto):
        """Busca la tarifa aplicable según estrato, clase de uso y vigencia."""
        return Tarifa.objects.filter(
            empresa=self.empresa,
            concepto=concepto,
            clase_uso=self.clase_uso,
            estrato=self.estrato if self.clase_uso == ClaseUso.RESIDENCIAL else None
        ).order_by('-vigencia_desde').first()

    def _get_consumo_micromedicion(self):
        """Obtiene el consumo registrado para el periodo actual."""
        # Se asume que el periodo es YYYY-MM
        lectura = Micromedicion.objects.filter(
            suscriptor=self.suscriptor,
            fecha_lectura__year=int(self.periodo[:4]),
            fecha_lectura__month=int(self.periodo[5:])
        ).first()
        return lectura.consumo if lectura else Decimal('0.0')

    def _calculate_consumption_bands(self, consumo_total):
        """
        Desglosa el consumo en bandas (Básico, Complementario, Suntuario)
        según CRA 750/2016 con rangos por altitud.
        """
        bands = []
        limite_basico = self.get_consumo_basico_limite()
        # Complementario es el doble del básico
        limite_complementario = limite_basico * 2

        # Consumo Básico
        basico = min(consumo_total, limite_basico)
        if basico > 0:
            concepto = ConceptoFacturacion.objects.filter(
                tipo=TipoConcepto.CONSUMO_BASICO
            ).first()
            if concepto:
                tarifa = self._get_tarifa_vigente(concepto)
                if tarifa:
                    bands.append({
                        'concepto': concepto,
                        'cantidad': basico,
                        'valor_unitario': tarifa.valor,
                        'subtotal': basico * tarifa.valor,
                        'tipo': 'consumo_basico'
                    })

        # Consumo Complementario
        if consumo_total > limite_basico:
            complementario = min(consumo_total - limite_basico, limite_complementario - limite_basico)
            if complementario > 0:
                concepto = ConceptoFacturacion.objects.filter(
                    tipo=TipoConcepto.CONSUMO_COMPLEMENTARIO
                ).first()
                if concepto:
                    tarifa = self._get_tarifa_vigente(concepto)
                    if tarifa:
                        bands.append({
                            'concepto': concepto,
                            'cantidad': complementario,
                            'valor_unitario': tarifa.valor,
                            'subtotal': complementario * tarifa.valor,
                            'tipo': 'consumo_complementario'
                        })

        # Consumo Suntuario
        if consumo_total > limite_complementario:
            suntuario = consumo_total - limite_complementario
            concepto = ConceptoFacturacion.objects.filter(
                tipo=TipoConcepto.CONSUMO_SUNTUARIO
            ).first()
            if concepto:
                tarifa = self._get_tarifa_vigente(concepto)
                if tarifa:
                    bands.append({
                        'concepto': concepto,
                        'cantidad': suntuario,
                        'valor_unitario': tarifa.valor,
                        'subtotal': suntuario * tarifa.valor,
                        'tipo': 'consumo_suntuario'
                    })

        return bands

    def _calcular_subsidio_contribucion(self, valor_base_agua):
        """
        Calcula subsidio (estratos 1-3) o contribución (estratos 5-6, comercial, industrial)
        según Ley 142/1994 y CRA 825/2017.

        Retorna un diccionario con el cargo (positivo para subsidio, negativo para contribución).
        """
        porcentaje = Decimal('0')

        # Determinar porcentaje según estrato o clase de uso
        if self.clase_uso == ClaseUso.RESIDENCIAL and self.estrato:
            porcentaje = self.parametros.get_porcentaje_subsidio(self.estrato)
            if porcentaje == 0:  # No hay subsidio, verificar contribución
                porcentaje = -self.parametros.get_porcentaje_contribucion(estrato=self.estrato)
        elif self.clase_uso == ClaseUso.COMERCIAL:
            porcentaje = -self.parametros.get_porcentaje_contribucion(clase_uso='COMERCIAL')
        elif self.clase_uso == ClaseUso.INDUSTRIAL:
            porcentaje = -self.parametros.get_porcentaje_contribucion(clase_uso='INDUSTRIAL')

        if porcentaje == 0:
            return {}

        # Calcular valor
        valor = (valor_base_agua * abs(porcentaje)) / Decimal('100')

        # Crear concepto
        es_subsidio = porcentaje > 0
        nombre = f"{'Subsidio' if es_subsidio else 'Contribución'} {abs(porcentaje)}%"

        return {
            'concepto': {
                'nombre': nombre,
                'codigo': 'SUB' if es_subsidio else 'CON',
                'tipo': 'SUBSIDIO' if es_subsidio else 'CONTRIBUCION'
            },
            'cantidad': Decimal('1.0'),
            'valor_unitario': valor if es_subsidio else -valor,
            'subtotal': valor if es_subsidio else -valor,
            'tipo': 'subsidio' if es_subsidio else 'contribucion'
        }

    def _calcular_alcantarillado(self, valor_agua):
        """
        Calcula el cargo de alcantarillado como porcentaje del cargo de agua.
        CRA 825/2017: Típicamente 70-90% del cargo de acueducto.
        """
        porcentaje = self.parametros.porcentaje_alcantarillado
        valor = (valor_agua * porcentaje) / Decimal('100')

        return {
            'concepto': {
                'nombre': f'Alcantarillado ({porcentaje}%)',
                'codigo': 'ALC',
                'tipo': 'ALCANTARILLADO'
            },
            'cantidad': Decimal('1.0'),
            'valor_unitario': valor,
            'subtotal': valor,
            'tipo': 'alcantarillado'
        }

    def _calcular_aseo(self):
        """
        Calcula el cargo de aseo según CRA 853/2018.
        - Cargo fijo mensual
        - Cargo variable por tonelada (para comercial/industrial)
        """
        charges = []

        # Cargo fijo
        charges.append({
            'concepto': {
                'nombre': 'Aseo - Cargo Fijo',
                'codigo': 'ASEO_FIJO',
                'tipo': 'SERVICIO_ASEO'
            },
            'cantidad': Decimal('1.0'),
            'valor_unitario': self.parametros.aseo_costo_fijo,
            'subtotal': self.parametros.aseo_costo_fijo,
            'tipo': 'aseo_fijo'
        })

        # Cargo variable para comercial/industrial (ejemplo: 1 tonelada por defecto)
        if self.clase_uso in [ClaseUso.COMERCIAL, ClaseUso.INDUSTRIAL]:
            toneladas = Decimal('1.0')  # Esto debería venir de lecturas o configuración
            valor = toneladas * self.parametros.aseo_costo_variable_por_tonelada

            charges.append({
                'concepto': {
                    'nombre': 'Aseo - Variable',
                    'codigo': 'ASEO_VAR',
                    'tipo': 'SERVICIO_ASEO'
                },
                'cantidad': toneladas,
                'valor_unitario': self.parametros.aseo_costo_variable_por_tonelada,
                'subtotal': valor,
                'tipo': 'aseo_variable'
            })

        return charges

    def get_tariff_snapshot(self):
        """
        Retorna snapshot completo de tarifas utilizadas en el cálculo.

        Permite reconstruir el cálculo exacto incluso si las tarifas cambian.
        Este snapshot se guarda en Factura.tarifa_snapshot para trazabilidad.

        Returns:
            dict: Snapshot con todos los parámetros de facturación utilizados
        """
        from django.utils import timezone

        return {
            'parametros_id': self.parametros.id,
            'periodo': self.periodo,
            'fecha_calculo': timezone.now().isoformat(),
            'suscriptor': {
                'nuid': self.suscriptor.nuid,
                'estrato': self.estrato,
                'clase_uso': self.clase_uso,
                'tiene_micromedicion': self.suscriptor.tiene_micromedicion,
                'altitud_zona': float(self.suscriptor.altitud_zona)
            },
            'parametros': {
                'altitud_promedio': float(self.parametros.altitud_promedio),
                'consumo_basico_limite': float(self.parametros.consumo_basico_limite),
                'consumo_complementario_limite': float(self.parametros.consumo_complementario_limite),
                'subsidios': {
                    'e1': float(self.parametros.porcentaje_subsidio_e1),
                    'e2': float(self.parametros.porcentaje_subsidio_e2),
                    'e3': float(self.parametros.porcentaje_subsidio_e3),
                },
                'contribuciones': {
                    'e5': float(self.parametros.porcentaje_contribucion_e5),
                    'e6': float(self.parametros.porcentaje_contribucion_e6),
                    'comercial': float(self.parametros.porcentaje_contribucion_comercial),
                    'industrial': float(self.parametros.porcentaje_contribucion_industrial),
                },
                'alcantarillado': {
                    'porcentaje': float(self.parametros.porcentaje_alcantarillado),
                },
                'aseo': {
                    'costo_fijo': float(self.parametros.aseo_costo_fijo),
                    'costo_variable_por_tonelada': float(self.parametros.aseo_costo_variable_por_tonelada),
                },
                'minimo_vital': {
                    'habilitado': self.parametros.minimo_vital_habilitado,
                    'metros_e1': float(self.parametros.minimo_vital_metros_e1),
                    'metros_e2': float(self.parametros.minimo_vital_metros_e2),
                }
            }
        }
