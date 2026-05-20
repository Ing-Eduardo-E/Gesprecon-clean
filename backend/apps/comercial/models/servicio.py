from django.db import models

class ServicioPublico(models.TextChoices):
    ACUEDUCTO = 'ACUEDUCTO', 'Acueducto'
    ALCANTARILLADO = 'ALCANTARILLADO', 'Alcantarillado'
    ASEO = 'ASEO', 'Aseo'
