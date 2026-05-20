"""
CATÁLOGOS PRECARGADOS PARA NÓMINA COLOMBIA
Sistema de Gestión de Nómina para Entidades Públicas

Replicado de: temp_nomina_repo/shared/constants.ts
"""
from dataclasses import dataclass


@dataclass
class CatalogoItem:
    """Item genérico de catálogo"""
    codigo: str
    nombre: str


# ============================================
# CATÁLOGO DE EPS
# ============================================

CATALOGO_EPS: list[CatalogoItem] = [
    CatalogoItem(codigo='EPS001', nombre='Sura EPS'),
    CatalogoItem(codigo='EPS002', nombre='Nueva EPS'),
    CatalogoItem(codigo='EPS003', nombre='Sanitas'),
    CatalogoItem(codigo='EPS004', nombre='Compensar EPS'),
    CatalogoItem(codigo='EPS005', nombre='Famisanar'),
    CatalogoItem(codigo='EPS006', nombre='Salud Total'),
    CatalogoItem(codigo='EPS007', nombre='Coosalud'),
    CatalogoItem(codigo='EPS008', nombre='Mutual Ser'),
    CatalogoItem(codigo='EPS009', nombre='Aliansalud'),
    CatalogoItem(codigo='EPS010', nombre='Capital Salud'),
    CatalogoItem(codigo='EPS011', nombre='Savia Salud'),
    CatalogoItem(codigo='EPS012', nombre='Comfenalco Valle'),
    CatalogoItem(codigo='EPS013', nombre='Asmet Salud'),
    CatalogoItem(codigo='EPS014', nombre='Emssanar'),
    CatalogoItem(codigo='EPS015', nombre='Cajacopi'),
    CatalogoItem(codigo='EPS016', nombre='Servicio Occidental de Salud'),
    CatalogoItem(codigo='EPS017', nombre='EPS del Río'),
    CatalogoItem(codigo='EPS018', nombre='San Francisco de Asís'),
    CatalogoItem(codigo='EPS019', nombre='Ecooper EPS'),
    CatalogoItem(codigo='EPS020', nombre='Fospem'),
    CatalogoItem(codigo='EPS021', nombre='EPS Farsal'),
    CatalogoItem(codigo='EPS022', nombre='EPS Guaviare'),
    CatalogoItem(codigo='EPS023', nombre='EPS Ibagué'),
    CatalogoItem(codigo='EPS024', nombre='Cajanal EPS'),
    CatalogoItem(codigo='EPS025', nombre='EPS Saludco'),
    CatalogoItem(codigo='EPS026', nombre='Medefusión'),
    CatalogoItem(codigo='EPS027', nombre='Consalud'),
    CatalogoItem(codigo='EPS028', nombre='Unisalud'),
    CatalogoItem(codigo='EPS029', nombre='Areandina Seguros'),
    CatalogoItem(codigo='EPS030', nombre='Colsubsidio'),
]


# ============================================
# CATÁLOGO DE FONDOS DE PENSIÓN
# ============================================

CATALOGO_FONDOS_PENSION: list[CatalogoItem] = [
    CatalogoItem(codigo='FP001', nombre='Porvenir'),
    CatalogoItem(codigo='FP002', nombre='Protección'),
    CatalogoItem(codigo='FP003', nombre='Colfondos'),
    CatalogoItem(codigo='FP004', nombre='Skandia'),
    CatalogoItem(codigo='FP005', nombre='Colpensiones'),
]


# ============================================
# CATÁLOGO DE FONDOS DE CESANTÍAS
# ============================================

CATALOGO_FONDOS_CESANTIAS: list[CatalogoItem] = [
    CatalogoItem(codigo='FC001', nombre='Porvenir'),
    CatalogoItem(codigo='FC002', nombre='Protección'),
    CatalogoItem(codigo='FC003', nombre='Colfondos'),
    CatalogoItem(codigo='FC004', nombre='FNA (Fondo Nacional del Ahorro)'),
    CatalogoItem(codigo='FC005', nombre='Skandia'),
]


# ============================================
# CATÁLOGO DE CAJAS DE COMPENSACIÓN
# ============================================

CATALOGO_CAJAS_COMPENSACION: list[CatalogoItem] = [
    CatalogoItem(codigo='CC001', nombre='Compensar'),
    CatalogoItem(codigo='CC002', nombre='Cafam'),
    CatalogoItem(codigo='CC003', nombre='Colsubsidio'),
    CatalogoItem(codigo='CC004', nombre='Comfenalco'),
    CatalogoItem(codigo='CC005', nombre='Comfama'),
    CatalogoItem(codigo='CC006', nombre='Comfandi'),
    CatalogoItem(codigo='CC007', nombre='Combarranquilla'),
    CatalogoItem(codigo='CC008', nombre='Comfamiliar'),
    CatalogoItem(codigo='CC009', nombre='Comfacunda'),
    CatalogoItem(codigo='CC010', nombre='Comfaboy'),
    CatalogoItem(codigo='CC011', nombre='Comfacauca'),
    CatalogoItem(codigo='CC012', nombre='Comfacorca'),
    CatalogoItem(codigo='CC013', nombre='Comfacoriente'),
    CatalogoItem(codigo='CC014', nombre='Comfaoccidente'),
    CatalogoItem(codigo='CC015', nombre='Comfaquintería'),
    CatalogoItem(codigo='CC016', nombre='Comfap'),
    CatalogoItem(codigo='CC017', nombre='Caja Sudamericana'),
    CatalogoItem(codigo='CC018', nombre='Compartir'),
    CatalogoItem(codigo='CC019', nombre='Cajanal'),
    CatalogoItem(codigo='CC020', nombre='Cajacopi'),
    CatalogoItem(codigo='CC021', nombre='Cajasur'),
    CatalogoItem(codigo='CC022', nombre='Caja Cantona'),
    CatalogoItem(codigo='CC023', nombre='Caja Ingenieros'),
    CatalogoItem(codigo='CC024', nombre='Fosfec'),
    CatalogoItem(codigo='CC025', nombre='Forca'),
    CatalogoItem(codigo='CC026', nombre='Fondegger'),
    CatalogoItem(codigo='CC027', nombre='Caja Suez'),
    CatalogoItem(codigo='CC028', nombre='Sindicajatón'),
    CatalogoItem(codigo='CC029', nombre='Cajanal Huila'),
    CatalogoItem(codigo='CC030', nombre='Comfainsanar'),
]


# ============================================
# CATÁLOGO DE ARL
# ============================================

CATALOGO_ARL: list[CatalogoItem] = [
    CatalogoItem(codigo='ARL001', nombre='ARL SURA'),
    CatalogoItem(codigo='ARL002', nombre='ARL La Equidad'),
    CatalogoItem(codigo='ARL003', nombre='ARL Bolívar'),
    CatalogoItem(codigo='ARL004', nombre='ARL AXA Colpatria'),
    CatalogoItem(codigo='ARL005', nombre='ARL Colmena'),
    CatalogoItem(codigo='ARL006', nombre='ARL Positiva'),
    CatalogoItem(codigo='ARL007', nombre='ARL Liberty Seguros'),
    CatalogoItem(codigo='ARL008', nombre='ARL Seguros de Vida'),
    CatalogoItem(codigo='ARL009', nombre='ARL Chubb'),
    CatalogoItem(codigo='ARL010', nombre='ARL Alfa Seguros'),
]


# ============================================
# CATÁLOGO DE BANCOS
# ============================================

CATALOGO_BANCOS: list[CatalogoItem] = [
    CatalogoItem(codigo='BCO001', nombre='Bancolombia'),
    CatalogoItem(codigo='BCO002', nombre='Davivienda'),
    CatalogoItem(codigo='BCO003', nombre='BBVA'),
    CatalogoItem(codigo='BCO004', nombre='Banco de Bogotá'),
    CatalogoItem(codigo='BCO005', nombre='Banco de Occidente'),
    CatalogoItem(codigo='BCO006', nombre='Banco Popular'),
    CatalogoItem(codigo='BCO007', nombre='Banco Agrario'),
    CatalogoItem(codigo='BCO008', nombre='Banco AV Villas'),
    CatalogoItem(codigo='BCO009', nombre='Scotiabank'),
    CatalogoItem(codigo='BCO010', nombre='Banco Caja Social'),
    CatalogoItem(codigo='BCO011', nombre='Nequi'),
    CatalogoItem(codigo='BCO012', nombre='Daviplata'),
]
