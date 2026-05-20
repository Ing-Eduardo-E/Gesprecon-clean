/**
 * Formulario para Crear/Editar Beneficiarios
 * Sistema GESPRECON - Módulo Independiente
 *
 * Cumple REGLAS_PROYECTO.md:
 * - Prop onBack obligatoria
 * - Botón de cerrar en header
 * - Clase gesprecon-card-transparent
 * - Campos condicionales según tipo_persona
 * - Dirección OBLIGATORIA
 * - <400 líneas
 */

import { useEffect } from 'react'
import { ArrowLeft, Save, X, User, Building2, IdCard, MapPin, Phone, Mail, Briefcase, Info, AlertTriangle } from 'lucide-react'
import { Controller } from 'react-hook-form'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { FechaHabilPicker } from '@/modules/configuracion'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Separator } from '@/components/ui/separator'
import { useBeneficiarioForm } from '../hooks/useBeneficiarioForm'
import { useObtenerBeneficiario } from '../hooks/useBeneficiarios'
import type { Beneficiario } from '../types/beneficiarios.types'
import {
  TipoBeneficiario,
  TipoPersona,
  TipoBeneficiarioLabels,
  TipoPersonaLabels,
  TipoIdentificacionLabels,
  EstadoBeneficiarioLabels,
  ClaseEmpleadoLabels
} from '../types/beneficiarios.types'


// ============================================================================
// TIPOS
// ============================================================================

interface FormularioBeneficiarioProps {
  /** Callback para regresar (OBLIGATORIO) */
  onBack: () => void

  /** Beneficiario a editar (para modo edit) */
  beneficiario?: Beneficiario

  /** Modo del formulario */
  mode?: 'create' | 'edit'

  /** Callback al guardar exitosamente */
  onSuccess?: () => void

  /** Tipo de beneficiario pre-seleccionado al crear desde un tab */
  tipoInicial?: TipoBeneficiario
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

export function FormularioBeneficiario({
  onBack,
  beneficiario: beneficiarioProp,
  mode = beneficiarioProp ? 'edit' : 'create',
  onSuccess,
  tipoInicial,
}: FormularioBeneficiarioProps) {
  // En modo edit, obtener datos frescos del servidor para no depender de la cache de la lista
  const { data: beneficiarioFresco } = useObtenerBeneficiario(
    beneficiarioProp?.id ?? 0,
    mode === 'edit' && !!beneficiarioProp?.id
  )
  const beneficiario = mode === 'edit' ? (beneficiarioFresco ?? beneficiarioProp) : beneficiarioProp

  const { form, onSubmit, isSubmitting, submitError, handleCancel } =
    useBeneficiarioForm({
      mode,
      beneficiario,
      onSuccess: () => {
        onSuccess?.()
        onBack()
      },
      onCancel: onBack
    })

  const { register, handleSubmit, watch, setValue, formState: { errors } } = form

  // Pre-seleccionar tipo cuando viene de un tab
  useEffect(() => {
    if (mode === 'create' && tipoInicial) {
      setValue('tipo_beneficiario', tipoInicial)
      // Auto-seleccionar NATURAL para empleados/contratistas/aprendices
      const tiposNaturales = [
        TipoBeneficiario.EMPLEADO,
        TipoBeneficiario.CONTRATISTA,
        TipoBeneficiario.PENSIONADO,
        TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE,
        TipoBeneficiario.APRENDIZ,
      ]
      if (tiposNaturales.includes(tipoInicial as TipoBeneficiario)) {
        setValue('tipo_persona', TipoPersona.NATURAL)
      }
    }
  }, [mode, tipoInicial, setValue])

  // Observar tipo_persona para mostrar campos condicionales
  // IMPORTANTE: Usar el valor del form si existe, sino usar el valor observado
  const tipoPersona = watch('tipo_persona') || form.getValues('tipo_persona')
  const tipoBenefActual = watch('tipo_beneficiario')

  const esPersonaNatural = tipoPersona === TipoPersona.NATURAL
  const esPersonaJuridica = tipoPersona === TipoPersona.JURIDICA

  // Detectar cambio de tipo en modo edición
  const tipoOriginal = beneficiario?.tipo_beneficiario
  const cambiandoTipo = mode === 'edit' && tipoOriginal && tipoBenefActual && tipoBenefActual !== tipoOriginal
  const tieneNomina = beneficiario?.en_nomina === true
  const tiposNomina = [TipoBeneficiario.EMPLEADO, TipoBeneficiario.APRENDIZ] as string[]
  const cambiandoDesdeNomina = cambiandoTipo && tieneNomina && tiposNomina.includes(tipoOriginal)

  // Forzar actualización cuando cambie el beneficiario en modo edición
  useEffect(() => {
    if (beneficiario && mode === 'edit') {
      // Esto fuerza un re-render cuando se carga el beneficiario
      form.trigger('tipo_persona')
    }
  }, [beneficiario, mode, form])

  return (
    <div className="gesprecon-card-transparent max-w-4xl mx-auto p-6 bg-pres-bg min-h-screen">
      {/* HEADER con botón de regreso */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={handleCancel} disabled={isSubmitting}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <h2 className="text-2xl font-bold text-foreground">
              {mode === 'create' ? 'Nuevo Beneficiario' : 'Editar Beneficiario'}
            </h2>
            <p className="text-sm text-muted-foreground">
              {mode === 'create'
                ? 'Registre un nuevo proveedor, empleado o contratista'
                : `Editando: ${beneficiario?.nombre_completo}`}
            </p>
          </div>
        </div>
      </div>

      {/* Error global */}
      {submitError && (
        <Alert variant="destructive" className="mb-4">
          <AlertDescription>{submitError}</AlertDescription>
        </Alert>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">

            {/* Nota informativa sobre cambio de tipo (modo edición) */}
            {mode === 'edit' && (
              <div className="space-y-2">
                {cambiandoDesdeNomina ? (
                  <Alert variant="destructive" className="border-red-300 bg-red-50 dark:bg-red-950/30">
                    <AlertTriangle className="h-4 w-4 text-red-600" />
                    <AlertDescription className="text-red-700 dark:text-red-400 text-sm">
                      <strong>Atención:</strong> Este beneficiario tiene un vínculo activo en el módulo de Nómina como <strong>{TipoBeneficiarioLabels[tipoOriginal as TipoBeneficiario]}</strong>.
                      Cambiarlo a <strong>{tipoBenefActual ? TipoBeneficiarioLabels[tipoBenefActual as TipoBeneficiario] : '...'}</strong> puede afectar la liquidación de nómina.
                      Para formalizar el cambio, primero desvincúlelo en <strong>Nómina → Empleados</strong> y luego cree un nuevo vínculo con el tipo correcto.
                    </AlertDescription>
                  </Alert>
                ) : cambiandoTipo ? (
                  <Alert className="border-amber-200 bg-amber-50 dark:bg-amber-950/30">
                    <Info className="h-4 w-4 text-amber-600" />
                    <AlertDescription className="text-amber-700 dark:text-amber-400 text-sm">
                      Cambiando de <strong>{TipoBeneficiarioLabels[tipoOriginal as TipoBeneficiario]}</strong> → <strong>{tipoBenefActual ? TipoBeneficiarioLabels[tipoBenefActual as TipoBeneficiario] : '...'}</strong>.
                      Esto es válido, por ejemplo cuando un pasante/aprendiz firma contrato formal como contratista.
                    </AlertDescription>
                  </Alert>
                ) : null}
              </div>
            )}

            {/* SECCIÓN 1: Tipo de Beneficiario y Persona */}
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <User className="h-5 w-5 text-blue-500 dark:text-blue-400" />
                <h3 className="text-lg font-semibold text-foreground">Clasificación</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tipo de Beneficiario <span className="text-red-500">*</span></Label>
                  <Controller
                    name="tipo_beneficiario"
                    control={form.control}
                    render={({ field }) => (
                      <Select onValueChange={field.onChange} value={field.value ?? ''}>
                        <SelectTrigger className={errors.tipo_beneficiario ? 'border-red-500' : ''}>
                          <SelectValue placeholder="Seleccione tipo" />
                        </SelectTrigger>
                        <SelectContent>
                          {Object.entries(TipoBeneficiarioLabels).map(([key, label]) => (
                            <SelectItem key={key} value={key}>{label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.tipo_beneficiario && (
                    <p className="text-xs text-red-500">{errors.tipo_beneficiario.message}</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label>Tipo de Persona <span className="text-red-500">*</span></Label>
                  <Controller
                    name="tipo_persona"
                    control={form.control}
                    render={({ field }) => (
                      <Select onValueChange={field.onChange} value={field.value ?? ''}>
                        <SelectTrigger className={errors.tipo_persona ? 'border-red-500' : ''}>
                          <SelectValue placeholder="Seleccione tipo" />
                        </SelectTrigger>
                        <SelectContent>
                          {Object.entries(TipoPersonaLabels).map(([key, label]) => (
                            <SelectItem key={key} value={key}>{label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.tipo_persona && (
                    <p className="text-xs text-red-500">{errors.tipo_persona.message}</p>
                  )}
                </div>
              </div>
            </div>

            <Separator />

            {/* SECCIÓN 2: Identificación */}
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <IdCard className="h-5 w-5 text-purple-500 dark:text-purple-400" />
                <h3 className="text-lg font-semibold text-foreground">Identificación</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tipo de Identificación <span className="text-red-500">*</span></Label>
                  <Controller
                    name="tipo_identificacion"
                    control={form.control}
                    render={({ field }) => (
                      <Select onValueChange={field.onChange} value={field.value ?? ''}>
                        <SelectTrigger className={errors.tipo_identificacion ? 'border-red-500' : ''}>
                          <SelectValue placeholder="Seleccione tipo" />
                        </SelectTrigger>
                        <SelectContent>
                          {Object.entries(TipoIdentificacionLabels).map(([key, label]) => (
                            <SelectItem key={key} value={key}>{label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.tipo_identificacion && (
                    <p className="text-xs text-red-500">{errors.tipo_identificacion.message}</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label>Número de Identificación <span className="text-red-500">*</span></Label>
                  <Input
                    {...register('numero_identificacion')}
                    placeholder="Ej: 1234567890"
                    className={errors.numero_identificacion ? 'border-red-500' : ''}
                  />
                  {errors.numero_identificacion && (
                    <p className="text-xs text-red-500">{errors.numero_identificacion.message}</p>
                  )}
                </div>
              </div>
            </div>

            <Separator />

            {/* SECCIÓN 3: Datos Personales - CONDICIONAL */}
            {esPersonaNatural && (
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <User className="h-5 w-5 text-green-500 dark:text-green-400" />
                  <h3 className="text-lg font-semibold text-foreground">Datos Personales</h3>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Primer Nombre <span className="text-red-500">*</span></Label>
                    <Input {...register('primer_nombre')} placeholder="Juan" className={errors.primer_nombre ? 'border-red-500' : ''} />
                    {errors.primer_nombre && <p className="text-xs text-red-500">{errors.primer_nombre.message}</p>}
                  </div>
                  <div className="space-y-2">
                    <Label>Segundo Nombre</Label>
                    <Input {...register('segundo_nombre')} placeholder="Carlos" />
                  </div>
                  <div className="space-y-2">
                    <Label>Primer Apellido <span className="text-red-500">*</span></Label>
                    <Input {...register('primer_apellido')} placeholder="Pérez" className={errors.primer_apellido ? 'border-red-500' : ''} />
                    {errors.primer_apellido && <p className="text-xs text-red-500">{errors.primer_apellido.message}</p>}
                  </div>
                  <div className="space-y-2">
                    <Label>Segundo Apellido</Label>
                    <Input {...register('segundo_apellido')} placeholder="García" />
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <FechaHabilPicker
                      value={watch('fecha_nacimiento') || ''}
                      onChange={(val) => setValue('fecha_nacimiento', val)}
                      label="Fecha de Nacimiento"
                      soloHabiles={false}
                      error={errors.fecha_nacimiento?.message as string}
                    />
                  </div>
                </div>
                <Separator />
              </div>
            )}

            {esPersonaJuridica && (
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <Building2 className="h-5 w-5 text-emerald-500 dark:text-emerald-400" />
                  <h3 className="text-lg font-semibold text-foreground">Datos de Empresa</h3>
                </div>
                <div className="space-y-2">
                  <Label>Razón Social <span className="text-red-500">*</span></Label>
                  <Input
                    {...register('razon_social')}
                    placeholder="ACME CORPORATION S.A.S."
                    className={errors.razon_social ? 'border-red-500' : ''}
                  />
                  {errors.razon_social && <p className="text-xs text-red-500">{errors.razon_social.message}</p>}
                </div>
                <Separator />
              </div>
            )}

            {/* SECCIÓN 4: Dirección - OBLIGATORIO */}
            <div className="space-y-4 bg-amber-50 dark:bg-amber-950/30 p-4 rounded-lg border border-amber-200 dark:border-amber-800/50">
              <div className="flex items-center gap-2">
                <MapPin className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                <h3 className="text-lg font-semibold text-amber-800 dark:text-amber-200">Dirección - Campo Obligatorio</h3>
              </div>
              <div className="space-y-2">
                <Label htmlFor="direccion" className="text-amber-900 dark:text-amber-100">Dirección <span className="text-red-500 dark:text-red-400">*</span></Label>
                <Input
                  id="direccion"
                  {...register('direccion')}
                  placeholder="Calle 123 #45-67"
                  className={errors.direccion ? 'border-red-500 dark:border-red-400' : 'border-amber-300 dark:border-amber-700 dark:bg-slate-800/50'}
                />
                {errors.direccion && <p className="text-xs text-red-500 dark:text-red-400">{errors.direccion.message}</p>}
                <p className="text-xs text-amber-700 dark:text-amber-300">
                  ⚠️ La dirección es obligatoria y debe tener mínimo 10 caracteres
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label className="text-amber-900 dark:text-amber-100">Ciudad</Label>
                  <Input {...register('ciudad')} placeholder="Bogotá" className="border-amber-300 dark:border-amber-700 dark:bg-slate-800/50" />
                  {errors.ciudad && <p className="text-xs text-red-500 dark:text-red-400">{errors.ciudad.message}</p>}
                </div>
                <div className="space-y-2">
                  <Label className="text-amber-900 dark:text-amber-100">Departamento</Label>
                  <Input {...register('departamento')} placeholder="Cundinamarca" className="border-amber-300 dark:border-amber-700 dark:bg-slate-800/50" />
                  {errors.departamento && <p className="text-xs text-red-500 dark:text-red-400">{errors.departamento.message}</p>}
                </div>
              </div>
            </div>

            <Separator />

            {/* SECCIÓN 5: Contacto */}
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <Phone className="h-5 w-5 text-cyan-500 dark:text-cyan-400" />
                <h3 className="text-lg font-semibold text-foreground">Información de Contacto</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label><Mail className="inline h-4 w-4 mr-1" />Email</Label>
                  <Input type="email" {...register('email')} placeholder="correo@ejemplo.com" className={errors.email ? 'border-red-500' : ''} />
                  {errors.email && <p className="text-xs text-red-500">{errors.email.message}</p>}
                </div>
                <div className="space-y-2">
                  <Label><Phone className="inline h-4 w-4 mr-1" />Teléfono</Label>
                  <Input {...register('telefono')} placeholder="3001234567" className={errors.telefono ? 'border-red-500' : ''} />
                  {errors.telefono && <p className="text-xs text-red-500">{errors.telefono.message}</p>}
                </div>
              </div>
            </div>

            <Separator />

            {/* SECCIÓN 6: Información Adicional */}
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <Briefcase className="h-5 w-5 text-indigo-500 dark:text-indigo-400" />
                <h3 className="text-lg font-semibold text-foreground">Información Adicional</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Cargo</Label>
                  <Input {...register('cargo')} placeholder="Ej: Jefe de Presupuesto" />
                  {errors.cargo && <p className="text-xs text-red-500">{errors.cargo.message}</p>}
                </div>
                {watch('tipo_beneficiario') === TipoBeneficiario.EMPLEADO && (
                  <div className="space-y-2">
                    <Label>Clase de Vinculación</Label>
                    <Controller
                      name="clase_empleado"
                      control={form.control}
                      render={({ field }) => (
                        <Select onValueChange={field.onChange} value={field.value || ''}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar clase..." />
                          </SelectTrigger>
                          <SelectContent>
                            {Object.entries(ClaseEmpleadoLabels).map(([key, label]) => (
                              <SelectItem key={key} value={key}>{label}</SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                    />
                  </div>
                )}
                <div className="space-y-2">
                  <Label>Estado</Label>
                  <Controller
                    name="estado"
                    control={form.control}
                    render={({ field }) => (
                      <Select onValueChange={field.onChange} value={field.value ?? ''}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {Object.entries(EstadoBeneficiarioLabels).map(([key, label]) => (
                            <SelectItem key={key} value={key}>{label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                </div>
              </div>
            </div>

            {/* BOTONES DE ACCIÓN */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button
                type="button"
                variant="outline"
                onClick={handleCancel}
                disabled={isSubmitting}
              >
                <X className="h-4 w-4 mr-2" />
                Cancelar
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                <Save className="h-4 w-4 mr-2" />
                {isSubmitting
                  ? mode === 'create'
                    ? 'Creando...'
                    : 'Guardando...'
                  : mode === 'create'
                    ? 'Crear Beneficiario'
                    : 'Guardar Cambios'}
              </Button>
            </div>
      </form>
    </div>
  )
}
