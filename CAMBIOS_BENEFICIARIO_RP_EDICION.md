# Cambios Realizados: Beneficiario Editable en Formulario de Edición de RP

## Fecha
2025-12-26 18:42:19

## Resumen
Se ha modificado el formulario de edición de Registros Presupuestales (RP) para permitir la edición del beneficiario utilizando el mismo componente interactivo de búsqueda que se usa en el formulario de creación.

## Cambios Realizados

### 1. Frontend - EditarRPForm.tsx

#### a) Importación del Componente
- Se agregó la importación de `BeneficiarySelectionSection` desde `./BeneficiarySelectionSection`

#### b) Schema de Validación
- Se agregó el campo `beneficiario_id` al schema de validación:
  `	ypescript
  beneficiario_id: z.number().min(1, 'Debe seleccionar un beneficiario')
  `

#### c) Default Values
- Se agregó `beneficiario_id` a los valores por defecto del formulario:
  `	ypescript
  beneficiario_id: rp.beneficiario.id
  `

#### d) Hook Form - Control
- Se agregó `control` a la desestructuración del hook `useForm`:
  `	ypescript
  const {
    register,
    handleSubmit,
    control,  // ← Nuevo
    watch,
    setValue,
    formState: { isValid, isDirty, errors }
  } = useForm<EditarRPFormData>({...})
  `

#### e) Reemplazo de Sección Estática
Se reemplazó la sección de beneficiario de solo lectura (Card naranja) por el componente interactivo:

**Antes:**
`	sx
<Card className="border-orange-200 bg-orange-50">
  <CardHeader>
    <CardTitle className="text-lg flex items-center gap-2 text-orange-800">
      <User className="h-5 w-5" />
      Beneficiario del Contrato
    </CardTitle>
    <CardDescription className="text-orange-700">
      El beneficiario no se puede modificar una vez creado el RP
    </CardDescription>
  </CardHeader>
  <CardContent>
    <div className="bg-white p-3 rounded border border-orange-200">
      <p className="font-medium text-orange-900">
        {rp.beneficiario_nombre || 'No especificado'}
      </p>
      {rp.beneficiario_documento && (
        <p className="text-sm text-orange-700">
          Documento: {rp.beneficiario_documento}
        </p>
      )}
    </div>
  </CardContent>
</Card>
`

**Después:**
`	sx
<BeneficiarySelectionSection
  control={control}
  watch={watch}
  setValue={setValue}
  errors={errors}
/>
`

#### f) Submit del Formulario
- No se requirieron cambios en la función `onSubmitForm` ya que usa el spread operator (`...data`) que incluye automáticamente el `beneficiario_id`

### 2. Backend - Verificación

#### ActualizarRPSerializer
El serializer ya incluía el campo `beneficiario` en su lista de fields permitidos:
`python
fields = [
    'objeto_contrato',
    'objeto_contractual',
    'tipo_contrato',
    'modalidad_seleccion',
    'valor_contrato',
    'beneficiario',  # ← Ya existía
    'tipo_pago',
    'tipo_pago_contraloria',
    'fuente_financiacion',
    'es_nomina',
    'fecha_inicio_contrato',
    'fecha_fin_contrato',
    'observaciones',
    'tiene_cronograma',
]
`

#### Type Definition
El tipo `ActualizarRPData` en `rp.types.ts` ya incluía:
`	ypescript
export interface ActualizarRPData {
  // ...otros campos
  beneficiario_id?: number
  // ...más campos
}
`

## Funcionalidad Resultante

### Características del Selector de Beneficiario
1. **Búsqueda Interactiva**: Campo de búsqueda con autocompletado
2. **Filtrado Múltiple**: Busca por:
   - Nombre completo (personas naturales)
   - Razón social (personas jurídicas)
   - Número de identificación
   - Email
   - Tipo de beneficiario

3. **Visualización de Resultados**: Dropdown con hasta 20 resultados coincidentes

4. **Información del Seleccionado**: Card azul mostrando:
   - Nombre/Razón social
   - Tipo de identificación y número
   - Tipo de beneficiario
   - Email
   - Teléfono (si está disponible)

5. **Validación**: Campo requerido con mensaje de error si no se selecciona

## Archivos Modificados

1. `frontend/src/modules/presupuestal/registros/components/forms/EditarRPForm.tsx`
   - Líneas modificadas: ~10 cambios distribuidos en el archivo

## Archivos Sin Cambios (Ya Preparados)

1. `frontend/src/modules/presupuestal/registros/types/rp.types.ts`
   - Ya incluía `beneficiario_id` en `ActualizarRPData`

2. `backend/apps/presupuestal/presentation/serializers/rp/rp_serializers.py`
   - `ActualizarRPSerializer` ya incluía el campo `beneficiario`

3. `frontend/src/modules/presupuestal/registros/components/forms/BeneficiarySelectionSection.tsx`
   - Componente reutilizable ya existente

## Testing Recomendado

1. ✅ **Compilación**: Sin errores de TypeScript
2. ⏳ **Funcional**: Verificar en navegador:
   - Abrir formulario de edición de RP
   - Verificar que el beneficiario actual se muestra en el campo
   - Buscar y seleccionar un beneficiario diferente
   - Guardar cambios
   - Verificar que el backend acepta y guarda el cambio

## Notas Importantes

1. **Restricción de Estado**: Solo se pueden editar RPs en estado `BORRADOR`
2. **Validación Backend**: El serializer valida que el estado sea BORRADOR antes de permitir cambios
3. **Componente Reutilizable**: `BeneficiarySelectionSection` se usa tanto en creación como edición
4. **Consistencia**: La experiencia de usuario es ahora consistente entre crear y editar RPs

## Próximos Pasos Sugeridos

1. Realizar pruebas funcionales en el navegador
2. Verificar que el cambio de beneficiario se refleja correctamente en la base de datos
3. Probar casos edge:
   - Intentar editar RP en estado diferente a BORRADOR
   - Buscar beneficiarios con caracteres especiales
   - Seleccionar beneficiarios sin todos los campos opcionales

---
*Documento generado automáticamente*
