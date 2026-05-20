/**
 * Componente de formulario para crear/editar empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Responsabilidades:
 * - Renderizar formulario de empresa
 * - Validar datos en tiempo real
 * - Manejar campos condicionales según tipo
 *
 * Cumple REGLAS_PROYECTO.md:
 * - Usa gesprecon-card-transparent
 * - Prop onBack obligatoria
 * - Botón de cerrar en header
 * - <400 líneas
 */

import { ArrowLeft, Save, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import type { UpdateEmpresaDTO } from '../types/empresa.types'
import { TipoEmpresa, SectorEmpresa } from '../types/empresa.types'
import { useEmpresaForm } from '../hooks/useEmpresaForm'
import { formComponents, cn } from '@/lib/theme'

// ============================================================================
// TIPOS
// ============================================================================

interface EmpresaFormProps {
  /**
   * Callback para regresar (OBLIGATORIO según REGLAS_PROYECTO.md)
   */
  onBack: () => void

  /**
   * Datos iniciales para edición
   */
  initialData?: UpdateEmpresaDTO

  /**
   * Modo del formulario
   */
  mode?: 'create' | 'edit'

  /**
   * Callback al guardar exitosamente
   */
  onSuccess?: () => void
}

// ============================================================================
// COMPONENTE
// ============================================================================

/**
 * Formulario reutilizable para crear/editar empresa
 */
export function EmpresaForm({
  onBack,
  initialData,
  mode = 'edit',
  onSuccess
}: EmpresaFormProps) {
  const { form, onSubmit, isSubmitting, submitError, clearError } = useEmpresaForm({
    mode,
    initialData,
    onSuccess: () => {
      onSuccess?.()
      onBack()
    },
    onCancel: onBack
  })

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors }
  } = form

  // Observar tipo de empresa para campos condicionales
  const tipoEmpresa = watch('tipo')

  return (
    <div className="gesprecon-card-transparent max-w-4xl mx-auto p-6 bg-pres-bg min-h-screen">
      {/* Header con botón de regreso */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={onBack}
            className="hover:bg-gesprecon-primary-100"
            type="button"
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <h2 className="text-xl font-semibold text-gesprecon-neutral-900">
              {mode === 'create' ? 'Crear Nueva Empresa' : 'Editar Empresa'}
            </h2>
            <p className="text-sm text-gesprecon-neutral-600">
              Complete los datos de la empresa
            </p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={onBack}
          className="hover:bg-gesprecon-neutral-200"
          type="button"
        >
          <X className="h-5 w-5" />
        </Button>
      </div>

      {/* Error general */}
      {submitError && (
        <Alert variant="destructive" className={formComponents.alert.container}>
          <AlertDescription className="flex items-center justify-between">
            <span>{submitError}</span>
            <Button
              variant="ghost"
              size="sm"
              onClick={clearError}
              className="h-auto p-1"
            >
              <X className="h-4 w-4" />
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className={formComponents.form.container}>
        {/* Fila 1: Nombre y Razón Social */}
        <div className={formComponents.form.fieldGroup.row}>
          <div className={formComponents.form.field.container}>
            <Label htmlFor="nombre" className={formComponents.label.default}>
              Nombre <span className={formComponents.label.requiredMark}>*</span>
              {mode === 'edit' && (
                <span className={formComponents.label.optionalMark}>(No editable)</span>
              )}
            </Label>
            <Input
              id="nombre"
              {...register('nombre')}
              placeholder="Ej: Hospital San José"
              disabled={mode === 'edit'}
              className={errors.nombre ? formComponents.input.error : formComponents.input.default}
            />
            {errors.nombre && (
              <p className={formComponents.help.error}>{errors.nombre.message}</p>
            )}
          </div>

          <div className={formComponents.form.field.container}>
            <Label htmlFor="razon_social" className={formComponents.label.default}>
              Razón Social <span className={formComponents.label.requiredMark}>*</span>
              {mode === 'edit' && (
                <span className={formComponents.label.optionalMark}>(No editable)</span>
              )}
            </Label>
            <Input
              id="razon_social"
              {...register('razon_social')}
              placeholder="Ej: Hospital San José S.A.S."
              disabled={mode === 'edit'}
              className={errors.razon_social ? formComponents.input.error : formComponents.input.default}
            />
            {errors.razon_social && (
              <p className={formComponents.help.error}>{errors.razon_social.message}</p>
            )}
          </div>
        </div>

        {/* Fila 2: Tipo y Sector */}
        <div className={formComponents.form.fieldGroup.row}>
          <div className={formComponents.form.field.container}>
            <Label htmlFor="tipo" className={formComponents.label.default}>
              Tipo de Empresa <span className={formComponents.label.requiredMark}>*</span>
              {mode === 'edit' && (
                <span className={formComponents.label.optionalMark}>(No editable)</span>
              )}
            </Label>
            <Select
              value={tipoEmpresa}
              onValueChange={(value) => form.setValue('tipo', value as TipoEmpresa)}
              disabled={mode === 'edit'}
            >
              <SelectTrigger className={cn(
                formComponents.select.trigger,
                errors.tipo && formComponents.select.triggerError
              )}>
                <SelectValue placeholder="Seleccione el tipo" />
              </SelectTrigger>
              <SelectContent className={formComponents.select.content}>
                <SelectItem value={TipoEmpresa.PUBLICA} className={formComponents.select.item}>
                  Pública
                </SelectItem>
                <SelectItem value={TipoEmpresa.EICE} className={formComponents.select.item}>
                  EICE (Empresa Industrial y Comercial del Estado)
                </SelectItem>
              </SelectContent>
            </Select>
            {errors.tipo && (
              <p className={formComponents.help.error}>{errors.tipo.message}</p>
            )}
            {mode === 'edit' && (
              <p className={formComponents.help.text}>
                El tipo de empresa solo puede ser modificado por el SuperAdmin
              </p>
            )}
          </div>

          <div className={formComponents.form.field.container}>
            <Label htmlFor="sector" className={formComponents.label.default}>
              Sector <span className={formComponents.label.requiredMark}>*</span>
              {mode === 'edit' && (
                <span className={formComponents.label.optionalMark}>(No editable)</span>
              )}
            </Label>
            <Select
              value={watch('sector')}
              onValueChange={(value) => form.setValue('sector', value as SectorEmpresa)}
              disabled={mode === 'edit'}
            >
              <SelectTrigger className={cn(
                formComponents.select.trigger,
                errors.sector && formComponents.select.triggerError
              )}>
                <SelectValue placeholder="Seleccione el sector" />
              </SelectTrigger>
              <SelectContent className={formComponents.select.content}>
                <SelectItem value={SectorEmpresa.EDUCACION} className={formComponents.select.item}>
                  Educación
                </SelectItem>
                <SelectItem value={SectorEmpresa.SALUD} className={formComponents.select.item}>
                  Salud
                </SelectItem>
                <SelectItem value={SectorEmpresa.TRANSPORTE} className={formComponents.select.item}>
                  Transporte
                </SelectItem>
                <SelectItem value={SectorEmpresa.SERVICIOS_PUBLICOS} className={formComponents.select.item}>
                  Servicios Públicos
                </SelectItem>
                <SelectItem value={SectorEmpresa.GOBIERNO} className={formComponents.select.item}>
                  Gobierno
                </SelectItem>
                <SelectItem value={SectorEmpresa.OTRO} className={formComponents.select.item}>
                  Otro
                </SelectItem>
              </SelectContent>
            </Select>
            {errors.sector && (
              <p className={formComponents.help.error}>{errors.sector.message}</p>
            )}
            {mode === 'edit' && (
              <p className={formComponents.help.text}>
                El sector solo puede ser modificado por el SuperAdmin
              </p>
            )}
          </div>
        </div>

        {/* Fila 3: Dirección */}
        <div className={formComponents.form.field.container}>
          <Label htmlFor="direccion" className={formComponents.label.default}>
            Dirección <span className={formComponents.label.requiredMark}>*</span>
          </Label>
          <Input
            id="direccion"
            {...register('direccion')}
            placeholder="Ej: Calle 123 #45-67, Bogotá D.C."
            className={errors.direccion ? formComponents.input.error : formComponents.input.default}
          />
          {errors.direccion && (
            <p className={formComponents.help.error}>{errors.direccion.message}</p>
          )}
        </div>

        {/* Fila 4: Teléfono y Email */}
        <div className={formComponents.form.fieldGroup.row}>
          <div className={formComponents.form.field.container}>
            <Label htmlFor="telefono" className={formComponents.label.default}>
              Teléfono <span className={formComponents.label.requiredMark}>*</span>
            </Label>
            <Input
              id="telefono"
              type="tel"
              {...register('telefono')}
              placeholder="Ej: (601) 123 4567"
              className={errors.telefono ? formComponents.input.error : formComponents.input.default}
            />
            {errors.telefono && (
              <p className={formComponents.help.error}>{errors.telefono.message}</p>
            )}
          </div>

          <div className={formComponents.form.field.container}>
            <Label htmlFor="email" className={formComponents.label.default}>
              Email <span className={formComponents.label.requiredMark}>*</span>
            </Label>
            <Input
              id="email"
              type="email"
              {...register('email')}
              placeholder="Ej: contacto@empresa.com"
              className={errors.email ? formComponents.input.error : formComponents.input.default}
            />
            {errors.email && (
              <p className={formComponents.help.error}>{errors.email.message}</p>
            )}
          </div>
        </div>

        {/* Fila 5: Sitio Web */}
        <div className={formComponents.form.field.container}>
          <Label htmlFor="sitio_web" className={formComponents.label.default}>
            Sitio Web 
            <span className={formComponents.label.optionalMark}>(Opcional)</span>
          </Label>
          <Input
            id="sitio_web"
            type="url"
            {...register('sitio_web')}
            placeholder="Ej: https://www.empresa.com"
            className={errors.sitio_web ? formComponents.input.error : formComponents.input.default}
          />
          {errors.sitio_web && (
            <p className={formComponents.help.error}>{errors.sitio_web.message}</p>
          )}
        </div>

        {/* Botones de acción */}
        <div className="flex items-center justify-end gap-3 pt-6 mt-6 border-t border-border">
          <Button
            type="button"
            variant="outline"
            onClick={onBack}
            disabled={isSubmitting}
          >
            Cancelar
          </Button>
          <Button
            type="submit"
            disabled={isSubmitting}
            className="!inline-flex !items-center !justify-center !gap-2 !rounded-md !text-sm !font-medium !h-9 !px-4 !py-2 !bg-gesprecon-primary-600 hover:!bg-gesprecon-primary-700 !text-white !transition-all disabled:!opacity-50 disabled:!pointer-events-none !shadow-sm"
          >
            <Save className="h-4 w-4" />
            {isSubmitting ? 'Guardando...' : mode === 'create' ? 'Crear' : 'Guardar Cambios'}
          </Button>
        </div>
      </form>
    </div>
  )
}
