"""
Value Objects para Vigencias Futuras Presupuestales
Basado en Ley 819 de 2003 - Artículo 10 y Decreto 111 de 1996

Las vigencias futuras autorizan compromisos presupuestales que trascienden
la vigencia fiscal en curso. Se clasifican en Ordinarias (aprobadas por CONFIS)
y Excepcionales (aprobadas por Concejo/Junta Directiva).
"""
from django.db import models


class TipoVigenciaFutura(models.TextChoices):
    """
    Tipos de Vigencia Futura según Ley 819/2003

    ORDINARIA: Requiere aprobación del CONFIS (Art. 10 Ley 819/2003).
               Aplica cuando la ejecución inicia en la vigencia en curso.
    EXCEPCIONAL: Requiere aprobación del Concejo/Junta Directiva (Art. 11 Ley 819/2003).
                 Aplica para obras de infraestructura, energía, comunicaciones, etc.
    """
    ORDINARIA = 'ORDINARIA', 'Vigencia Futura Ordinaria'
    EXCEPCIONAL = 'EXCEPCIONAL', 'Vigencia Futura Excepcional'


class EstadoVigenciaFutura(models.TextChoices):
    """
    Estados del ciclo de vida de una autorización de Vigencia Futura

    Flujo: SOLICITADA → APROBADA → COMPROMETIDA → EJECUTADA
                                  → CADUCADA (sin RP al 31 dic)
           SOLICITADA/APROBADA → ANULADA
    """
    SOLICITADA = 'SOLICITADA', 'Solicitada'
    APROBADA = 'APROBADA', 'Aprobada'
    COMPROMETIDA = 'COMPROMETIDA', 'Comprometida'  # RP expedido
    EJECUTADA = 'EJECUTADA', 'Ejecutada'  # Totalmente ejecutada
    ANULADA = 'ANULADA', 'Anulada'
    CADUCADA = 'CADUCADA', 'Caducada'  # Expiró el 31 dic sin RP


class OrganismoAprobador(models.TextChoices):
    """
    Organismos autorizados para aprobar vigencias futuras

    CONFIS: Aprueba vigencias futuras ordinarias (Art. 10 Ley 819/2003)
    CONCEJO: Aprueba vigencias futuras excepcionales en entidades territoriales
    JUNTA_DIRECTIVA: Aprueba vigencias futuras excepcionales en EICE
    """
    CONFIS = 'CONFIS', 'CONFIS Municipal/Departamental'
    CONCEJO = 'CONCEJO', 'Concejo Municipal/Asamblea'
    JUNTA_DIRECTIVA = 'JUNTA_DIRECTIVA', 'Junta Directiva (EICE)'
