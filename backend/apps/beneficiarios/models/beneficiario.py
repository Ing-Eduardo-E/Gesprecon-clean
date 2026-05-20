"""
Modelo Beneficiario - GESPRECON
Gestión de proveedores, contratistas, empleados y responsables de documentos presupuestales
"""

from django.core.validators import EmailValidator, RegexValidator
from django.db import models

from apps.comun.models import CatalogoEntidad, Empresa


class TipoBeneficiario(models.TextChoices):
    """
    Tipos de beneficiarios para Gesprecon.

    Usados transversalmente por los módulos de:
    - Presupuestal (RP, OP, Compromisos)
    - Nómina (empleados, pensionados, entidades de SS)
    - Contratación (contratos, consorcios, ESAL, interventores)

    NOTA: Nunca eliminar un valor existente — los registros históricos
    quedarían sin tipo válido. Solo agregar nuevos tipos.
    """

    # --- Vinculados laboralmente ---
    EMPLEADO = "EMPLEADO", "Empleado"
    PENSIONADO = "PENSIONADO", "Pensionado"
    APRENDIZ = "APRENDIZ", "Aprendiz / Practicante"  # SENA / convenio de aprendizaje

    # --- Contratación externa ---
    CONTRATISTA = "CONTRATISTA", "Contratista"
    CONSORCIO_UNION_TEMPORAL = (
        "CONSORCIO_UNION_TEMPORAL",
        "Consorcio / Unión Temporal",
    )  # Art. 7 Ley 80
    ESAL = "ESAL", "Entidad Sin Ánimo de Lucro (ESAL)"  # Modalidad Art. 355 CN
    INTERVENTOR = "INTERVENTOR", "Interventor"  # Contrato de interventoría

    # --- Bienes y servicios ---
    PROVEEDOR = "PROVEEDOR", "Proveedor"
    PERSONA_NATURAL_INDEPENDIENTE = "PERSONA_NATURAL_INDEPENDIENTE", "Persona Natural Independiente"

    # --- Entidades ---
    ENTIDAD_PUBLICA = "ENTIDAD_PUBLICA", "Entidad Pública"
    ENTIDAD_SEGURIDAD_SOCIAL = (
        "ENTIDAD_SEGURIDAD_SOCIAL",
        "Entidad de Seguridad Social (EPS/AFP/ARL)",
    )
    ENTIDAD_FINANCIERA = (
        "ENTIDAD_FINANCIERA",
        "Entidad Financiera",
    )  # Bancos, cooperativas, libranzas

    # --- Transferencias ---
    BENEFICIARIO_TRANSFERENCIA = "BENEFICIARIO_TRANSFERENCIA", "Beneficiario Transferencia"

    # --- Genéricos ---
    TERCERO = "TERCERO", "Tercero"
    OTRO = "OTRO", "Otro"


# =============================================================================
# GRUPOS DE TIPOS POR MÓDULO
# Importar estas constantes en otros módulos en lugar de hardcodear strings.
# Esto centraliza la lógica de qué tipos son válidos en cada contexto.
# =============================================================================

#: Tipos válidos como CONTRATISTA en el módulo Contratación
TIPOS_CONTRATISTA = {
    TipoBeneficiario.CONTRATISTA,
    TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
    TipoBeneficiario.ESAL,
    TipoBeneficiario.INTERVENTOR,
    TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE,
    TipoBeneficiario.PROVEEDOR,
    TipoBeneficiario.ENTIDAD_PUBLICA,
}

#: Tipos válidos como SUPERVISOR de contrato (deben ser funcionarios internos)
TIPOS_SUPERVISOR = {
    TipoBeneficiario.EMPLEADO,
}

#: Tipos válidos en el módulo Nómina
TIPOS_NOMINA = {
    TipoBeneficiario.EMPLEADO,
    TipoBeneficiario.PENSIONADO,
    TipoBeneficiario.APRENDIZ,
    TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
    TipoBeneficiario.ENTIDAD_FINANCIERA,
}

#: Tipos que generan pago de aportes de seguridad social
TIPOS_ENTIDAD_SS = {
    TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
}


class ClaseEmpleado(models.TextChoices):
    """Clase de vinculación laboral (aplica solo a tipo_beneficiario=EMPLEADO)"""

    CARRERA_ADMINISTRATIVA = "CARRERA_ADMINISTRATIVA", "Carrera Administrativa"
    LIBRE_NOMBRAMIENTO = "LIBRE_NOMBRAMIENTO", "Libre Nombramiento y Remoción"
    PLANTA_TEMPORAL = "PLANTA_TEMPORAL", "Planta Temporal"
    PROVISIONAL = "PROVISIONAL", "Provisional"
    TRABAJADOR_OFICIAL = "TRABAJADOR_OFICIAL", "Trabajador Oficial"
    CONTRATO_TERMINO_INDEFINIDO = "CONTRATO_TERMINO_INDEFINIDO", "Contrato Término Indefinido"
    CONTRATO_TERMINO_FIJO = "CONTRATO_TERMINO_FIJO", "Contrato Término Fijo"
    OTRO = "OTRO", "Otro"


class TipoIdentificacion(models.TextChoices):
    """Tipos de identificación según normativa colombiana"""

    CC = "CC", "Cédula de Ciudadanía"
    CE = "CE", "Cédula de Extranjería"
    NIT = "NIT", "Número de Identificación Tributaria"
    PASAPORTE = "PASAPORTE", "Pasaporte"
    TI = "TI", "Tarjeta de Identidad"
    RC = "RC", "Registro Civil"
    NUIP = "NUIP", "Número Único de Identificación Personal"
    CD = "CD", "Carné Diplomático"
    SC = "SC", "Salvoconducto"
    PR = "PR", "Pasaporte de la República de Colombia"
    PPT = "PPT", "Permiso por Protección Temporal"
    PEP = "PEP", "Permiso Especial de Permanencia"


class TipoPersona(models.TextChoices):
    """Tipos de persona"""

    NATURAL = "NATURAL", "Persona Natural"
    JURIDICA = "JURIDICA", "Persona Jurídica"


class EstadoBeneficiario(models.TextChoices):
    """Estados del beneficiario"""

    ACTIVO = "ACTIVO", "Activo"
    INACTIVO = "INACTIVO", "Inactivo"
    BLOQUEADO = "BLOQUEADO", "Bloqueado"


class Beneficiario(models.Model):
    """
    Modelo principal para beneficiarios de recursos públicos
    Basado en especificaciones de documentos presupuestales colombianos

    Incluye proveedores, contratistas, empleados y responsables de documentos
    """

    # ===== MULTI-TENANT =====
    empresa = models.ForeignKey(
        Empresa, on_delete=models.CASCADE, related_name="beneficiarios", verbose_name="Empresa"
    )

    # ===== TIPO Y CLASIFICACIÓN =====
    tipo_beneficiario = models.CharField(
        max_length=50, choices=TipoBeneficiario.choices, verbose_name="Tipo de beneficiario"
    )
    tipo_persona = models.CharField(
        max_length=20, choices=TipoPersona.choices, verbose_name="Tipo de persona"
    )

    # ===== IDENTIFICACIÓN =====
    tipo_identificacion = models.CharField(
        max_length=20, choices=TipoIdentificacion.choices, verbose_name="Tipo de identificación"
    )
    numero_identificacion = models.CharField(
        max_length=50,
        validators=[RegexValidator(r"^[0-9A-Z-]+$", "Solo números, letras mayúsculas y guiones")],
        verbose_name="Número de identificación",
    )

    # ===== NOMBRES (PERSONA NATURAL) =====
    primer_nombre = models.CharField(
        max_length=50,
        blank=True,  # Permitir vacío (solo obligatorio para persona NATURAL)
        default="",
        verbose_name="Primer nombre",
    )
    segundo_nombre = models.CharField(
        max_length=50, blank=True, null=True, verbose_name="Segundo nombre"
    )
    primer_apellido = models.CharField(
        max_length=50,
        blank=True,  # Permitir vacío (solo obligatorio para persona NATURAL)
        default="",
        verbose_name="Primer apellido",
    )
    segundo_apellido = models.CharField(
        max_length=50, blank=True, null=True, verbose_name="Segundo apellido"
    )

    # ===== RAZÓN SOCIAL (PERSONA JURÍDICA) =====
    razon_social = models.CharField(
        max_length=200, blank=True, null=True, verbose_name="Razón social"
    )

    # ===== 🏠 DIRECCIÓN (OBLIGATORIO) =====
    direccion = models.CharField(
        max_length=200,
        verbose_name="Dirección",
        help_text="Dirección completa del beneficiario (obligatorio)",
    )

    # ===== UBICACIÓN GEOGRÁFICA =====
    ciudad = models.CharField(max_length=100, blank=True, null=True, verbose_name="Ciudad")
    departamento = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="Departamento"
    )

    # ===== CONTACTO =====
    telefono = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        validators=[RegexValidator(r"^[\d\s\+\-\(\)]+$", "Formato de teléfono inválido")],
        verbose_name="Teléfono",
    )
    celular = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        validators=[RegexValidator(r"^[\d\s\+\-\(\)]+$", "Formato de celular inválido")],
        verbose_name="Celular",
    )
    email = models.EmailField(
        max_length=100,
        blank=True,
        null=True,
        validators=[EmailValidator(message="Email inválido")],
        verbose_name="Correo electrónico",
    )

    # ===== INFORMACIÓN ADICIONAL =====
    cargo = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Cargo",
        help_text="Cargo del beneficiario (para funcionarios/responsables)",
    )

    # Clase de vinculación laboral (solo para EMPLEADO)
    clase_empleado = models.CharField(
        max_length=30,
        choices=ClaseEmpleado.choices,
        blank=True,
        null=True,
        verbose_name="Clase de vinculación",
        help_text="Tipo de vinculación laboral (solo aplica para empleados)",
    )

    # Nuevos campos para Nómina / Empleados
    fecha_nacimiento = models.DateField(null=True, blank=True, verbose_name="Fecha de nacimiento")
    genero = models.CharField(
        max_length=20,
        choices=[("M", "Masculino"), ("F", "Femenino"), ("O", "Otro")],
        null=True,
        blank=True,
        verbose_name="Género",
    )

    # Datos de pago / Banco
    metodo_pago = models.CharField(
        max_length=30,
        choices=[("TRANSFERENCIA", "Transferencia"), ("EFECTIVO", "Efectivo")],
        default="TRANSFERENCIA",
        verbose_name="Método de pago",
    )
    banco = models.ForeignKey(
        CatalogoEntidad,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={"tipo": "BANCO"},
        verbose_name="Banco",
    )
    tipo_cuenta = models.CharField(
        max_length=30,
        choices=[("AHORROS", "Ahorros"), ("CORRIENTE", "Corriente")],
        default="AHORROS",
        verbose_name="Tipo de cuenta",
    )
    numero_cuenta = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="Número de cuenta"
    )

    # Contacto de Emergencia
    contacto_emergencia_nombre = models.CharField(
        max_length=200, blank=True, null=True, verbose_name="Nombre contacto emergencia"
    )
    contacto_emergencia_telefono = models.CharField(
        max_length=50, blank=True, null=True, verbose_name="Teléfono contacto emergencia"
    )

    # ===== ESTADO =====
    estado = models.CharField(
        max_length=20,
        choices=EstadoBeneficiario.choices,
        default=EstadoBeneficiario.ACTIVO,
        verbose_name="Estado",
    )

    # ===== AUDITORÍA =====
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Fecha de actualización")
    created_by = models.CharField(max_length=100, verbose_name="Creado por")
    updated_by = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="Actualizado por"
    )

    class Meta:
        db_table = "beneficiarios_beneficiario"
        verbose_name = "Beneficiario"
        verbose_name_plural = "Beneficiarios"
        ordering = ["primer_apellido", "primer_nombre", "razon_social"]
        unique_together = [["empresa", "numero_identificacion"]]
        indexes = [
            models.Index(fields=["empresa", "estado"]),
            models.Index(fields=["empresa", "tipo_beneficiario"]),
            models.Index(fields=["numero_identificacion"]),
        ]

    def __str__(self):
        return self.nombre_completo

    @property
    def nombre_completo(self):
        """
        Retorna el nombre completo según el tipo de persona
        """
        if self.tipo_persona == TipoPersona.JURIDICA:
            return self.razon_social or f"NIT {self.numero_identificacion}"

        # Persona Natural
        nombres = [self.primer_nombre, self.segundo_nombre or ""]
        apellidos = [self.primer_apellido, self.segundo_apellido or ""]
        return " ".join(nombres + apellidos).strip().replace("  ", " ")

    @property
    def puede_ser_responsable(self):
        """
        Determina si el beneficiario puede ser responsable de documentos
        """
        return (
            self.estado == EstadoBeneficiario.ACTIVO
            and self.tipo_beneficiario == TipoBeneficiario.EMPLEADO
        )

    @property
    def tenant_id(self) -> int | None:
        """
        Alias del identificador de tenant (== ``empresa_id``).

        Introducido en F3.6.1 para alinear el lenguaje con el ecosistema
        de microservicios sin migrar la BD. NO crear FK ni columna nueva.
        """
        return self.empresa_id

    def clean_fields(self, exclude=None):
        """
        Normalizar (F3.6.1) antes de que corran los validators de campo.

        El orden de Django en ``full_clean()`` es:
            1. clean_fields()   ← validators a nivel campo (regex, EmailValidator)
            2. clean()          ← validaciones de modelo (delegadas al dominio)
            3. validate_unique()

        Si no normalizamos en (1), inputs como ``1.234.567`` rompen el regex
        de ``numero_identificacion`` antes de llegar al dominio.
        """
        from apps.beneficiarios.domain.rules import aplicar_normalizacion

        aplicar_normalizacion(self)
        super().clean_fields(exclude=exclude)

    def clean(self):
        """
        Validaciones del modelo — delegadas al dominio (F3.6.1).

        Toda la lógica de normalización y reglas de negocio vive en
        ``apps.beneficiarios.domain.rules.validador_beneficiario``.
        Aquí solo invocamos el punto de entrada.
        """
        super().clean()
        # Importación local para evitar import circular en el arranque
        # del módulo (el dominio importa el modelo).
        from apps.beneficiarios.domain.rules import validar_beneficiario

        validar_beneficiario(self)

    def save(self, *args, **kwargs):
        """
        Sobrescribir save para normalizar (F3.6.1) y validar.
        """
        self.full_clean()
        super().save(*args, **kwargs)
