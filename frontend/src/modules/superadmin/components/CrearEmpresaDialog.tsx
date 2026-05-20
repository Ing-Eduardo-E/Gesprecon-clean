/**
 * CrearEmpresaDialog.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Modal para crear nueva empresa desde SuperAdmin
 *
 * Responsabilidades:
 * - Formulario completo de empresa + admin user
 * - Validación integrada
 * - Submit con datos combinados
 * - Soporte para campos específicos de EICE
 */

import { useState, type FormEvent } from 'react'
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
import { useCrearEmpresaSuperAdmin } from '../hooks/useCrearEmpresaSuperAdmin'
import type { CrearEmpresaSuperAdminDTO } from '../types/superadmin.types'
import { TipoEmpresa, SectorEmpresa, DepartamentoColombia, ServicioPublico, DEPARTAMENTO_LABELS, SECTOR_LABELS } from '@/modules/gestion-empresas/types/empresa.types'
import { formComponents } from '@/lib/theme'
import { ImageUpload } from './ImageUpload'
import { logger } from '@/utils/logger'

// ============================================================================
// TYPES
// ============================================================================

interface CrearEmpresaDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (data?: Record<string, unknown>) => void
}

// ============================================================================
// COMPONENTE
// ============================================================================

export function CrearEmpresaDialog({
  open,
  onOpenChange,
  onSuccess
}: CrearEmpresaDialogProps) {
  // ---------------------------------------------------------------------------
  // Estado del formulario
  // ---------------------------------------------------------------------------

  const [formData, setFormData] = useState<Partial<CrearEmpresaSuperAdminDTO>>({
    nit: '',
    nombre: '',
    razon_social: '',
    tipo: undefined,
    sector: undefined,
    departamento: undefined,
    ciudad: '',
    direccion: '',
    codigo_dane_municipio: '',
    telefono: '',
    email: '',
    representante_legal: '',
    cargo_representante: '',
    servicios: [],
    nuid: '',
    nups: '',
    logotipo: null,
    admin_first_name: '',
    admin_last_name: '',
    admin_email: '',
    crear_vigencia_inicial: true,
    anio_vigencia_inicial: new Date().getFullYear()
  })

  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  // ---------------------------------------------------------------------------
  // Hooks
  // ---------------------------------------------------------------------------

  const { crearEmpresa, isCreating, error, clearError } = useCrearEmpresaSuperAdmin({
    onSuccess: () => {
      onOpenChange(false)
      onSuccess?.()
      resetForm()
    }
  })

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const resetForm = () => {
    setFormData({
      nit: '',
      nombre: '',
      razon_social: '',
      tipo: undefined,
      sector: undefined,
      departamento: undefined,
      ciudad: '',
      direccion: '',
      codigo_dane_municipio: '',
      telefono: '',
      email: '',
      representante_legal: '',
      cargo_representante: '',
      servicios: [],
      nuid: '',
      nups: '',
      logotipo: null,
      admin_first_name: '',
      admin_last_name: '',
      admin_email: '',
      crear_vigencia_inicial: true,
      anio_vigencia_inicial: new Date().getFullYear()
    })
    setValidationErrors({})
  }

  const handleChange = (field: keyof CrearEmpresaSuperAdminDTO, value: unknown) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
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

    // Validar empresa
    if (!formData.nit?.trim()) errors.nit = 'NIT es requerido'
    if (!formData.nombre?.trim()) errors.nombre = 'Nombre es requerido'
    if (!formData.razon_social?.trim()) errors.razon_social = 'Razón social es requerida'
    if (!formData.tipo) errors.tipo = 'Tipo es requerido'
    if (!formData.sector) errors.sector = 'Sector es requerido'
    if (!formData.departamento) errors.departamento = 'Departamento es requerido'
    if (!formData.ciudad?.trim()) errors.ciudad = 'Ciudad es requerida'
    if (!formData.direccion?.trim()) errors.direccion = 'Dirección es requerida'
    if (!formData.telefono?.trim()) errors.telefono = 'Teléfono es requerido'
    if (!formData.email?.trim()) errors.email = 'Email es requerido'
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = 'Email inválido'
    }

    // Validaciones específicas EICE
    if (formData.tipo === TipoEmpresa.EICE) {
      if (!formData.nuid?.trim()) {
        errors.nuid = 'NUID es obligatorio para empresas EICE'
      }
      if (formData.servicios?.includes(ServicioPublico.ASEO) && !formData.nups?.trim()) {
        errors.nups = 'NUPS es obligatorio para empresas EICE que prestan servicio de ASEO'
      }
    }

    // Validar admin
    if (!formData.admin_first_name?.trim()) {
      errors.admin_first_name = 'Nombre del admin es requerido'
    }
    if (!formData.admin_last_name?.trim()) {
      errors.admin_last_name = 'Apellido del admin es requerido'
    }
    if (!formData.admin_email?.trim()) {
      errors.admin_email = 'Email del admin es requerido'
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.admin_email)) {
      errors.admin_email = 'Email del admin inválido'
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()

    if (!validateForm()) return

    if (import.meta.env.DEV) {
      // eslint-disable-next-line no-console
      logger.debug('📝 FormData antes de enviar:', formData)
    }

    await crearEmpresa(formData as CrearEmpresaSuperAdminDTO)
  }

  const handleCancel = () => {
    resetForm()
    clearError()
    onOpenChange(false)
  }

  const isEICE = formData.tipo === TipoEmpresa.EICE

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className={formComponents.dialog.content}>
        <DialogHeader>
          <DialogTitle className={formComponents.dialog.title}>
            Crear Nueva Empresa
          </DialogTitle>
          <DialogDescription className={formComponents.dialog.description}>
            Complete la información de la empresa. Se creará automáticamente el usuario admin
            y la vigencia inicial.
          </DialogDescription>
        </DialogHeader>

        {/* Error general */}
        {error && (
          <Alert variant="destructive" className={formComponents.alert.error}>
            <AlertDescription>
              {error}
            </AlertDescription>
          </Alert>
        )}

        <form onSubmit={handleSubmit} className={formComponents.form.container}>
          {/* SECCIÓN: INFORMACIÓN BÁSICA */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Información Básica
            </h3>

            {/* NIT */}
            <div className="space-y-2">
              <Label htmlFor="nit">
                NIT <span className="text-red-500">*</span>
              </Label>
              <Input
                id="nit"
                value={formData.nit || ''}
                onChange={(e) => handleChange('nit', e.target.value)}
                placeholder="Ej: 900123456-7"
                className={validationErrors.nit ? 'border-red-500' : ''}
              />
              {validationErrors.nit && (
                <p className="text-sm text-red-500">{validationErrors.nit}</p>
              )}
            </div>

            {/* Nombre y Razón Social */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="nombre">
                  Nombre <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="nombre"
                  value={formData.nombre || ''}
                  onChange={(e) => handleChange('nombre', e.target.value)}
                  placeholder="Ej: Hospital San José"
                  className={validationErrors.nombre ? 'border-red-500' : ''}
                />
                {validationErrors.nombre && (
                  <p className="text-sm text-red-500">{validationErrors.nombre}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="razon_social">
                  Razón Social <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="razon_social"
                  value={formData.razon_social || ''}
                  onChange={(e) => handleChange('razon_social', e.target.value)}
                  placeholder="Ej: Hospital San José S.A.S."
                  className={validationErrors.razon_social ? 'border-red-500' : ''}
                />
                {validationErrors.razon_social && (
                  <p className="text-sm text-red-500">{validationErrors.razon_social}</p>
                )}
              </div>
            </div>

            {/* Logotipo */}
            <ImageUpload
              label="Logotipo de la Empresa"
              onFileSelect={(file) => handleChange('logotipo', file)}
              maxSizeMB={2}
              helpText="Formato: JPG, PNG, SVG, WEBP. Tamaño máx: 2MB. Opcional."
            />

            {/* Tipo */}
            <div className="space-y-2">
              <Label htmlFor="tipo">
                Tipo de Empresa <span className="text-red-500">*</span>
              </Label>
              <Select
                value={formData.tipo}
                onValueChange={(value) => handleChange('tipo', value as TipoEmpresa)}
              >
                <SelectTrigger className={validationErrors.tipo ? 'border-red-500' : ''}>
                  <SelectValue placeholder="Seleccione el tipo" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={TipoEmpresa.PUBLICA}>Empresa Pública Descentralizada</SelectItem>
                  <SelectItem value={TipoEmpresa.EICE}>Empresa Industrial y Comercial del Estado (EICE)</SelectItem>
                </SelectContent>
              </Select>
              {validationErrors.tipo && (
                <p className="text-sm text-red-500">{validationErrors.tipo}</p>
              )}
            </div>

            {/* Sector */}
            <div className="space-y-2">
              <Label htmlFor="sector">
                Sector <span className="text-red-500">*</span>
              </Label>
              <Select
                value={formData.sector}
                onValueChange={(value) => handleChange('sector', value as SectorEmpresa)}
              >
                <SelectTrigger className={validationErrors.sector ? 'border-red-500' : ''}>
                  <SelectValue placeholder="Seleccione el sector" />
                </SelectTrigger>
                <SelectContent>
                  {Object.entries(SECTOR_LABELS).map(([key, label]) => (
                    <SelectItem key={key} value={key}>{label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {validationErrors.sector && (
                <p className="text-sm text-red-500">{validationErrors.sector}</p>
              )}
            </div>
          </div>

          {/* SECCIÓN: UBICACIÓN */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Ubicación
            </h3>

            {/* Departamento y Ciudad */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="departamento">
                  Departamento <span className="text-red-500">*</span>
                </Label>
                <Select
                  value={formData.departamento}
                  onValueChange={(value) => handleChange('departamento', value as DepartamentoColombia)}
                >
                  <SelectTrigger className={validationErrors.departamento ? 'border-red-500' : ''}>
                    <SelectValue placeholder="Seleccione el departamento" />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(DEPARTAMENTO_LABELS).map(([key, label]) => (
                      <SelectItem key={key} value={key}>{label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {validationErrors.departamento && (
                  <p className="text-sm text-red-500">{validationErrors.departamento}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="ciudad">
                  Ciudad/Municipio <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="ciudad"
                  value={formData.ciudad || ''}
                  onChange={(e) => handleChange('ciudad', e.target.value)}
                  placeholder="Ej: Bogotá D.C."
                  className={validationErrors.ciudad ? 'border-red-500' : ''}
                />
                {validationErrors.ciudad && (
                  <p className="text-sm text-red-500">{validationErrors.ciudad}</p>
                )}
              </div>
            </div>

            {/* Dirección y Código DANE */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="direccion">
                  Dirección <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="direccion"
                  value={formData.direccion || ''}
                  onChange={(e) => handleChange('direccion', e.target.value)}
                  placeholder="Ej: Calle 123 #45-67"
                  className={validationErrors.direccion ? 'border-red-500' : ''}
                />
                {validationErrors.direccion && (
                  <p className="text-sm text-red-500">{validationErrors.direccion}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="codigo_dane_municipio">Código DANE Municipio</Label>
                <Input
                  id="codigo_dane_municipio"
                  value={formData.codigo_dane_municipio || ''}
                  onChange={(e) => handleChange('codigo_dane_municipio', e.target.value)}
                  placeholder="Ej: 11001 (Bogotá)"
                />
              </div>
            </div>
          </div>

          {/* SECCIÓN: CONTACTO */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Contacto
            </h3>

            {/* Teléfono y Email */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="telefono">
                  Teléfono <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="telefono"
                  type="tel"
                  value={formData.telefono || ''}
                  onChange={(e) => handleChange('telefono', e.target.value)}
                  placeholder="Ej: (601) 123 4567"
                  className={validationErrors.telefono ? 'border-red-500' : ''}
                />
                {validationErrors.telefono && (
                  <p className="text-sm text-red-500">{validationErrors.telefono}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="email">
                  Email <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email || ''}
                  onChange={(e) => handleChange('email', e.target.value)}
                  placeholder="Ej: contacto@empresa.com"
                  className={validationErrors.email ? 'border-red-500' : ''}
                />
                {validationErrors.email && (
                  <p className="text-sm text-red-500">{validationErrors.email}</p>
                )}
              </div>
            </div>
          </div>

          {/* SECCIÓN: REPRESENTACIÓN LEGAL */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Representación Legal
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="representante_legal">Representante Legal</Label>
                <Input
                  id="representante_legal"
                  value={formData.representante_legal || ''}
                  onChange={(e) => handleChange('representante_legal', e.target.value)}
                  placeholder="Ej: Juan Pérez García"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="cargo_representante">Cargo del Representante</Label>
                <Input
                  id="cargo_representante"
                  value={formData.cargo_representante || ''}
                  onChange={(e) => handleChange('cargo_representante', e.target.value)}
                  placeholder="Ej: Gerente General"
                />
              </div>
            </div>
          </div>

          {/* SECCIÓN: CAMPOS ESPECÍFICOS EICE */}
          {isEICE && (
            <div className={formComponents.form.section.highlighted}>
              <h3 className={formComponents.form.section.highlightedTitle}>
                Información EICE - Superintendencia de Servicios Públicos
              </h3>

              {/* NUID y NUPS */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="nuid">
                    NUID <span className="text-red-500">*</span>
                  </Label>
                  <Input
                    id="nuid"
                    value={formData.nuid || ''}
                    onChange={(e) => handleChange('nuid', e.target.value)}
                    placeholder="Número de Identificación ante SSP"
                    className={validationErrors.nuid ? 'border-red-500' : ''}
                  />
                  {validationErrors.nuid && (
                    <p className="text-sm text-red-500">{validationErrors.nuid}</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="nups">
                    NUPS {formData.servicios?.includes(ServicioPublico.ASEO) && <span className="text-red-500">*</span>}
                  </Label>
                  <Input
                    id="nups"
                    value={formData.nups || ''}
                    onChange={(e) => handleChange('nups', e.target.value)}
                    placeholder="Número Único Prestador Servicio Aseo"
                    className={validationErrors.nups ? 'border-red-500' : ''}
                  />
                  {validationErrors.nups && (
                    <p className="text-sm text-red-500">{validationErrors.nups}</p>
                  )}
                </div>
              </div>

              {/* Servicios Públicos */}
              <div className="space-y-2">
                <Label>Servicios Públicos que Presta</Label>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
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
              </div>
            </div>
          )}

          {/* SECCIÓN: DATOS DEL ADMINISTRADOR */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>
              Datos del Administrador
            </h3>

            {/* Nombre y Apellido */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="admin_first_name">
                  Nombre <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="admin_first_name"
                  value={formData.admin_first_name || ''}
                  onChange={(e) => handleChange('admin_first_name', e.target.value)}
                  placeholder="Ej: Juan"
                  className={validationErrors.admin_first_name ? 'border-red-500' : ''}
                />
                {validationErrors.admin_first_name && (
                  <p className="text-sm text-red-500">{validationErrors.admin_first_name}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="admin_last_name">
                  Apellido <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="admin_last_name"
                  value={formData.admin_last_name || ''}
                  onChange={(e) => handleChange('admin_last_name', e.target.value)}
                  placeholder="Ej: Pérez"
                  className={validationErrors.admin_last_name ? 'border-red-500' : ''}
                />
                {validationErrors.admin_last_name && (
                  <p className="text-sm text-red-500">{validationErrors.admin_last_name}</p>
                )}
              </div>
            </div>

            {/* Email */}
            <div className="space-y-2">
              <Label htmlFor="admin_email">
                Email <span className="text-red-500">*</span>
              </Label>
              <Input
                id="admin_email"
                type="email"
                value={formData.admin_email || ''}
                onChange={(e) => handleChange('admin_email', e.target.value)}
                placeholder="Ej: admin@empresa.com"
                className={validationErrors.admin_email ? 'border-red-500' : ''}
              />
              {validationErrors.admin_email && (
                <p className="text-sm text-red-500">{validationErrors.admin_email}</p>
              )}
            </div>

            {/* Mensaje informativo sobre contraseña */}
            <Alert className="bg-blue-50 border-blue-200 dark:bg-blue-950/20 dark:border-blue-800">
              <AlertDescription className="text-sm text-blue-800 dark:text-blue-200">
                ℹ️ <strong>Contraseña temporal:</strong> Se generará automáticamente una contraseña segura
                y se enviará por correo electrónico al administrador. El administrador deberá cambiarla
                en su primer inicio de sesión.
              </AlertDescription>
            </Alert>
          </div>

          {/* Botones de acción */}
          <div className={formComponents.dialog.footer}>
            <button
              type="button"
              onClick={handleCancel}
              disabled={isCreating}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 border-2 border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50 disabled:pointer-events-none"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={isCreating}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-semibold transition-all duration-200 bg-[#2563eb] text-white shadow-md hover:shadow-lg hover:bg-[#1d4ed8] disabled:opacity-75 disabled:cursor-wait disabled:pointer-events-none"
            >
              <Save className="h-4 w-4" />
              {isCreating ? 'Creando...' : 'Crear Empresa'}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
