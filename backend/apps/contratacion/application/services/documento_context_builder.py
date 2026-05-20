"""
Service para construir el contexto de datos para templates de documentos.

El contexto provee valores raw (Decimal, date) para los campos donde las
plantillas aplican filtros Jinja2 (|moneda, |fecha_larga), y strings pre-formateados
para campos usados directamente (valor_en_letras, etc.).
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, Any, Optional, List
from num2words import num2words


# ---------------------------------------------------------------------------
# Helpers de denominaciones por tipo de entidad (multi-tenant)
# ---------------------------------------------------------------------------

_DENOMINACIONES = {
    # subtipo_entidad → (denominacion_corta, denominacion_contratante)
    'ALCALDIA':    ('la Alcaldía Municipal',       'EL MUNICIPIO'),
    'PERSONERIA':  ('la Persenía Municipal',       'LA PERSENÍA'),
    'CONCEJO':     ('el Concejo Municipal',         'EL CONCEJO'),
    'ASAMBLEA':    ('la Asamblea Departamental',    'LA ASAMBLEA DEPARTAMENTAL'),
    'GOBERNACION': ('la Gobernación Departamental', 'EL DEPARTAMENTO'),
    'CONTRALORIA': ('la Contraloría',              'LA CONTRALORÍA'),
    # EICE
    'EICE_ACUEDUCTO':     ('la Empresa', 'LA EMPRESA'),
    'EICE_ALCANTARILLADO': ('la Empresa', 'LA EMPRESA'),
    'EICE_ASEO':          ('la Empresa', 'LA EMPRESA'),
    'EICE_GAS':           ('la Empresa', 'LA EMPRESA'),
    'EICE_ENERGIA':       ('la Empresa', 'LA EMPRESA'),
    'EICE_MULTIPLE':      ('la Empresa', 'LA EMPRESA'),
}


def _denominacion_entidad(empresa):
    """
    Devuelve (denominacion_corta, denominacion_contratante) según el
    subtipo_entidad de la empresa. Funciona para PUBLICA y EICE.
    """
    subtipo = getattr(empresa, 'subtipo_entidad', '') or ''
    es_eice = bool(getattr(empresa, 'es_eice', False))
    if es_eice and not subtipo:
        return ('la Empresa', 'LA EMPRESA')
    return _DENOMINACIONES.get(subtipo, ('la Entidad', 'LA ENTIDAD CONTRATANTE'))


class DocumentoContextBuilder:
    """
    Servicio para construir el contexto de datos que se pasa a las plantillas Jinja2.

    Principios:
    - Campos con filtro |moneda en template: se pasa Decimal raw.
    - Campos con filtro |fecha_larga en template: se pasa objeto date/datetime raw.
    - Campos _letras / _display: se pasa string pre-formateado.
    - Campos faltantes en el modelo: se usa getattr(obj, campo, default) para
      retornar '' / [] y evitar AttributeError en plantillas.
    """

    @staticmethod
    def numero_a_letras(numero: Decimal, moneda: str = "pesos") -> str:
        """Convierte un número a su representación en letras"""
        try:
            palabras = num2words(float(numero), lang='es', to='currency')
            # Personalizar según moneda colombiana
            palabras = palabras.replace('euros', moneda)
            return palabras.upper()
        except:
            return f"{numero:,.2f}"

    @staticmethod
    def formatear_moneda(valor: Decimal) -> str:
        """Formatea un valor como moneda colombiana"""
        return f"${valor:,.2f}"

    @staticmethod
    def formatear_fecha(fecha, formato: str = "%d de %B de %Y") -> str:
        """Formatea una fecha en español"""
        if not fecha:
            return ""

        if isinstance(fecha, str):
            return fecha

        meses = {
            'January': 'enero', 'February': 'febrero', 'March': 'marzo',
            'April': 'abril', 'May': 'mayo', 'June': 'junio',
            'July': 'julio', 'August': 'agosto', 'September': 'septiembre',
            'October': 'octubre', 'November': 'noviembre', 'December': 'diciembre'
        }

        fecha_str = fecha.strftime(formato)
        for en, es in meses.items():
            fecha_str = fecha_str.replace(en, es)

        return fecha_str

    def build_context_from_contrato(self, contrato) -> Dict[str, Any]:
        """
        Construye el contexto desde un ContratoModel.

        Args:
            contrato: Instancia de ContratoModel

        Returns:
            dict: Contexto completo para plantillas
        """
        empresa = contrato.empresa
        supervisor = getattr(contrato, 'supervisor', None)
        rp = getattr(contrato, 'registro_presupuestal', None)

        # Vigencia desde RP o empresa
        vigencia = None
        if rp and hasattr(rp, 'cdp') and rp.cdp:
            vigencia = getattr(rp.cdp, 'vigencia_fiscal', None)
        if not vigencia:
            vigencia = getattr(empresa, 'vigencia_actual', None)

        tipo_contratacion = getattr(contrato, 'tipo_contratacion', '') or ''
        modalidad = getattr(contrato, 'modalidad_seleccion', '') or ''
        context = {
            'empresa': self._build_empresa_context(empresa),
            'responsables': self._build_responsables_context(empresa, supervisor),
            'contrato': self._build_contrato_context(contrato),
            'contratista': self._build_beneficiario_context(contrato.contratista),
            'supervisor': self._build_beneficiario_context(supervisor) if supervisor else None,
            'presupuestal': self._build_presupuestal_context(rp) if rp else None,
            'cronograma_pagos': self._build_cronograma_context(rp) if rp else [],
            'garantias': self._build_garantias_context(contrato),
            'normas_aplicables': self._build_normas_context(empresa, tipo_contratacion, modalidad),
            'metadata': self._build_metadata_context(
                vigencia=vigencia,
                tipo_documento='CONTRATO',
            ),
        }
        return context

    def build_context_from_estudio_previo(self, estudio) -> Dict[str, Any]:
        """
        Construye el contexto desde un EstudioPrevioModel.

        Args:
            estudio: Instancia de EstudioPrevioModel

        Returns:
            dict: Contexto completo para plantillas
        """
        empresa = estudio.empresa
        cdp = getattr(estudio, 'cdp', None)
        elaborado_por = getattr(estudio, 'elaborado_por', None)
        aprobado_por = getattr(estudio, 'aprobado_por', None)

        # Para _letras de forma segura
        valor_estimado = getattr(estudio, 'valor_estimado', Decimal('0'))

        # Vigencia desde CDP o empresa
        vigencia = None
        if cdp:
            vigencia = getattr(cdp, 'vigencia_fiscal', None)
        if not vigencia:
            vigencia = getattr(empresa, 'vigencia_actual', None)

        tipo_contratacion = getattr(estudio, 'tipo_contratacion', '') or ''
        modalidad = getattr(estudio, 'modalidad_seleccion', '') or ''
        context = {
            'empresa': self._build_empresa_context(empresa),
            'responsables': self._build_responsables_context(empresa),
            'estudio': self._build_estudio_context(estudio, elaborado_por, aprobado_por),
            'presupuestal': self._build_presupuestal_context_from_cdp(cdp) if cdp else None,
            'cronograma_pagos': [],
            'normas_aplicables': self._build_normas_context(empresa, tipo_contratacion, modalidad),
            'metadata': self._build_metadata_context(
                vigencia=vigencia,
                tipo_documento='ESTUDIO_PREVIO',
            ),
        }
        return context

    def _build_estudio_context(self, estudio, elaborado_por=None, aprobado_por=None) -> Dict[str, Any]:
        """Construye el sub-dict del estudio previo para el contexto de plantillas."""
        valor_estimado = getattr(estudio, 'valor_estimado', Decimal('0'))

        # Helper para obtener nombre completo de un usuario
        def _nombre_usuario(u):
            if not u:
                return ''
            if hasattr(u, 'get_full_name') and u.get_full_name():
                return u.get_full_name()
            nombres = getattr(u, 'nombres', '') or ''
            apellidos = getattr(u, 'apellidos', '') or ''
            return f"{nombres} {apellidos}".strip() or getattr(u, 'username', '')

        return {
            # Identificación
            'numero_estudio': estudio.numero_estudio,
            'numero': estudio.numero_estudio,  # alias legado

            # Objeto y descripción
            'objeto': getattr(estudio, 'objeto_estudio', ''),
            'objeto_estudio': getattr(estudio, 'objeto_estudio', ''),
            # descripcion_necesidad: campo real con fallback al objeto
            'descripcion_necesidad': (
                getattr(estudio, 'descripcion_necesidad', '')
                or getattr(estudio, 'objeto_estudio', '')
            ),

            # Justificación (legado + dividida)
            'justificacion': getattr(estudio, 'justificacion', ''),
            'justificacion_tecnica': (
                getattr(estudio, 'justificacion_tecnica', '')
                or getattr(estudio, 'justificacion', '')
            ),
            'justificacion_legal': getattr(estudio, 'justificacion_legal', ''),
            'justificacion_economica': getattr(estudio, 'justificacion_economica', ''),

            # Clasificación (display para mostrar + raw para condicionales en template)
            'tipo_contratacion': estudio.get_tipo_contratacion_display(),
            'tipo_contratacion_display': estudio.get_tipo_contratacion_display(),
            'tipo_contratacion_raw': getattr(estudio, 'tipo_contratacion', ''),
            'modalidad_seleccion': estudio.get_modalidad_seleccion_display(),
            'modalidad_seleccion_display': estudio.get_modalidad_seleccion_display(),
            'modalidad_seleccion_raw': getattr(estudio, 'modalidad_seleccion', ''),

            # Especificaciones
            'especificaciones_tecnicas': getattr(estudio, 'especificaciones_tecnicas', ''),
            'criterios_evaluacion': getattr(estudio, 'criterios_evaluacion', ''),

            # Valores: Decimal raw para que |moneda filter lo formatee
            'valor_estimado': valor_estimado,
            'valor_estimado_letras': self.numero_a_letras(valor_estimado),

            # Fechas: raw date para |fecha_larga filter
            'fecha_elaboracion': getattr(estudio, 'fecha_elaboracion', None),
            'fecha_aprobacion': getattr(estudio, 'fecha_aprobacion', None),

            # JSON fields
            'analisis_sector': getattr(estudio, 'analisis_sector', {}) or {},
            'cronograma_proceso': getattr(estudio, 'cronograma_proceso', {}) or {},
            'matriz_riesgos': getattr(estudio, 'matriz_riesgos', {}) or {},

            # Campos adicionales (pueden no estar en el modelo actual - getattr seguro)
            'analisis_mercado': getattr(estudio, 'analisis_mercado', ''),
            'plazo_dias': getattr(estudio, 'plazo_dias', ''),
            'plazo_meses': (
                round(getattr(estudio, 'plazo_dias', 0) / 30, 1)
                if getattr(estudio, 'plazo_dias', None)
                else ''
            ),
            'justificacion_plazo': getattr(estudio, 'justificacion_plazo', ''),
            'obligaciones_contratista': self._parse_obligaciones(
                getattr(estudio, 'obligaciones_contratista', [])
            ),
            'obligaciones_contratante': self._parse_obligaciones(
                getattr(estudio, 'obligaciones_contratante', [])
            ),
            'forma_pago': getattr(estudio, 'forma_pago', ''),
            'requisitos_juridicos': getattr(estudio, 'requisitos_juridicos', ''),
            'requisitos_tecnicos': getattr(estudio, 'requisitos_tecnicos', ''),
            'requisitos_financieros': getattr(estudio, 'requisitos_financieros', ''),
            # Nuevos campos plantilla 20 secciones
            'lugar_ejecucion': getattr(estudio, 'lugar_ejecucion', ''),
            'idoneidad_contratista': getattr(estudio, 'idoneidad_contratista', ''),
            'clasificacion_unspsc': getattr(estudio, 'clasificacion_unspsc', []) or [],
            'contratos_referencia_secop': getattr(estudio, 'contratos_referencia_secop', []) or [],
            'requiere_garantias': bool(getattr(estudio, 'requiere_garantias', False)),
            'detalle_garantias': getattr(estudio, 'detalle_garantias', []) or [],
            'supervisor_nombre': getattr(estudio, 'supervisor_nombre', ''),
            'supervisor_cargo': getattr(estudio, 'supervisor_cargo', ''),
            # Lista de riesgos (soporta dict legado {riesgos: [...]} y lista directa)
            'analisis_riesgos': self._parse_riesgos(
                getattr(estudio, 'matriz_riesgos', None)
            ),
            'garantias_exigidas': getattr(estudio, 'detalle_garantias', []) or [],
            'funciones_supervisor': getattr(estudio, 'funciones_supervisor', ''),
            'normativa_adicional': getattr(estudio, 'normativa_adicional', []) or [],

            # Firmas
            'elaborado_por_nombre': _nombre_usuario(elaborado_por),
            'elaborado_por_cargo': getattr(elaborado_por, 'cargo', '') if elaborado_por else '',
            'aprobado_por': bool(aprobado_por),
            'aprobado_por_nombre': _nombre_usuario(aprobado_por),
            'aprobado_por_cargo': getattr(aprobado_por, 'cargo', '') if aprobado_por else '',
        }

    def _build_empresa_context(self, empresa) -> Dict[str, Any]:
        """Construye contexto completo de la empresa incluyendo tipo_entidad y es_eice."""
        # Tipo de entidad para documentos
        tipo_entidad = ''
        if hasattr(empresa, 'subtipo_entidad') and getattr(empresa, 'subtipo_entidad', ''):
            tipo_entidad = empresa.get_subtipo_entidad_display()
        elif hasattr(empresa, 'get_tipo_display'):
            tipo_entidad = empresa.get_tipo_display()

        # Departamento legible
        dept = ''
        if hasattr(empresa, 'get_departamento_display'):
            try:
                dept = empresa.get_departamento_display()
            except Exception:
                dept = getattr(empresa, 'departamento', '')
        else:
            dept = getattr(empresa, 'departamento', '')

        den_corta, den_contratante = _denominacion_entidad(empresa)

        return {
            'nit': getattr(empresa, 'nit', ''),
            'razon_social': (
                getattr(empresa, 'razon_social', '')
                or getattr(empresa, 'nombre', '')
            ),
            'nombre': getattr(empresa, 'nombre', ''),
            'direccion': getattr(empresa, 'direccion', ''),
            'telefono': getattr(empresa, 'telefono', ''),
            'email': getattr(empresa, 'email', ''),
            'ciudad': getattr(empresa, 'ciudad', ''),
            'departamento': dept,
            # Para documentos contractuales
            'tipo_entidad': tipo_entidad,
            'tipo': getattr(empresa, 'tipo', ''),
            'es_eice': bool(getattr(empresa, 'es_eice', False)),
            # Denominaciones para redacción multi-entidad (Alcaldía, Persenía, EICE, etc.)
            'denominacion_corta': den_corta,          # ej: 'la Alcaldía Municipal'
            'denominacion_contratante': den_contratante,  # ej: 'EL MUNICIPIO'
            'cargo_representante': getattr(empresa, 'cargo_representante', ''),
            'representante_legal': getattr(empresa, 'representante_legal', ''),
            # Específicos EICE
            'nuid': getattr(empresa, 'nuid', '') or '',
            'nups': getattr(empresa, 'nups', '') or '',
            'servicios': getattr(empresa, 'servicios', []) or [],
            'servicios_display': getattr(empresa, 'servicios_display', ''),
            # Régimen contractual multi-entidad
            'regimen_contractual': getattr(empresa, 'regimen_contractual', 'ESTATUTO_GENERAL'),
            'subtipo_entidad': getattr(empresa, 'subtipo_entidad', '') or '',
        }

    def _build_normas_context(
        self, empresa, tipo_contratacion: str, modalidad: str
    ) -> List[Dict[str, Any]]:
        """Normas contractuales aplicables al proceso (usadas en sección Fundamentos Jurídicos)."""
        try:
            from apps.contratacion.application.services.normativa_aplicable_service import (
                NormativaAplicableService,
            )
            normas = NormativaAplicableService().obtener(empresa, tipo_contratacion, modalidad)
            return [
                {
                    'codigo': n.codigo,
                    'titulo_corto': n.titulo_corto,
                    'descripcion': n.descripcion,
                    'cita_texto': n.cita_texto,
                    'personalizable': n.personalizable,
                }
                for n in normas
            ]
        except Exception:
            return []

    def _build_responsables_context(
        self, empresa, supervisor_beneficiario=None
    ) -> Dict[str, Any]:
        """Construye contexto de responsables: ordenador del gasto y supervisor."""
        representante = getattr(empresa, 'representante_legal', '') or ''
        cargo_rep = getattr(empresa, 'cargo_representante', '') or ''

        supervisor = None
        if supervisor_beneficiario:
            s_nombre = ''
            if hasattr(supervisor_beneficiario, 'nombre_completo'):
                s_nombre = supervisor_beneficiario.nombre_completo
            elif hasattr(supervisor_beneficiario, 'get_full_name'):
                s_nombre = supervisor_beneficiario.get_full_name()
            supervisor = {
                'nombre': s_nombre,
                'nombre_completo': s_nombre,
                'cargo': getattr(supervisor_beneficiario, 'cargo', ''),
                'identificacion': getattr(supervisor_beneficiario, 'numero_identificacion', ''),
                'tipo_identificacion': getattr(supervisor_beneficiario, 'tipo_identificacion', 'CC'),
            }

        return {
            'ordenador_gasto': {
                'nombre': representante,
                'cargo': cargo_rep,
                # La identificación del representante no está en Empresa;
                # se deja vacía por defecto (puede sobreescribirse en subclases)
                'identificacion': getattr(empresa, 'cc_representante', ''),
            },
            'supervisor': supervisor,
        }

    def _build_contrato_context(self, contrato) -> Dict[str, Any]:
        """Construye contexto del contrato con valores raw y derivados."""
        valor_total = contrato.valor_total
        valor_adiciones = getattr(contrato, 'valor_adiciones', Decimal('0'))
        valor_final = valor_total + valor_adiciones

        # Obligaciones: pueden ser texto libre o lista JSON
        obligaciones_contratista = self._parse_obligaciones(
            getattr(contrato, 'obligaciones_contratista', [])
        )
        obligaciones_contratante = self._parse_obligaciones(
            getattr(contrato, 'obligaciones_contratante', [])
        )

        return {
            'numero': contrato.numero_contrato,
            # Fechas raw para |fecha_larga filter
            'fecha_suscripcion': contrato.fecha_suscripcion,
            'fecha_inicio': contrato.fecha_inicio,
            'fecha_terminacion': contrato.fecha_terminacion,
            'lugar_suscripcion': (
                getattr(contrato, 'lugar_ejecucion', '')
                or getattr(contrato, 'empresa', None) and contrato.empresa.ciudad
                or ''
            ),
            'objeto': contrato.objeto_contractual,
            'alcance_actividades': getattr(contrato, 'alcance_actividades', ''),
            'tipo_contratacion': contrato.get_tipo_contratacion_display(),
            'modalidad_seleccion_display': (
                contrato.get_modalidad_seleccion_display()
                if hasattr(contrato, 'get_modalidad_seleccion_display')
                else ''
            ),
            # Valores Decimal raw para |moneda filter y comparaciones
            'valor_total': valor_total,
            'valor_total_letras': self.numero_a_letras(valor_total),
            'valor_anticipo': getattr(contrato, 'valor_anticipo', Decimal('0')),
            'valor_adiciones': valor_adiciones,
            'valor_adiciones_letras': self.numero_a_letras(valor_adiciones),
            'valor_final': valor_final,
            'valor_final_letras': self.numero_a_letras(valor_final),
            # Plazo
            'plazo_dias': contrato.plazo_dias,
            'plazo_meses': round(contrato.plazo_dias / 30, 1),
            # Estado
            'estado': contrato.get_estado_display(),
            'estado_display': contrato.get_estado_display(),
            # Obligaciones
            'obligaciones_contratista': obligaciones_contratista,
            'obligaciones_contratante': obligaciones_contratante,
            # Forma de pago
            'forma_pago_descripcion': getattr(contrato, 'forma_pago', '') or '',
            # Cuenta bancaria (opcional)
            'tipo_cuenta': getattr(contrato, 'tipo_cuenta', ''),
            'numero_cuenta': getattr(contrato, 'numero_cuenta', ''),
            'banco': getattr(contrato, 'banco', ''),
            # Prórrogas
            'prorrogas': getattr(contrato, 'prorrogas', []) or [],
            # Multas y cláusula penal (opcional)
            'multa_diaria_porcentaje': getattr(contrato, 'multa_diaria_porcentaje', '0.1'),
            'multa_maxima_porcentaje': getattr(contrato, 'multa_maxima_porcentaje', '10'),
            'clausula_penal_porcentaje': getattr(contrato, 'clausula_penal_porcentaje', '10'),
            'valor_clausula_penal': (
                valor_total * Decimal('0.1')
                if valor_total else Decimal('0')
            ),
            'limite_sin_garantia': getattr(
                contrato, 'limite_sin_garantia', Decimal('0')
            ),
        }

    def _build_beneficiario_context(self, beneficiario) -> Optional[Dict[str, Any]]:
        """Construye contexto del beneficiario (contratista/supervisor)."""
        if not beneficiario:
            return None

        return {
            'tipo_persona': getattr(beneficiario, 'tipo_persona', 'NATURAL'),
            'identificacion': getattr(beneficiario, 'numero_identificacion', ''),
            'tipo_identificacion': getattr(beneficiario, 'tipo_identificacion', 'CC'),
            'nombre_completo': getattr(beneficiario, 'nombre_completo', ''),
            'razon_social': getattr(beneficiario, 'razon_social', ''),
            'cargo': getattr(beneficiario, 'cargo', ''),
            'direccion': getattr(beneficiario, 'direccion', ''),
            'ciudad': getattr(beneficiario, 'ciudad', ''),
            'telefono': getattr(beneficiario, 'telefono', ''),
            'email': getattr(beneficiario, 'email', ''),
        }

    def _build_presupuestal_context(self, rp) -> Optional[Dict[str, Any]]:
        """Construye contexto presupuestal desde RP."""
        if not rp:
            return None

        cdp = getattr(rp, 'cdp', None)
        rubro_obj = getattr(rp, 'rubro', None) or (getattr(cdp, 'rubro', None) if cdp else None)
        rubro_codigo = ''
        rubro_desc = ''
        if rubro_obj:
            rubro_codigo = (
                getattr(rubro_obj, 'codigo', '')
                or getattr(rubro_obj, 'numero_rubro', '')
            )
            rubro_desc = (
                getattr(rubro_obj, 'descripcion', '')
                or getattr(rubro_obj, 'nombre', '')
            )

        return {
            'numero_rp': getattr(rp, 'numero_rp', ''),
            'numero_cdp': cdp.numero_cdp if cdp and hasattr(cdp, 'numero_cdp') else '',
            'valor_total': getattr(rp, 'valor_total', Decimal('0')),
            'tipo_pago_contraloria': getattr(rp, 'tipo_pago_contraloria', ''),
            'fuente_financiacion': getattr(rp, 'fuente_financiacion', ''),
            'rubro': rubro_codigo,
            'descripcion_rubro': rubro_desc,
        }

    def _build_presupuestal_context_from_cdp(self, cdp) -> Optional[Dict[str, Any]]:
        """Construye contexto presupuestal desde CDP (etapa pre-contractual)."""
        if not cdp:
            return None

        rubro_obj = getattr(cdp, 'rubro', None)
        rubro_codigo = ''
        rubro_desc = ''
        if rubro_obj:
            rubro_codigo = (
                getattr(rubro_obj, 'codigo', '')
                or getattr(rubro_obj, 'numero_rubro', '')
            )
            rubro_desc = (
                getattr(rubro_obj, 'descripcion', '')
                or getattr(rubro_obj, 'nombre', '')
            )

        return {
            'numero_cdp': getattr(cdp, 'numero_cdp', ''),
            'numero_rp': '',  # No disponible en etapa pre-contractual
            'valor_total': getattr(cdp, 'valor_total', Decimal('0')),
            'disponible': getattr(cdp, 'disponible', Decimal('0')),
            'tipo_pago_contraloria': getattr(cdp, 'tipo_pago_contraloria', ''),
            'fuente_financiacion': getattr(cdp, 'fuente_financiacion', ''),
            'rubro': rubro_codigo,
            'descripcion_rubro': rubro_desc,
        }

    def _build_cronograma_context(self, rp) -> List[Dict[str, Any]]:
        """Construye contexto del cronograma de pagos desde RP."""
        if not rp or not hasattr(rp, 'cronograma_pagos'):
            return []

        cronograma = []
        try:
            for cuota in rp.cronograma_pagos.all():
                cronograma.append({
                    'numero_cuota': getattr(cuota, 'numero_cuota', ''),
                    'concepto': getattr(cuota, 'concepto', ''),
                    # Decimal raw para |moneda filter
                    'valor': getattr(cuota, 'valor', Decimal('0')),
                    'porcentaje': getattr(cuota, 'porcentaje', ''),
                    # raw date para |fecha filter
                    'fecha_pago': getattr(cuota, 'fecha_pago_estimada', None),
                    'estado': getattr(cuota, 'estado', ''),
                    'requisitos': getattr(cuota, 'requisitos', []) or [],
                })
        except Exception:
            pass
        return cronograma

    def _build_garantias_context(self, contrato) -> List[Dict[str, Any]]:
        """Construye contexto de garantías."""
        garantias = []
        try:
            for garantia in contrato.garantias.all():
                fecha_inicio = getattr(garantia, 'fecha_expedicion', None)
                fecha_fin = getattr(garantia, 'fecha_vencimiento', None)
                vigencia = ''
                if fecha_inicio and fecha_fin:
                    vigencia = f"{fecha_inicio.strftime('%d/%m/%Y')} - {fecha_fin.strftime('%d/%m/%Y')}"

                garantias.append({
                    # Nombres usados en plantillas
                    'tipo': garantia.get_tipo_garantia_display(),
                    'tipo_garantia_display': garantia.get_tipo_garantia_display(),
                    'numero_poliza': getattr(garantia, 'numero_poliza', ''),
                    'aseguradora': getattr(garantia, 'aseguradora', ''),
                    # Decimal raw para |moneda filter
                    'valor': getattr(garantia, 'valor_asegurado', Decimal('0')),
                    'valor_asegurado': getattr(garantia, 'valor_asegurado', Decimal('0')),
                    # Porcentaje con y sin símbolo
                    'porcentaje': getattr(garantia, 'porcentaje', ''),
                    'porcentaje_cobertura': getattr(garantia, 'porcentaje', ''),
                    'vigencia': vigencia,
                    # Fechas raw para filtros
                    'fecha_expedicion': fecha_inicio,
                    'fecha_vencimiento': fecha_fin,
                })
        except Exception:
            pass
        return garantias

    def _build_metadata_context(
        self,
        vigencia=None,
        usuario_genera=None,
        tipo_documento: str = '',
    ) -> Dict[str, Any]:
        """Construye metadatos del documento."""
        ahora = datetime.now()

        # Vigencia fiscal display
        vigencia_display = ''
        if vigencia is not None:
            vigencia_display = str(getattr(vigencia, 'anio', '') or str(vigencia))

        return {
            # raw datetime para |fecha filter en templates
            'fecha_generacion': ahora,
            'hora_generacion': ahora.strftime('%H:%M:%S'),
            'version_sistema': '1.0',
            'version_plantilla': '1.0',
            'generado_por': 'GESPRECON - Sistema de Gestión Presupuestal y Contable',
            'vigencia': vigencia_display,
            'usuario_genera': str(usuario_genera) if usuario_genera else 'Sistema',
            'tipo_documento': tipo_documento,
        }

    # -------------------------------------------------------------------------
    # Helpers internos
    # -------------------------------------------------------------------------

    @staticmethod
    def _parse_riesgos(valor) -> List[Dict[str, Any]]:
        """
        Normaliza matriz_riesgos a lista de dicts para el template.
        Soporta:
        - None / {} / [] → []
        - Lista de dicts: la retorna directamente.
        - Dict con clave 'riesgos': extrae la lista.
        """
        if not valor:
            return []
        if isinstance(valor, list):
            return valor
        if isinstance(valor, dict):
            # Formato legado: {'riesgos': [...]} o dict plano
            riesgos = valor.get('riesgos', valor.get('items', []))
            if isinstance(riesgos, list):
                return riesgos
        return []

    @staticmethod
    def _parse_obligaciones(valor) -> List[str]:
        """
        Convierte un valor de obligaciones (str, list, None) a lista de strings.

        - Si ya es lista, la retorna directamente.
        - Si es string, divide por saltos de línea filtrando vacíos.
        - Ningún otro valor: retorna lista vacía.
        """
        if not valor:
            return []
        if isinstance(valor, list):
            return [str(item).strip() for item in valor if item]
        if isinstance(valor, str):
            lineas = [l.strip() for l in valor.splitlines() if l.strip()]
            return lineas if lineas else [valor]
        return []
