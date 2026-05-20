"""
Management command: cargar_departamentos_municipios

Carga los 33 departamentos y ~1.100+ municipios de Colombia
según datos del DANE (Divipola).

Uso:
    python manage.py cargar_departamentos_municipios
    python manage.py cargar_departamentos_municipios --force  # recrea todo
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.comun.models import Departamento, Municipio


# ─────────────────────────────────────────────────────────────────────────────
# Datos DANE — 33 departamentos + Bogotá D.C.
# Código DANE de 2 dígitos para departamentos
# ─────────────────────────────────────────────────────────────────────────────
DEPARTAMENTOS_MUNICIPIOS = [
    {
        "codigo": "91",
        "nombre": "Amazonas",
        "municipios": [
            "Leticia", "Puerto Nariño",
        ],
    },
    {
        "codigo": "05",
        "nombre": "Antioquia",
        "municipios": [
            "Abejorral", "Abriaquí", "Alejandría", "Amagá", "Amalfi", "Andes",
            "Angelópolis", "Angostura", "Anorí", "Anzá", "Apartadó", "Arboletes",
            "Argelia", "Armenia", "Barbosa", "Bello", "Belmira", "Betania",
            "Betulia", "Briceño", "Buriticá", "Cáceres", "Caicedo", "Caldas",
            "Campamento", "Cañasgordas", "Caracolí", "Caramanta", "Carepa",
            "Carolina del Príncipe", "Caucasia", "Chigorodó", "Cisneros",
            "Ciudad Bolívar", "Cocorná", "Concepción", "Concordia", "Copacabana",
            "Dabeiba", "Donmatías", "Ebéjico", "El Bagre", "El Carmen de Viboral",
            "El Peñol", "El Retiro", "El Santuario", "Entrerríos", "Envigado",
            "Fredonia", "Frontino", "Giraldo", "Girardota", "Gómez Plata",
            "Granada", "Guadalupe", "Guarne", "Guatapé", "Heliconia", "Hispania",
            "Itagüí", "Ituango", "Jardín", "Jericó", "La Ceja", "La Estrella",
            "La Pintada", "La Unión", "Liborina", "Maceo", "Marinilla", "Medellín",
            "Montebello", "Murindó", "Mutatá", "Nariño", "Nechí", "Necoclí",
            "Olaya", "Peque", "Pueblorrico", "Puerto Berrío", "Puerto Nare",
            "Puerto Triunfo", "Remedios", "Rionegro", "Sabanalarga", "Sabaneta",
            "Salgar", "San Andrés de Cuerquia", "San Carlos", "San Francisco",
            "San Jerónimo", "San José de la Montaña", "San Juan de Urabá",
            "San Luis", "San Pedro de Urabá", "San Pedro de los Milagros",
            "San Rafael", "San Roque", "San Vicente", "Santa Bárbara",
            "Santa Fe de Antioquia", "Santa Rosa de Osos", "Santo Domingo",
            "Segovia", "Sonsón", "Sopetrán", "Támesis", "Tarazá", "Tarso",
            "Titiribí", "Toledo", "Turbo", "Uramita", "Urrao", "Valdivia",
            "Valparaíso", "Vegachí", "Venecia", "Vigía del Fuerte", "Yalí",
            "Yarumal", "Yolombó", "Yondó", "Zaragoza",
        ],
    },
    {
        "codigo": "81",
        "nombre": "Arauca",
        "municipios": [
            "Arauca", "Arauquita", "Cravo Norte", "Fortul", "Puerto Rondón",
            "Saravena", "Tame",
        ],
    },
    {
        "codigo": "08",
        "nombre": "Atlántico",
        "municipios": [
            "Baranoa", "Barranquilla", "Campo de la Cruz", "Candelaria", "Galapa",
            "Juan de Acosta", "Luruaco", "Malambo", "Manatí", "Palmar de Varela",
            "Piojó", "Polonuevo", "Ponedera", "Puerto Colombia", "Repelón",
            "Sabanagrande", "Sabanalarga", "Santa Lucía", "Santo Tomás", "Soledad",
            "Suán", "Tubará", "Usiacurí",
        ],
    },
    {
        "codigo": "11",
        "nombre": "Bogotá D.C.",
        "municipios": ["Bogotá D.C."],
    },
    {
        "codigo": "13",
        "nombre": "Bolívar",
        "municipios": [
            "Achí", "Altos del Rosario", "Arenal", "Arjona", "Arroyohondo",
            "Barranco de Loba", "Calamar", "Cantagallo", "Cartagena de Indias",
            "Cicuco", "Clemencia", "Córdoba", "El Carmen de Bolívar", "El Guamo",
            "El Peñón", "Hatillo de Loba", "Magangué", "Mahates", "Margarita",
            "María la Baja", "Mompós", "Montecristo", "Morales", "Norosí",
            "Pinillos", "Regidor", "Río Viejo", "San Cristóbal", "San Estanislao",
            "San Fernando", "San Jacinto del Cauca", "San Jacinto",
            "San Juan Nepomuceno", "San Martín de Loba", "San Pablo",
            "Santa Catalina", "Santa Rosa", "Santa Rosa del Sur", "Simití",
            "Soplaviento", "Talaigua Nuevo", "Tiquisio", "Turbaco", "Turbaná",
            "Villanueva", "Zambrano",
        ],
    },
    {
        "codigo": "15",
        "nombre": "Boyacá",
        "municipios": [
            "Almeida", "Aquitania", "Arcabuco", "Belén", "Berbeo", "Betéitiva",
            "Boavita", "Boyacá", "Briceño", "Buenavista", "Busbanzá", "Caldas",
            "Campohermoso", "Cerinza", "Chinavita", "Chiquinquirá", "Chíquiza",
            "Chiscas", "Chita", "Chitaraque", "Chivatá", "Chivor", "Ciénega",
            "Cómbita", "Coper", "Corrales", "Covarachía", "Cubará", "Cucaita",
            "Cuítiva", "Duitama", "El Cocuy", "El Espino", "Firavitoba", "Floresta",
            "Gachantivá", "Gámeza", "Garagoa", "Guacamayas", "Guateque", "Guayatá",
            "Güicán", "Iza", "Jenesano", "Jericó", "La Capilla", "La Uvita",
            "La Victoria", "Labranzagrande", "Macanal", "Maripí", "Miraflores",
            "Mongua", "Monguí", "Moniquirá", "Motavita", "Muzo", "Nobsa",
            "Nuevo Colón", "Oicatá", "Otanche", "Pachavita", "Páez", "Paipa",
            "Pajarito", "Panqueba", "Pauna", "Paya", "Paz del Río", "Pesca",
            "Pisba", "Puerto Boyacá", "Quípama", "Ramiriquí", "Ráquira", "Rondón",
            "Saboyá", "Sáchica", "Samacá", "San Eduardo", "San José de Pare",
            "San Luis de Gaceno", "San Mateo", "San Miguel de Sema",
            "San Pablo de Borbur", "Santa María", "Santa Rosa de Viterbo",
            "Santa Sofía", "Santana", "Sativanorte", "Sativasur", "Siachoque",
            "Soatá", "Socha", "Socotá", "Sogamoso", "Somondoco", "Sora", "Soracá",
            "Sotaquirá", "Susacón", "Sutamarchán", "Sutatenza", "Tasco", "Tenza",
            "Tibaná", "Tibasosa", "Tinjacá", "Tipacoque", "Toca", "Togüí",
            "Tópaga", "Tota", "Tunja", "Tununguá", "Turmeqé", "Tuta", "Tutazá",
            "Úmbita", "Ventaquemada", "Villa de Leyva", "Viracachá", "Zetaquira",
        ],
    },
    {
        "codigo": "17",
        "nombre": "Caldas",
        "municipios": [
            "Aguadas", "Anserma", "Aranzazu", "Belalcázar", "Chinchiná",
            "Filadelfia", "La Dorada", "La Merced", "Manizales", "Manzanares",
            "Marmato", "Marquetalia", "Marulanda", "Neira", "Norcasia", "Pácora",
            "Palestina", "Pensilvania", "Riosucio", "Risaralda", "Salamina",
            "Samaná", "San José", "Supía", "Victoria", "Villamaría", "Viterbo",
        ],
    },
    {
        "codigo": "18",
        "nombre": "Caquetá",
        "municipios": [
            "Albania", "Belén de los Andaquíes", "Cartagena del Chairá", "Curillo",
            "El Doncello", "El Paujil", "Florencia", "La Montañita", "Milán",
            "Morelia", "Puerto Rico", "San José del Fragua",
            "San Vicente del Caguán", "Solano", "Solita", "Valparaíso",
        ],
    },
    {
        "codigo": "85",
        "nombre": "Casanare",
        "municipios": [
            "Aguazul", "Chámeza", "Hato Corozal", "La Salina", "Maní", "Monterrey",
            "Nunchía", "Orocué", "Paz de Ariporo", "Pore", "Recetor",
            "Sabanalarga", "Sácama", "San Luis de Palenque", "Támara",
            "Tauramena", "Trinidad", "Villanueva", "Yopal",
        ],
    },
    {
        "codigo": "19",
        "nombre": "Cauca",
        "municipios": [
            "Almaguer", "Argelia", "Balboa", "Bolívar", "Buenos Aires", "Cajibío",
            "Caldono", "Caloto", "Corinto", "El Tambo", "Florencia", "Guachené",
            "Guapí", "Inzá", "Jambaló", "La Sierra", "La Vega", "López de Micay",
            "Mercaderes", "Miranda", "Morales", "Padilla", "Páez", "Patía",
            "Piamonte", "Piendamó", "Popayán", "Puerto Tejada", "Puracé", "Rosas",
            "San Sebastián", "Santa Rosa", "Santander de Quilichao", "Silvia",
            "Sotará", "Suárez", "Sucre", "Timbío", "Timbiquí", "Toribío",
            "Totoró", "Villa Rica",
        ],
    },
    {
        "codigo": "20",
        "nombre": "Cesar",
        "municipios": [
            "Aguachica", "Agustín Codazzi", "Astrea", "Becerril", "Bosconia",
            "Chimichagua", "Chiriguaná", "Curumaní", "El Copey", "El Paso",
            "Gamarra", "González", "La Gloria", "La Jagua de Ibirico", "La Paz",
            "Manaure Balcón del Cesar", "Pailitas", "Pelaya", "Pueblo Bello",
            "Río de Oro", "San Alberto", "San Diego", "San Martín",
            "Tamalameque", "Valledupar",
        ],
    },
    {
        "codigo": "27",
        "nombre": "Chocó",
        "municipios": [
            "Acandí", "Alto Baudó", "Bagadó", "Bahía Solano", "Bajo Baudó",
            "Bojayá", "Cantón de San Pablo", "Cértegui", "Condoto", "El Atrato",
            "El Carmen de Atrato", "El Carmen del Darién", "Istmina", "Juradó",
            "Litoral de San Juan", "Lloró", "Medio Atrato", "Medio Baudó",
            "Medio San Juan", "Nóvita", "Nuquí", "Quibdó", "Río Iró",
            "Río Quito", "Riosucio", "San José del Palmar", "Sipí", "Tadó",
            "Unión Panamericana", "Unguía",
        ],
    },
    {
        "codigo": "25",
        "nombre": "Cundinamarca",
        "municipios": [
            "Agua de Dios", "Albán", "Anapoima", "Anolaima", "Apulo", "Arbeláez",
            "Beltrán", "Bituima", "Bojacá", "Cabrera", "Cachipay", "Cajicá",
            "Caparrapí", "Cáqueza", "Carmen de Carupa", "Chaguaní", "Chía",
            "Chipaque", "Choachí", "Chocontá", "Cogua", "Cota", "Cucunubá",
            "El Colegio", "El Peñón", "El Rosal", "Facatativá", "Fómeque",
            "Fosca", "Funza", "Fúquene", "Fusagasugá", "Gachalá", "Gachancipá",
            "Gachetá", "Gama", "Girardot", "Granada", "Guachetá", "Guaduas",
            "Guasca", "Guataquí", "Guatavita", "Guayabal de Síquima", "Guayabetal",
            "Gutiérrez", "Jerusalén", "Junín", "La Calera", "La Mesa", "La Palma",
            "La Peña", "La Vega", "Lenguazaque", "Machetá", "Madrid", "Manta",
            "Medina", "Mosquera", "Nariño", "Nemocón", "Nilo", "Nimaima",
            "Nocaima", "Pacho", "Paime", "Pandi", "Paratebueno", "Pasca",
            "Puerto Salgar", "Pulí", "Quebradanegra", "Quetame", "Quipile",
            "Ricaurte", "San Antonio del Tequendama", "San Bernardo", "San Cayetano",
            "San Francisco", "San Juan de Rioseco", "Sasaima", "Sesquilé", "Sibaté",
            "Silvania", "Simijaca", "Soacha", "Sopó", "Subachoque", "Suesca",
            "Supatá", "Susa", "Sutatausa", "Tabio", "Tausa", "Tena", "Tenjo",
            "Tibacuy", "Tibirita", "Tocaima", "Tocancipá", "Topaipí", "Ubalá",
            "Ubaque", "Ubaté", "Une", "Útica", "Venecia", "Vergara", "Vianí",
            "Villagómez", "Villapinzón", "Villeta", "Viotá", "Yacopí", "Zipacón",
            "Zipaquirá",
        ],
    },
    {
        "codigo": "23",
        "nombre": "Córdoba",
        "municipios": [
            "Ayapel", "Buenavista", "Canalete", "Cereté", "Chimá", "Chinú",
            "Ciénaga de Oro", "Cotorra", "La Apartada", "Lorica", "Los Córdobas",
            "Momil", "Montelíbano", "Montería", "Moñitos", "Planeta Rica",
            "Pueblo Nuevo", "Puerto Escondido", "Puerto Libertador", "Purísima",
            "Sahagún", "San Andrés de Sotavento", "San Antero",
            "San Bernardo del Viento", "San Carlos", "San José de Uré",
            "San Pelayo", "Tierralta", "Tuchín", "Valencia",
        ],
    },
    {
        "codigo": "94",
        "nombre": "Guainía",
        "municipios": ["Inírida"],
    },
    {
        "codigo": "95",
        "nombre": "Guaviare",
        "municipios": [
            "Calamar", "El Retorno", "Miraflores", "San José del Guaviare",
        ],
    },
    {
        "codigo": "41",
        "nombre": "Huila",
        "municipios": [
            "Acevedo", "Agrado", "Aipe", "Algeciras", "Altamira", "Baraya",
            "Campoalegre", "Colombia", "El Pital", "Elías", "Garzón", "Gigante",
            "Guadalupe", "Hobo", "Íquira", "Isnos", "La Argentina", "La Plata",
            "Nátaga", "Neiva", "Oporapa", "Paicol", "Palermo", "Palestina",
            "Pitalito", "Rivera", "Saladoblanco", "San Agustín", "Santa María",
            "Suaza", "Tarqui", "Tello", "Teruel", "Tesalia", "Timaná",
            "Villavieja", "Yaguará",
        ],
    },
    {
        "codigo": "44",
        "nombre": "La Guajira",
        "municipios": [
            "Albania", "Barrancas", "Dibulla", "Distracción", "El Molino",
            "Fonseca", "Hatonuevo", "La Jagua del Pilar", "Maicao", "Manaure",
            "Riohacha", "San Juan del Cesar", "Uribia", "Urumita", "Villanueva",
        ],
    },
    {
        "codigo": "47",
        "nombre": "Magdalena",
        "municipios": [
            "Algarrobo", "Aracataca", "Ariguaní", "Cerro de San Antonio",
            "Chibolo", "Ciénaga", "Concordia", "El Banco", "El Piñón",
            "El Retén", "Fundación", "Guamal", "Nueva Granada", "Pedraza",
            "Pijiño del Carmen", "Pivijay", "Plato", "Pueblo Viejo", "Remolino",
            "Sabanas de San Ángel", "Salamina", "San Sebastián de Buenavista",
            "San Zenón", "Santa Ana", "Santa Bárbara de Pinto", "Santa Marta",
            "Sitionuevo", "Tenerife", "Zapayán", "Zona Bananera",
        ],
    },
    {
        "codigo": "50",
        "nombre": "Meta",
        "municipios": [
            "Acacías", "Barranca de Upía", "Cabuyaro", "Castilla la Nueva",
            "Cubarral", "Cumaral", "El Calvario", "El Castillo", "El Dorado",
            "Fuente de Oro", "Granada", "Guamal", "La Macarena", "La Uribe",
            "Lejanías", "Mapiripán", "Mesetas", "Puerto Concordia",
            "Puerto Gaitán", "Puerto Lleras", "Puerto López", "Puerto Rico",
            "Restrepo", "San Carlos de Guaroa", "San Juan de Arama",
            "San Juanito", "San Martín", "Villavicencio", "Vista Hermosa",
        ],
    },
    {
        "codigo": "52",
        "nombre": "Nariño",
        "municipios": [
            "Aldana", "Ancuyá", "Arboleda", "Barbacoas", "Belén", "Buesaco",
            "Chachagüí", "Colón", "Consacá", "Contadero", "Córdoba", "Cuaspud",
            "Cumbal", "Cumbitara", "El Charco", "El Peñol", "El Rosario",
            "El Tablón", "El Tambo", "Francisco Pizarro", "Funes", "Guachucal",
            "Guaitarilla", "Gualmatán", "Iles", "Imués", "Ipiales", "La Cruz",
            "La Florida", "La Llanada", "La Tola", "La Unión", "Leiva", "Linares",
            "Los Andes", "Magüí Payán", "Mallama", "Mosquera", "Nariño",
            "Olaya Herrera", "Ospina", "Pasto", "Policarpa", "Potosí",
            "Providencia", "Puerres", "Pupiales", "Ricaurte", "Roberto Payán",
            "Samaniego", "San Bernardo", "San José de Albán", "San Lorenzo",
            "San Pablo", "San Pedro de Cartago", "Sandoná", "Santa Bárbara",
            "Santacruz", "Sapuyes", "Taminango", "Tangua", "Tumaco", "Túquerres",
            "Yacuanquer",
        ],
    },
    {
        "codigo": "54",
        "nombre": "Norte de Santander",
        "municipios": [
            "Ábrego", "Arboledas", "Bochalema", "Bucarasica", "Cáchira",
            "Cácota", "Chinácota", "Chitagá", "Convención", "Cúcuta",
            "Cucutilla", "Durania", "El Carmen", "El Tarra", "El Zulia",
            "Gramalote", "Hacarí", "Herrán", "La Esperanza",
            "La Playa de Belén", "Labateca", "Los Patios", "Lourdes",
            "Mutiscua", "Ocaña", "Pamplona", "Pamplonita", "Puerto Santander",
            "Ragonvalia", "Salazar de Las Palmas", "San Calixto", "San Cayetano",
            "Santiago", "Santo Domingo de Silos", "Sardinata", "Teorama", "Tibú",
            "Toledo", "Villa Caro", "Villa del Rosario",
        ],
    },
    {
        "codigo": "86",
        "nombre": "Putumayo",
        "municipios": [
            "Colón", "Mocoa", "Orito", "Puerto Asís", "Puerto Caicedo",
            "Puerto Guzmán", "Puerto Leguízamo", "San Francisco", "San Miguel",
            "Santiago", "Sibundoy", "Valle del Guamuez", "Villagarzón",
        ],
    },
    {
        "codigo": "63",
        "nombre": "Quindío",
        "municipios": [
            "Armenia", "Buenavista", "Calarcá", "Circasia", "Córdoba",
            "Filandia", "Génova", "La Tebaida", "Montenegro", "Pijao",
            "Quimbaya", "Salento",
        ],
    },
    {
        "codigo": "66",
        "nombre": "Risaralda",
        "municipios": [
            "Apía", "Balboa", "Belén de Umbría", "Dosquebradas", "Guática",
            "La Celia", "La Virginia", "Marsella", "Mistrató", "Pereira",
            "Pueblo Rico", "Quinchía", "Santa Rosa de Cabal", "Santuario",
        ],
    },
    {
        "codigo": "88",
        "nombre": "San Andrés y Providencia",
        "municipios": [
            "Providencia y Santa Catalina Islas", "San Andrés",
        ],
    },
    {
        "codigo": "68",
        "nombre": "Santander",
        "municipios": [
            "Aguada", "Albania", "Aratoca", "Barbosa", "Barichara",
            "Barrancabermeja", "Betulia", "Bolívar", "Bucaramanga", "Cabrera",
            "California", "Capitanejo", "Carcasí", "Cepitá", "Cerrito",
            "Charalá", "Charta", "Chima", "Chipatá", "Cimitarra", "Concepción",
            "Confines", "Contratación", "Coromoro", "Curití",
            "El Carmen de Chucurí", "El Guacamayo", "El Peñón", "El Playón",
            "El Socorro", "Encino", "Enciso", "Florián", "Floridablanca",
            "Galán", "Gámbita", "Girón", "Guaca", "Guadalupe", "Guapotá",
            "Guavatá", "Güepsa", "Hato", "Jesús María", "Jordán", "La Belleza",
            "La Paz", "Landázuri", "Lebrija", "Los Santos", "Macaravita",
            "Málaga", "Matanza", "Mogotes", "Molagavita", "Ocamonte", "Oiba",
            "Onzaga", "Palmar", "Palmas del Socorro", "Páramo", "Piedecuesta",
            "Pinchote", "Puente Nacional", "Puerto Parra", "Puerto Wilches",
            "Rionegro", "Sabana de Torres", "San Andrés", "San Benito",
            "San Gil", "San Joaquín", "San José de Miranda", "San Miguel",
            "San Vicente de Chucurí", "Santa Bárbara", "Santa Helena del Opón",
            "Simacota", "Suaita", "Sucre", "Suratá", "Tona",
            "Valle de San José", "Vélez", "Vetas", "Villanueva", "Zapatoca",
        ],
    },
    {
        "codigo": "70",
        "nombre": "Sucre",
        "municipios": [
            "Buenavista", "Caimito", "Chalán", "Colosó", "Corozal", "Coveñas",
            "El Roble", "Galeras", "Guaranda", "La Unión", "Los Palmitos",
            "Majagual", "Morroa", "Ovejas", "Sampués", "San Antonio de Palmito",
            "San Benito Abad", "San Juan de Betulia", "San Marcos", "San Onofre",
            "San Pedro", "Sincé", "Sincelejo", "Sucre", "Tolú", "Tolú Viejo",
        ],
    },
    {
        "codigo": "73",
        "nombre": "Tolima",
        "municipios": [
            "Alpujarra", "Alvarado", "Ambalema", "Anzoátegui", "Armero", "Ataco",
            "Cajamarca", "Carmen de Apicalá", "Casabianca", "Chaparral", "Coello",
            "Coyaima", "Cunday", "Dolores", "El Espinal", "Falán", "Flandes",
            "Fresno", "Guamo", "Herveo", "Honda", "Ibagué", "Icononzo", "Lérida",
            "Líbano", "Mariquita", "Melgar", "Murillo", "Natagaima", "Ortega",
            "Palocabildo", "Piedras", "Planadas", "Prado", "Purificación",
            "Rioblanco", "Roncesvalles", "Rovira", "Saldaña", "San Antonio",
            "San Luis", "Santa Isabel", "Suárez", "Valle de San Juan", "Venadillo",
            "Villahermosa", "Villarrica",
        ],
    },
    {
        "codigo": "76",
        "nombre": "Valle del Cauca",
        "municipios": [
            "Alcalá", "Andalucía", "Ansermanuevo", "Argelia", "Bolívar",
            "Buenaventura", "Buga", "Bugalagrande", "Caicedonia", "Cali",
            "Calima", "Candelaria", "Cartago", "Dagua", "El Águila", "El Cairo",
            "El Cerrito", "El Dovio", "Florida", "Ginebra", "Guacarí", "Jamundí",
            "La Cumbre", "La Unión", "La Victoria", "Obando", "Palmira", "Pradera",
            "Restrepo", "Riofrío", "Roldanillo", "San Pedro", "Sevilla", "Toro",
            "Trujillo", "Tuluá", "Ulloa", "Versalles", "Vijes", "Yotoco",
            "Yumbo", "Zarzal",
        ],
    },
    {
        "codigo": "97",
        "nombre": "Vaupés",
        "municipios": ["Carurú", "Mitú", "Taraira"],
    },
    {
        "codigo": "99",
        "nombre": "Vichada",
        "municipios": [
            "Cumaribo", "La Primavera", "Puerto Carreño", "Santa Rosalía",
        ],
    },
]


class Command(BaseCommand):
    help = 'Carga los departamentos y municipios de Colombia (catálogo DANE)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Elimina datos existentes y recarga todo',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['force']:
            count_m = Municipio.objects.count()
            count_d = Departamento.objects.count()
            Municipio.objects.all().delete()
            Departamento.objects.all().delete()
            self.stdout.write(
                f'🗑️  Eliminados {count_d} departamentos y {count_m} municipios'
            )

        deptos_creados = 0
        munis_creados = 0
        deptos_existentes = 0
        munis_existentes = 0

        for data in DEPARTAMENTOS_MUNICIPIOS:
            depto, created = Departamento.objects.get_or_create(
                codigo_dane=data['codigo'],
                defaults={'nombre': data['nombre'], 'activo': True},
            )
            if created:
                deptos_creados += 1
            else:
                deptos_existentes += 1
                if depto.nombre != data['nombre']:
                    depto.nombre = data['nombre']
                    depto.save(update_fields=['nombre'])

            for muni_nombre in data['municipios']:
                _, m_created = Municipio.objects.get_or_create(
                    departamento=depto,
                    nombre=muni_nombre,
                    defaults={'activo': True},
                )
                if m_created:
                    munis_creados += 1
                else:
                    munis_existentes += 1

        self.stdout.write(self.style.SUCCESS(
            f'✅ Carga completada:\n'
            f'   Departamentos: {deptos_creados} nuevos, {deptos_existentes} existentes\n'
            f'   Municipios:    {munis_creados} nuevos, {munis_existentes} existentes'
        ))
