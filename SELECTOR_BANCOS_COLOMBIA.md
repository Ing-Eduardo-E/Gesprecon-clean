# Selector de Bancos Colombianos - Documentación

## Descripción General
Se implementó un selector desplegable (Select) con todos los bancos vigilados por la Superintendencia Financiera de Colombia, reemplazando los campos de texto libre en los formularios relacionados con transacciones bancarias.

## Bancos Incluidos (36 opciones)

### Bancos Tradicionales
- Bancolombia
- Banco de Bogotá
- Banco Davivienda
- BBVA Colombia
- Banco Popular
- Banco Colpatria
- Banco GNB Sudameris
- Banco de Occidente
- Banco Caja Social
- Banco Agrario de Colombia
- Banco AV Villas
- Banco Pichincha
- Banco Cooperativo Coopcentral
- Banco Serfinanza
- Banco W
- Banco Falabella
- Banco Finandina
- Banco Santander de Negocios Colombia
- Banco J.P. Morgan Colombia
- Banco Itaú
- Scotiabank Colpatria
- Banco Credifinanciera
- Banco Multibank
- BNP Paribas Colombia
- Citibank Colombia

### Bancos Microfinancieros
- Bancamía
- Banco Mundo Mujer

### Cooperativas Financieras
- Confiar Cooperativa Financiera
- Coofinep Cooperativa Financiera
- Cotrafa Cooperativa Financiera

### Neobancos y Billeteras Digitales
- Daviplata (Banco Davivienda)
- Nequi (Bancolombia)
- Lulo Bank
- Rappipay
- Nu Colombia (Nubank)

### Opción Adicional
- Otro (para casos especiales o entidades no listadas)

## Formularios Afectados

### 1. Registro de Recaudos de Ingresos
**Archivo:** rontend/src/modules/presupuestal/ingresos/forms/recaudos/RegistrarRecaudoForm.tsx
- Aparece cuando el medio de pago es: Transferencia, Cheque, PSE o Consignación
- Campo requerido para completar el registro del recaudo

### 2. Creación de Pagos Presupuestales (PP)
**Archivo:** rontend/src/modules/presupuestal/pagos/components/CrearPPModal.tsx
- Aparece cuando el medio de pago es Transferencia
- Parte de la información bancaria obligatoria

### 3. Conversión de Beneficiario a Empleado
**Archivo:** rontend/src/modules/nomina/components/BeneficiarioToEmpleadoModal.tsx
- Información bancaria del empleado para pago de nómina
- Campo obligatorio en el proceso de conversión

## Ventajas de la Implementación

1. **Consistencia de Datos**: Evita variaciones en los nombres de bancos (ej: 'Bancolombia' vs 'BANCOLOMBIA' vs 'Banco Colombiano')
2. **Prevención de Errores**: Elimina errores de digitación en nombres de entidades bancarias
3. **Mejor UX**: Búsqueda rápida con teclado en lista desplegable
4. **Auditoría**: Facilita reportes y análisis al tener nombres estandarizados
5. **Actualizable**: Lista centralizada fácil de actualizar cuando surjan nuevas entidades

## Características Técnicas

- **Componente**: Select de shadcn/ui
- **Ordenamiento**: Alfabético automático
- **Altura máxima**: 300px con scroll para lista larga
- **Placeholder**: Texto descriptivo según el contexto
- **Accesibilidad**: Compatible con navegación por teclado

## Notas de Mantenimiento

### ¿Cuándo actualizar la lista?
- Cuando la Superintendencia Financiera apruebe nuevos bancos
- Cuando se fusionen o desaparezcan entidades existentes
- Cuando surjan nuevos neobancos relevantes

### ¿Cómo actualizar?
1. Localizar la constante BANCOS_COLOMBIA en cada archivo
2. Agregar/eliminar/modificar los bancos según sea necesario
3. El ordenamiento alfabético se aplica automáticamente con .sort()

## Fuentes de Información

- **Superintendencia Financiera de Colombia**: https://www.superfinanciera.gov.co/
- **Listado de Entidades Vigiladas**: Establecimientos de crédito y cooperativas financieras

---

**Fecha de implementación**: Enero 2025
**Commit**: 5e3d5f5
**Branch**: develop
