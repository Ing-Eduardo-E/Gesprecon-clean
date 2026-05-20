/**
 * EditarEmpresaDialog.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Modal para editar empresa desde SuperAdmin
 *
 * Responsabilidades:
 * - Formulario completo de edición de empresa
 * - Validación integrada
 * - Submit con datos modificados
 * - Campos EICE readonly (nit, tipo, nuid, nups)
 */

import { useState, useEffect, type FormEvent } from 'react'
import { Save } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useEditarEmpresaSuperAdmin } from '../hooks/useEditarEmpresaSuperAdmin'
import type { EmpresaConEstadisticas, EditarEmpresaSuperAdminDTO } from '../types/superadmin.types'
import { TipoEmpresa, DepartamentoColombia, DEPARTAMENTO_LABELS, ServicioPublico } from '@/modules/gestion-empresas/types/empresa.types'
import { formComponents, cn } from '@/lib/theme'
import { ImageUpload } from './ImageUpload'

// ============================================================================
// TYPES
// ============================================================================

interface EditarEmpresaDialogProps {
  /**
   * Empresa a editar
   */
  empresa: EmpresaConEstadisticas | null

  /**
   * Estado del diálogo
   */
  open: boolean

  /**
   * Callback al cerrar
   */
  onOpenChange: (open: boolean) => void

  /**
   * Callback al editar exitosamente
   */
  onSuccess?: () => void
}

// ============================================================================
// COMPONENTE
// ============================================================================

export function EditarEmpresaDialog({
  empresa,
  open,
  onOpenChange,
  onSuccess
}: EditarEmpresaDialogProps) {
  // ---------------------------------------------------------------------------
  // Estado del formulario
  // ---------------------------------------------------------------------------

  const [formData, setFormData] = useState<Partial<EditarEmpresaSuperAdminDTO>>({
    nombre: '',
    razon_social: '',
    departamento: undefined,  // Inicializar sin valor para evitar cambio controlled/uncontrolled
    ciudad: '',
    direccion: '',
    codigo_dane_municipio: '',
    telefono: '',
    email: '',
    representante_legal: '',
    cargo_representante: '',
    servicios: [],
    logotipo: null
  })

  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  // ---------------------------------------------------------------------------
  // Hooks
  // ---------------------------------------------------------------------------

  const { editarEmpresa, isEditing, error, clearError } = useEditarEmpresaSuperAdmin({
    onEditSuccess: () => {
      onOpenChange(false)
      onSuccess?.()
    },
    onError: () => {
      // Error ya manejado por el hook
    }
  })

  // ---------------------------------------------------------------------------
  // Effects
  // ---------------------------------------------------------------------------

  // Cargar datos de la empresa cuando se abre el diálogo
  useEffect(() => {
    if (empresa && open) {
      setFormData({
        nombre: empresa.nombre,
        razon_social: empresa.razon_social,
        departamento: empresa.departamento,
        ciudad: empresa.ciudad,
        direccion: empresa.direccion,
        codigo_dane_municipio: empresa.codigo_dane_municipio || '',
        telefono: empresa.telefono,
        email: empresa.email,
        representante_legal: empresa.representante_legal || '',
        cargo_representante: empresa.cargo_representante || '',
        servicios: empresa.servicios || [],
        logotipo: null  // No cargar archivo, solo se usa para nuevos uploads
      })
      setValidationErrors({})
    }
  }, [empresa, open])

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleChange = (field: keyof EditarEmpresaSuperAdminDTO, value: unknown) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
    // Limpiar error de validación al cambiar
    if (validationErrors[field]) {
      setValidationErrors((prev) => {
        const newErrors = { ...prev }
        delete newErrors[field]
        return newErrors
      })
    }
  }

  const handleServicioToggle = (servicio: ServicioPublico) => {
    const currentServicios = formData.servicios || []
    const newServicios = currentServicios.includes(servicio)
      ? currentServicios.filter(s => s !== servicio)
      : [...currentServicios, servicio]
    handleChange('servicios', newServicios)
  }

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {}

    if (!formData.nombre?.trim()) errors.nombre = 'Nombre es requerido'
    if (!formData.razon_social?.trim()) errors.razon_social = 'Razón social es requerida'
    if (!formData.departamento) errors.departamento = 'Departamento es requerido'
    if (!formData.ciudad?.trim()) errors.ciudad = 'Ciudad es requerida'
    if (!formData.direccion?.trim()) errors.direccion = 'Dirección es requerida'
    if (!formData.telefono?.trim()) errors.telefono = 'Teléfono es requerido'
    if (!formData.email?.trim()) errors.email = 'Email es requerido'
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = 'Email inválido'
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()

    if (!validateForm() || !empresa) return

    // Solo enviar campos que cambiaron
    const cambios: Partial<EditarEmpresaSuperAdminDTO> = {}

    if (formData.nombre !== empresa.nombre) cambios.nombre = formData.nombre
    if (formData.razon_social !== empresa.razon_social) cambios.razon_social = formData.razon_social
    if (formData.departamento !== empresa.departamento) cambios.departamento = formData.departamento
    if (formData.ciudad !== empresa.ciudad) cambios.ciudad = formData.ciudad
    if (formData.direccion !== empresa.direccion) cambios.direccion = formData.direccion
    if (formData.codigo_dane_municipio !== (empresa.codigo_dane_municipio || '')) {
      cambios.codigo_dane_municipio = formData.codigo_dane_municipio
    }
    if (formData.telefono !== empresa.telefono) cambios.telefono = formData.telefono
    if (formData.email !== empresa.email) cambios.email = formData.email
    if (formData.representante_legal !== (empresa.representante_legal || '')) {
      cambios.representante_legal = formData.representante_legal
    }
    if (formData.cargo_representante !== (empresa.cargo_representante || '')) {
      cambios.cargo_representante = formData.cargo_representante
    }

    // Comparar servicios (solo si hay cambios)
    const serviciosActuales = empresa.servicios || []
    const serviciosNuevos = formData.servicios || []
    const serviciosCambiaron =
      serviciosActuales.length !== serviciosNuevos.length ||
      serviciosActuales.some(s => !serviciosNuevos.includes(s)) ||
      serviciosNuevos.some(s => !serviciosActuales.includes(s))

    if (serviciosCambiaron) {
      cambios.servicios = serviciosNuevos
    }

    // Incluir logotipo si hay un archivo nuevo
    if (formData.logotipo instanceof File) {
      cambios.logotipo = formData.logotipo
    }

    // Si no hay cambios, cerrar el diálogo
    if (Object.keys(cambios).length === 0) {
      onOpenChange(false)
      return
    }

    await editarEmpresa(empresa.id, cambios)
  }

  const handleCancel = () => {
    setFormData({
      nombre: '',
      razon_social: '',
      departamento: undefined,  // Mantener consistencia con estado inicial
      ciudad: '',
      direccion: '',
      codigo_dane_municipio: '',
      telefono: '',
      email: '',
      representante_legal: '',
      cargo_representante: '',
      servicios: [],
      logotipo: null
    })
    setValidationErrors({})
    clearError()
    onOpenChange(false)
  }

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------

  const isEICE = empresa?.tipo === TipoEmpresa.EICE

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  if (!empresa) return null

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className={formComponents.dialog.content}>
        <DialogHeader>
          <DialogTitle className={formComponents.dialog.title}>
            Editar Empresa
          </DialogTitle>
          <DialogDescription className={formComponents.dialog.description}>
            Modifique la información de {empresa.nombre}. NIT y Tipo no son editables.
          </DialogDescription>
        </DialogHeader>

        {/* Error general */}
        {error && (
          <Alert variant="destructive" className={formComponents.alert.error}>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        <form onSubmit={handleSubmit} className={formComponents.form.container}>
          {/* SECCIÓN: INFORMACIÓN BÁSICA */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Información Básica
            </h3>

            {/* NIT (readonly) */}
            <div className={formComponents.form.field.container}>
              <Label htmlFor="nit" className={formComponents.label.default}>NIT</Label>
              <Input
                id="nit"
                value={empresa.nit}
                disabled
                className={formComponents.input.disabled}
              />
              <p className={formComponents.help.text}>
                El NIT no puede ser modificado
              </p>
            </div>

            {/* Nombre y Razón Social */}
            <div className={formComponents.form.fieldGroup.row}>
              <div className={formComponents.form.field.container}>
                <Label htmlFor="nombre" className={formComponents.label.required}>
                  Nombre <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="nombre"
                  value={formData.nombre || ''}
                  onChange={(e) => handleChange('nombre', e.target.value)}
                  placeholder="Ej: Hospital San José"
                  className={cn(
                    formComponents.input.default,
                    validationErrors.nombre && formComponents.input.error
                  )}
                />
                {validationErrors.nombre && (
                  <p className={formComponents.help.error}>{validationErrors.nombre}</p>
                )}
              </div>

              <div className={formComponents.form.field.container}>
                <Label htmlFor="razon_social" className={formComponents.label.required}>
                  Razón Social <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="razon_social"
                  value={formData.razon_social || ''}
                  onChange={(e) => handleChange('razon_social', e.target.value)}
                  placeholder="Ej: Hospital San José S.A.S."
                  className={cn(
                    formComponents.input.default,
                    validationErrors.razon_social && formComponents.input.error
                  )}
                />
                {validationErrors.razon_social && (
                  <p className={formComponents.help.error}>{validationErrors.razon_social}</p>
                )}
              </div>
            </div>

            {/* Logotipo */}
            <ImageUpload
              label="Logotipo de la Empresa"
              currentImage={empresa.logotipo_url}
              onFileSelect={(file) => handleChange('logotipo', file)}
              maxSizeMB={2}
              helpText="Formato: JPG, PNG, SVG, WEBP. Tamaño máx: 2MB. Opcional."
            />

            {/* Tipo (readonly) */}
            <div className={formComponents.form.field.container}>
              <Label htmlFor="tipo" className={formComponents.label.default}>Tipo de Empresa</Label>
              <Select value={empresa.tipo} disabled>
                <SelectTrigger className={formComponents.input.disabled}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={TipoEmpresa.PUBLICA}>Empresa Pública Descentralizada</SelectItem>
                  <SelectItem value={TipoEmpresa.EICE}>Empresa Industrial y Comercial del Estado (EICE)</SelectItem>
                </SelectContent>
              </Select>
              <p className={formComponents.help.text}>
                El tipo de empresa no puede ser modificado
              </p>
            </div>
          </div>

          {/* SECCIÓN: UBICACIÓN */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Ubicación
            </h3>

            {/* Departamento y Ciudad */}
            <div className={formComponents.form.fieldGroup.row}>
              <div className={formComponents.form.field.container}>
                <Label htmlFor="departamento" className={formComponents.label.required}>
                  Departamento <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Select
                  value={formData.departamento}
                  onValueChange={(value) => handleChange('departamento', value as DepartamentoColombia)}
                >
                  <SelectTrigger className={cn(
                    formComponents.select.trigger,
                    validationErrors.departamento && formComponents.select.triggerError
                  )}>
                    <SelectValue placeholder="Seleccione el departamento" />
                  </SelectTrigger>
                  <SelectContent className={formComponents.select.content}>
                    {Object.entries(DEPARTAMENTO_LABELS).map(([key, label]) => (
                      <SelectItem key={key} value={key} className={formComponents.select.item}>{label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {validationErrors.departamento && (
                  <p className={formComponents.help.error}>{validationErrors.departamento}</p>
                )}
              </div>

              <div className={formComponents.form.field.container}>
                <Label htmlFor="ciudad" className={formComponents.label.required}>
                  Ciudad/Municipio <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="ciudad"
                  value={formData.ciudad || ''}
                  onChange={(e) => handleChange('ciudad', e.target.value)}
                  placeholder="Ej: Bogotá D.C."
                  className={cn(
                    formComponents.input.default,
                    validationErrors.ciudad && formComponents.input.error
                  )}
                />
                {validationErrors.ciudad && (
                  <p className={formComponents.help.error}>{validationErrors.ciudad}</p>
                )}
              </div>
            </div>

            {/* Dirección y Código DANE */}
            <div className={formComponents.form.fieldGroup.row}>
              <div className={formComponents.form.field.container}>
                <Label htmlFor="direccion" className={formComponents.label.required}>
                  Dirección <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="direccion"
                  value={formData.direccion || ''}
                  onChange={(e) => handleChange('direccion', e.target.value)}
                  placeholder="Ej: Calle 123 #45-67"
                  className={cn(
                    formComponents.input.default,
                    validationErrors.direccion && formComponents.input.error
                  )}
                />
                {validationErrors.direccion && (
                  <p className={formComponents.help.error}>{validationErrors.direccion}</p>
                )}
              </div>

              <div className={formComponents.form.field.container}>
                <Label htmlFor="codigo_dane_municipio" className={formComponents.label.optional}>
                  Código DANE Municipio <span className={formComponents.label.optionalMark}>(Opcional)</span>
                </Label>
                <Input
                  id="codigo_dane_municipio"
                  value={formData.codigo_dane_municipio || ''}
                  onChange={(e) => handleChange('codigo_dane_municipio', e.target.value)}
                  placeholder="Ej: 11001"
                  className={formComponents.input.default}
                />
              </div>
            </div>
          </div>

          {/* SECCIÓN: CONTACTO */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Información de Contacto
            </h3>

            <div className={formComponents.form.fieldGroup.row}>
              <div className={formComponents.form.field.container}>
                <Label htmlFor="telefono" className={formComponents.label.required}>
                  Teléfono <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="telefono"
                  type="tel"
                  value={formData.telefono || ''}
                  onChange={(e) => handleChange('telefono', e.target.value)}
                  placeholder="Ej: (601) 123 4567"
                  className={cn(
                    formComponents.input.default,
                    validationErrors.telefono && formComponents.input.error
                  )}
                />
                {validationErrors.telefono && (
                  <p className={formComponents.help.error}>{validationErrors.telefono}</p>
                )}
              </div>

              <div className={formComponents.form.field.container}>
                <Label htmlFor="email" className={formComponents.label.required}>
                  Email Corporativo <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email || ''}
                  onChange={(e) => handleChange('email', e.target.value)}
                  placeholder="Ej: contacto@empresa.gov.co"
                  className={cn(
                    formComponents.input.default,
                    validationErrors.email && formComponents.input.error
                  )}
                />
                {validationErrors.email && (
                  <p className={formComponents.help.error}>{validationErrors.email}</p>
                )}
              </div>
            </div>
          </div>

          {/* SECCIÓN: REPRESENTACIÓN LEGAL */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Representación Legal
            </h3>

            <div className={formComponents.form.fieldGroup.row}>
              <div className={formComponents.form.field.container}>
                <Label htmlFor="representante_legal" className={formComponents.label.optional}>
                  Representante Legal <span className={formComponents.label.optionalMark}>(Opcional)</span>
                </Label>
                <Input
                  id="representante_legal"
                  value={formData.representante_legal || ''}
                  onChange={(e) => handleChange('representante_legal', e.target.value)}
                  placeholder="Ej: Juan Pérez García"
                  className={formComponents.input.default}
                />
              </div>

              <div className={formComponents.form.field.container}>
                <Label htmlFor="cargo_representante" className={formComponents.label.optional}>
                  Cargo del Representante <span className={formComponents.label.optionalMark}>(Opcional)</span>
                </Label>
                <Input
                  id="cargo_representante"
                  value={formData.cargo_representante || ''}
                  onChange={(e) => handleChange('cargo_representante', e.target.value)}
                  placeholder="Ej: Director General"
                  className={formComponents.input.default}
                />
              </div>
            </div>
          </div>

          {/* SECCIÓN: INFORMACIÓN EICE */}
          {isEICE && (
            <div className={formComponents.form.section.highlighted}>
              <h3 className={formComponents.form.section.highlightedTitle}>
                Información EICE - Superintendencia de Servicios Públicos
              </h3>

              <div className={formComponents.form.fieldGroup.row}>
                {/* NUID (readonly) */}
                <div className={formComponents.form.field.container}>
                  <Label htmlFor="nuid" className={formComponents.label.default}>NUID</Label>
                  <Input
                    id="nuid"
                    value={empresa.nuid || 'N/A'}
                    disabled
                    className={formComponents.input.disabled}
                  />
                  <p className={formComponents.help.text}>
                    Número de Identificación ante SSP (no editable)
                  </p>
                </div>

                {/* NUPS (readonly) */}
                <div className={formComponents.form.field.container}>
                  <Label htmlFor="nups" className={formComponents.label.default}>NUPS</Label>
                  <Input
                    id="nups"
                    value={empresa.nups || 'N/A'}
                    disabled
                    className={formComponents.input.disabled}
                  />
                  <p className={formComponents.help.text}>
                    Número Único de Prestadores del Servicio de Aseo (no editable)
                  </p>
                </div>
              </div>

              {/* Servicios (editables) */}
              <div className={formComponents.form.field.container}>
                <Label className={formComponents.label.default}>
                  Servicios Públicos Prestados
                </Label>
                <div className={formComponents.checkbox.grid}>
                  {Object.values(ServicioPublico).map((servicio) => (
                    <div key={servicio} className="flex items-center space-x-2">
                      <Checkbox
                        id={`servicio-${servicio}`}
                        checked={formData.servicios?.includes(servicio) || false}
                        onCheckedChange={() => handleServicioToggle(servicio)}
                      />
                      <label
                        htmlFor={`servicio-${servicio}`}
                        className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                      >
                        {servicio}
                      </label>
                    </div>
                  ))}
                </div>
                <p className={formComponents.help.text}>
                  Seleccione los servicios públicos que presta la empresa
                </p>
              </div>
            </div>
          )}

          {/* Botones de acción */}
          <div className={formComponents.dialog.footer}>
            <button
              type="button"
              onClick={handleCancel}
              disabled={isEditing}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 border-2 border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50 disabled:pointer-events-none"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={isEditing}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-semibold transition-all duration-200 bg-[#2563eb] text-white shadow-md hover:shadow-lg hover:bg-[#1d4ed8] disabled:opacity-75 disabled:cursor-wait disabled:pointer-events-none"
            >
              <Save className="h-4 w-4" />
              {isEditing ? 'Guardando...' : 'Guardar Cambios'}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
