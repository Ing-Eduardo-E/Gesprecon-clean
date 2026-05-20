import pandas as pd

# Leer el archivo de presupuesto
file_path = 'Presupuesto_Gastos.xlsx'
df = pd.read_excel(file_path, sheet_name='P.GASTOS')

print('=== ANÁLISIS DE CENTROS DE COSTOS EN PRESUPUESTO EICE ===')
print()

# Buscar centros de costos únicos
centros_costos = df['Centro Costos'].dropna().unique()
print('Centros de Costos encontrados:', centros_costos)
print()

# Filtrar registros tipo A (Asignaciones por centro de costo)
asignaciones = df[df['CUENTA'] == 'A']
print('Total de asignaciones por centro de costo:', len(asignaciones))
print()

# Distribución de asignaciones por centro
print('Distribución de asignaciones por centro de costo:')
dist_cc = asignaciones['Centro Costos'].value_counts().to_dict()
for cc, count in dist_cc.items():
    print(f'  {cc}: {count} asignaciones')
print()

# Calcular totales por centro de costo
print('=== TOTALES POR CENTRO DE COSTO ===')
totales_cc = asignaciones.groupby('Centro Costos')['VALOR'].sum().sort_values(ascending=False)
total_general = asignaciones['VALOR'].sum()
print(f'Total general de asignaciones: ${total_general:,.0f}')
print()
for cc, valor in totales_cc.items():
    porcentaje = (valor / total_general) * 100
    print(f'  {cc.upper()}: ${valor:,.0f} ({porcentaje:.2f}%)')
print()

# Ver asignaciones del centro administrativo
print('=== ASIGNACIONES CENTRO ADMINISTRATIVO ===')
admin_asignaciones = asignaciones[asignaciones['Centro Costos'] == 'ac']
print(f'Total asignaciones centro administrativo: ${admin_asignaciones["VALOR"].sum():,.0f}')
print(f'Número de items: {len(admin_asignaciones)}')
print()

# Ver la estructura maestro-asignación
print('=== ESTRUCTURA MAESTRO -> ASIGNACIÓN (Ejemplo Sueldo Básico) ===')
ejemplo = df[df['CODIGO'].str.contains('2.1.1.01.01.001', na=False)]
print(ejemplo[['CUENTA', 'CODIGO', 'Centro Costos', 'NOMBRE', 'VALOR']].to_string())
