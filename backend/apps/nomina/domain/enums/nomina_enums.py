from django.db import models


class EstadoNomina(models.TextChoices):
    BORRADOR = 'BORRADOR', 'Borrador'
    CALCULADO = 'CALCULADO', 'Calculado'
    APROBADO = 'APROBADO', 'Aprobado'
    PAGADO = 'PAGADO', 'Pagado'
    ANULADO = 'ANULADO', 'Anulado'
    CERRADO = 'cerrado', 'Cerrado'


class TipoContratoEmpleado(models.TextChoices):
    TERMINO_FIJO = 'TERMINO_FIJO', 'Término Fijo'
    TERMINO_INDEFINIDO = 'TERMINO_INDEFINIDO', 'Término Indefinido'
    OBRA_LABOR = 'OBRA_LABOR', 'Obra o Labor'
    APRENDIZAJE = 'APRENDIZAJE', 'Aprendizaje'
    PASANTIA = 'PASANTIA', 'Pasantía'
    PROVISIONAL = 'PROVISIONAL', 'Provisional'
    LIBRE_NOMBRAMIENTO = 'LIBRE_NOMBRAMIENTO', 'Libre Nombramiento y Remoción'
    CARRERA_ADMINISTRATIVA = 'CARRERA_ADMINISTRATIVA', 'Carrera Administrativa'


class ClaseRiesgoARL(models.TextChoices):
    CLASE_I = 'I', 'Clase I (0.522%)'
    CLASE_II = 'II', 'Clase II (1.044%)'
    CLASE_III = 'III', 'Clase III (2.436%)'
    CLASE_IV = 'IV', 'Clase IV (4.350%)'
    CLASE_V = 'V', 'Clase V (6.960%)'


class TipoSalario(models.TextChoices):
    ORDINARIO = 'ORDINARIO', 'Salario Ordinario'
    INTEGRAL = 'INTEGRAL', 'Salario Integral'


class TipoNovedad(models.TextChoices):
    # === VINCULACIÓN Y RETIRO ===
    INGRESO = 'INGRESO', 'Ingreso'
    RETIRO = 'RETIRO', 'Retiro'
    TRASLADO_CARGO = 'TRASLADO_CARGO', 'Traslado de Cargo'
    ENCARGO = 'ENCARGO', 'Encargo'
    ASCENSO = 'ASCENSO', 'Ascenso'
    NOMBRAMIENTO = 'NOMBRAMIENTO', 'Nombramiento'

    # === INCAPACIDADES ===
    INCAPACIDAD_EG = 'IEG', 'Incapacidad Enfermedad General'
    INCAPACIDAD_AT = 'IAT', 'Incapacidad Accidente de Trabajo'
    INCAPACIDAD_EL = 'IEL', 'Incapacidad Enfermedad Laboral'

    # === LICENCIAS ===
    LICENCIA_MATERNIDAD = 'LMA', 'Licencia Maternidad'
    LICENCIA_PATERNIDAD = 'LPA', 'Licencia Paternidad'
    LICENCIA_LUTO = 'LLU', 'Licencia de Luto'
    LICENCIA_CALAMIDAD = 'LCA', 'Licencia por Calamidad'
    LICENCIA_NO_REMUNERADA = 'LNR', 'Licencia No Remunerada'
    LICENCIA_REMUNERADA = 'LRE', 'Licencia Remunerada'

    # === OTROS AUSENTISMOS ===
    VACACIONES = 'VAC', 'Vacaciones'
    VACACIONES_COMPENSADAS = 'VAC_COM', 'Vacaciones Compensadas'
    PERMISO = 'PER', 'Permiso'
    SUSPENSION = 'SUS', 'Suspensión Disciplinaria'
    HUELGA = 'HUE', 'Huelga'

    # === HORAS EXTRAS Y RECARGOS ===
    HORA_EXTRA_DIURNA = 'HED', 'Hora Extra Diurna'
    HORA_EXTRA_NOCTURNA = 'HEN', 'Hora Extra Nocturna'
    HORA_EXTRA_DOM_DIURNA = 'HEDD', 'Hora Extra Dominical Diurna'
    HORA_EXTRA_DOM_NOCTURNA = 'HEDN', 'Hora Extra Dominical Nocturna'
    RECARGO_NOCTURNO = 'RN', 'Recargo Nocturno'
    RECARGO_DOM_FESTIVO = 'RDF', 'Recargo Dominical/Festivo'

    # === DEVENGOS ADICIONALES ===
    COMISIONES = 'COM', 'Comisiones'
    BONIFICACIONES = 'BON', 'Bonificaciones'
    PRIMA_TECNICA = 'PRI_TEC', 'Prima Técnica'
    BONIFICACION_SERVICIOS = 'BON_SER', 'Bonificación por Servicios'
    PUNTOS_SALARIALES = 'PUN_SAL', 'Puntos Salariales'
    VIATICOS_NO_CONST = 'VIA', 'Viáticos No Constitutivos'
    AUXILIO_CONECTIVIDAD = 'AUX_CON', 'Auxilio de Conectividad'
    AUXILIO_ALIMENTACION = 'AUX_ALI', 'Auxilio de Alimentación'
    OTROS_DEVENGADOS = 'OTR_DEV', 'Otros Devengados'

    # === EMBARGOS ===
    EMBARGO_ALIMENTOS = 'EMB_ALI', 'Embargo por Alimentos'
    EMBARGO_COOPERATIVA = 'EMB_COO', 'Embargo Cooperativa'
    EMBARGO_CIVIL = 'EMB_JUD', 'Embargo Civil/Judicial'

    # === LIBRANZAS ===
    LIBRANZA = 'LIB', 'Libranza'
    LIBRANZA_VIVIENDA = 'LIB_VIV', 'Libranza Vivienda'
    LIBRANZA_EDUCACION = 'LIB_EDU', 'Libranza Educación'
    LIBRANZA_COOPERATIVA = 'LIB_COO', 'Libranza Cooperativa'
    LIBRANZA_VEHICULO = 'LIB_VEH', 'Libranza Vehículo'
    LIBRANZA_LIBRE_INVERSION = 'LIB_LIB', 'Libranza Libre Inversión'

    # === OTRAS DEDUCCIONES ===
    PRESTAMO_EMPRESA = 'PRE', 'Préstamo Empresa'
    ANTICIPO = 'ANT', 'Anticipo'
    DEUDA_EMPRESA = 'DEU', 'Deuda Empresa'
    REINTEGRO_VALORES = 'REI', 'Reintegro de Valores'
    AFC = 'AFC', 'Cuenta AFC'
    AVP = 'AVP', 'Aporte Voluntario Pensión'
    SINDICATO = 'SIN', 'Cuota Sindical'
    FONDO_EMPLEADOS = 'FDE', 'Fondo de Empleados'
    SANCION_DISCIPLINARIA = 'SAN', 'Sanción Disciplinaria'
    DEDUCCION_VIVIENDA = 'DED_VIV', 'Deducción Vivienda'
    DEDUCCION_SALUD = 'DED_SAL', 'Deducción Salud Prepagada'
    DEDUCCION_DEPENDIENTES = 'DED_DEP', 'Deducción Dependientes'
    DESCUENTO_EDUCACION = 'EDU', 'Descuento Educación'
    OTROS_DESCUENTOS = 'OTR_DED', 'Otros Descuentos'

    # === CAMBIOS ADMINISTRATIVOS ===
    CAMBIO_EPS = 'CAMBIO_EPS', 'Cambio de EPS'
    CAMBIO_AFP = 'CAMBIO_AFP', 'Cambio de AFP'
    CAMBIO_CESANTIAS = 'CAMBIO_CESANTIAS', 'Cambio Fondo Cesantías'
    CAMBIO_CUENTA = 'CAMBIO_CUENTA', 'Cambio Cuenta Bancaria'
    CAMBIO_SALARIO = 'CAMBIO_SALARIO', 'Cambio de Salario'
    CAMBIO_CENTRO_COSTOS = 'CAMBIO_CC', 'Cambio Centro de Costos'


class CategoriaNovedad(models.TextChoices):
    VINCULACION = 'VINCULACION', 'Vinculación'
    AUSENTISMO = 'AUSENTISMO', 'Ausentismo'
    DEVENGO = 'DEVENGO', 'Devengo'
    DEDUCCION = 'DEDUCCION', 'Deducción'
    ADMINISTRATIVO = 'ADMINISTRATIVO', 'Administrativo'


class ClasificacionOperativa(models.TextChoices):
    FIJA = 'FIJA', 'Fija (se repite cada período)'
    TEMPORAL = 'TEMPORAL', 'Temporal (ocurre una vez)'
    POR_CUOTAS = 'POR_CUOTAS', 'Por Cuotas'


class FrecuenciaNovedad(models.TextChoices):
    UNICA = 'UNICA', 'Única'
    QUINCENAL = 'QUINCENAL', 'Quincenal'
    MENSUAL = 'MENSUAL', 'Mensual'
    SEMESTRAL = 'SEMESTRAL', 'Semestral'
    ANUAL = 'ANUAL', 'Anual'


class EstadoNovedad(models.TextChoices):
    PENDIENTE = 'PENDIENTE', 'Pendiente'
    ACTIVA = 'ACTIVA', 'Activa'
    PAUSADA = 'PAUSADA', 'Pausada'
    TERMINADA = 'TERMINADA', 'Terminada'
    CANCELADA = 'CANCELADA', 'Cancelada'
    RECHAZADA = 'RECHAZADA', 'Rechazada'


class TipoHoraExtra(models.TextChoices):
    HED = 'HED', 'Hora Extra Diurna (25%)'
    HEN = 'HEN', 'Hora Extra Nocturna (75%)'
    HEDD = 'HEDD', 'Hora Extra Dominical Diurna (100%)'
    HEDN = 'HEDN', 'Hora Extra Dominical Nocturna (150%)'
    RN = 'RN', 'Recargo Nocturno (35%)'
    RDF = 'RDF', 'Recargo Dominical/Festivo (75%)'


class TipoIncapacidad(models.TextChoices):
    ENFERMEDAD_GENERAL = 'EG', 'Enfermedad General'
    ACCIDENTE_TRABAJO = 'AT', 'Accidente de Trabajo'
    ENFERMEDAD_LABORAL = 'EL', 'Enfermedad Laboral'


class TipoLicencia(models.TextChoices):
    MATERNIDAD = 'MATERNIDAD', 'Maternidad'
    PATERNIDAD = 'PATERNIDAD', 'Paternidad'
    LUTO = 'LUTO', 'Luto'
    CALAMIDAD = 'CALAMIDAD', 'Calamidad Doméstica'
    NO_REMUNERADA = 'NO_REMUNERADA', 'No Remunerada'
    REMUNERADA = 'REMUNERADA', 'Remunerada'


class MotivoRetiro(models.TextChoices):
    RENUNCIA_VOLUNTARIA = 'RENUNCIA', 'Renuncia Voluntaria'
    JUSTA_CAUSA = 'JUSTA_CAUSA', 'Terminación Justa Causa'
    SIN_JUSTA_CAUSA = 'SIN_JUSTA_CAUSA', 'Terminación Sin Justa Causa'
    FIN_CONTRATO_FIJO = 'FIN_CONTRATO', 'Fin Contrato Término Fijo'
    MUTUO_ACUERDO = 'MUTUO_ACUERDO', 'Mutuo Acuerdo'
    MUERTE = 'MUERTE', 'Muerte'
    PENSION = 'PENSION', 'Pensión'
    SUPRESION_CARGO = 'SUPRESION', 'Supresión del Cargo'


class EstadoLiquidacionContrato(models.TextChoices):
    BORRADOR = 'BORRADOR', 'Borrador'
    CALCULADA = 'CALCULADA', 'Calculada'
    APROBADA = 'APROBADA', 'Aprobada'
    PAGADA = 'PAGADA', 'Pagada'


class TipoRetroactivo(models.TextChoices):
    INCREMENTO_SALARIAL = 'INCREMENTO_SALARIAL', 'Incremento Salarial'
    ACTO_ADMINISTRATIVO = 'ACTO_ADMINISTRATIVO', 'Acto Administrativo'
    CORRECCION = 'CORRECCION', 'Corrección'


class EstadoRetroactivo(models.TextChoices):
    PENDIENTE = 'PENDIENTE', 'Pendiente'
    CALCULADO = 'CALCULADO', 'Calculado'
    APROBADO = 'APROBADO', 'Aprobado'
    INCLUIDO_NOMINA = 'INCLUIDO_NOMINA', 'Incluido en Nómina'


class TipoPrestacion(models.TextChoices):
    CESANTIAS = 'CESANTIAS', 'Cesantías'
    INTERESES_CESANTIAS = 'INTERESES_CESANTIAS', 'Intereses sobre Cesantías'
    PRIMA_SERVICIOS = 'PRIMA_SERVICIOS', 'Prima de Servicios'
    VACACIONES = 'VACACIONES', 'Vacaciones'
    PRIMA_NAVIDAD = 'PRIMA_NAVIDAD', 'Prima de Navidad'
    PRIMA_VACACIONES = 'PRIMA_VACACIONES', 'Prima de Vacaciones'
    BONIFICACION_SERVICIOS = 'BONIFICACION_SERVICIOS', 'Bonificación por Servicios'
    BONIFICACION_RECREACION = 'BONIFICACION_RECREACION', 'Bonificación de Recreación'


class EstadoAlerta(models.TextChoices):
    ACTIVA = 'ACTIVA', 'Activa'
    LEIDA = 'LEIDA', 'Leída'
    RESUELTA = 'RESUELTA', 'Resuelta'


class TipoAlerta(models.TextChoices):
    CONTRATO_POR_VENCER = 'CONTRATO_VENCER', 'Contrato por Vencer'
    PRESTACIONES_PENDIENTES = 'PREST_PENDIENTE', 'Prestaciones Pendientes'
    NOVEDAD_SIN_APROBAR = 'NOV_SIN_APROBAR', 'Novedad sin Aprobar'
    PERIODO_ABIERTO = 'PERIODO_ABIERTO', 'Periodo Abierto'
    DOCUMENTO_VENCIDO = 'DOC_VENCIDO', 'Documento Vencido'
    SALARIO_MINIMO = 'SALARIO_MIN', 'Salario por debajo del mínimo'
    PILA_PENDIENTE = 'PILA_PEND', 'PILA Pendiente de Pago'


class TipoDocumentoNominaElectronica(models.TextChoices):
    NOMINA_INDIVIDUAL = '102', 'Nómina Individual (102)'
    NOTA_AJUSTE = '103', 'Nota de Ajuste (103)'


class EstadoDocumentoNominaElectronica(models.TextChoices):
    PENDIENTE = 'PENDIENTE', 'Pendiente'
    GENERADO = 'GENERADO', 'Generado'
    ENVIADO = 'ENVIADO', 'Enviado'
    ACEPTADO = 'ACEPTADO', 'Aceptado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'
    ERROR = 'ERROR', 'Error'


class PeriodicidadPago(models.TextChoices):
    QUINCENAL = 'QUINCENAL', 'Quincenal'
    MENSUAL = 'MENSUAL', 'Mensual'


class TipoGastoNomina(models.TextChoices):
    SALARIOS_BASICOS = 'SALARIOS_BASICOS', 'Salarios Básicos'
    PRESTACIONES_SOCIALES = 'PRESTACIONES_SOCIALES', 'Prestaciones Sociales'
    PARAFISCALES = 'PARAFISCALES', 'Aportes Parafiscales'
    SEGURIDAD_SOCIAL = 'SEGURIDAD_SOCIAL', 'Seguridad Social Patronal'
    OTROS = 'OTROS', 'Otros Gastos'


class CategoriaConcepto(models.TextChoices):
    SALARIO_BASICO = 'SALARIO_BASICO', 'Salario Básico'
    AUXILIO_TRANSPORTE = 'AUXILIO_TRANSPORTE', 'Auxilio de Transporte'
    HORAS_EXTRAS = 'HORAS_EXTRAS', 'Horas Extras y Recargos'
    COMISIONES = 'COMISIONES', 'Comisiones'
    BONIFICACIONES = 'BONIFICACIONES', 'Bonificaciones'
    INCAPACIDADES = 'INCAPACIDADES', 'Incapacidades'
    LICENCIAS = 'LICENCIAS', 'Licencias'
    VACACIONES = 'VACACIONES', 'Vacaciones'
    SEGURIDAD_SOCIAL_EMPLEADO = 'SS_EMPLEADO', 'Seguridad Social Empleado'
    SEGURIDAD_SOCIAL_PATRON = 'SS_PATRON', 'Seguridad Social Patrono'
    PARAFISCALES = 'PARAFISCALES', 'Aportes Parafiscales'
    RETENCION_FUENTE = 'RETENCION', 'Retención en la Fuente'
    EMBARGOS = 'EMBARGOS', 'Embargos'
    LIBRANZAS = 'LIBRANZAS', 'Libranzas'
    PROVISIONES = 'PROVISIONES', 'Provisiones'
    PRESTACIONES = 'PRESTACIONES', 'Prestaciones Sociales'
    OTROS = 'OTROS', 'Otros'


class EstadoParametros(models.TextChoices):
    ABIERTA = 'ABIERTA', 'Abierta'
    CERRADA = 'CERRADA', 'Cerrada'


class TipoFestivo(models.TextChoices):
    NACIONAL = 'NACIONAL', 'Nacional'
    REGIONAL = 'REGIONAL', 'Regional'


class TipoDocumentoEmpleado(models.TextChoices):
    CONTRATO = 'CONTRATO', 'Contrato'
    CEDULA = 'CEDULA', 'Cédula'
    CERTIFICACION = 'CERTIFICACION', 'Certificación'
    ACTO_ADMINISTRATIVO = 'ACTO_ADMIN', 'Acto Administrativo'
    OTRO = 'OTRO', 'Otro'
