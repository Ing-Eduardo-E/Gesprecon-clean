import { useState, useRef, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Card, CardContent, CardHeader, CardTitle
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Skeleton } from '@/components/ui/skeleton';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue
} from '@/components/ui/select';
import {
  Building2, MapPin, Phone, Mail, User2, Globe,
  Shield, AlertCircle, Briefcase, Hash, Clock,
  Pencil, X, Save, Upload, ImageIcon, CheckCircle2, Loader2
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import type { User } from '@/modules/autenticacion/types/auth.types';
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service';
import type { Empresa, UpdateEmpresaDTO, DepartamentoColombia } from '@/modules/gestion-empresas/types/empresa.types';
import { DEPARTAMENTO_LABELS } from '@/modules/gestion-empresas/types/empresa.types';
import { configuracionColors } from '../styles/configuracion-classes';

// ============================================================================
// Tipos internos
// ============================================================================

type FormData = {
  nombre: string;
  razon_social: string;
  email: string;
  telefono: string;
  direccion: string;
  representante_legal: string;
  cargo_representante: string;
  departamento: string;
  ciudad: string;
  codigo_dane_municipio: string;
  tipo_horario: string;
};

const HORARIO_LABELS: Record<string, string> = {
  LUN_VIE: 'Lunes a Viernes',
  LUN_SAB: 'Lunes a Sábados',
  MAR_SAB: 'Martes a Sábados',
  PERSONALIZADO: 'Personalizado',
};

// ============================================================================
// Sub-componentes de vista
// ============================================================================

function CampoVista({
  label,
  value,
  icon: Icon,
}: {
  label: string;
  value?: string | number | null;
  icon?: React.ElementType;
}) {
  if (value === undefined || value === null || value === '') return null;
  return (
    <div className='flex flex-col gap-1'>
      <p className='text-xs text-muted-foreground flex items-center gap-1'>
        {Icon && <Icon className='h-3 w-3' />}
        {label}
      </p>
      <p className='text-sm font-medium text-foreground'>{value}</p>
    </div>
  );
}

function CampoEdicion({
  label,
  name,
  value,
  onChange,
  required,
  type = 'text',
  placeholder,
}: {
  label: string;
  name: keyof FormData;
  value: string;
  onChange: (name: keyof FormData, value: string) => void;
  required?: boolean;
  type?: string;
  placeholder?: string;
}) {
  return (
    <div className='flex flex-col gap-1.5'>
      <Label htmlFor={name} className='text-xs text-muted-foreground'>
        {label}
        {required && <span className='text-destructive ml-0.5'>*</span>}
      </Label>
      <Input
        id={name}
        type={type}
        value={value}
        onChange={(e) => onChange(name, e.target.value)}
        className='h-8 text-sm'
        placeholder={placeholder || label}
      />
    </div>
  );
}

// ============================================================================
// Sección de card (modo vista o edición)
// ============================================================================

function SeccionCard({
  title,
  icon: Icon,
  children,
  editing,
}: {
  title: string;
  icon: React.ElementType;
  children: React.ReactNode;
  editing?: boolean;
}) {
  return (
    <Card className={cn(editing && 'ring-1 ring-emerald-200 dark:ring-emerald-800/60')}>
      <CardHeader className='pb-3'>
        <CardTitle className='flex items-center gap-2 text-base'>
          <div className={cn('h-7 w-7 rounded-lg flex items-center justify-center', configuracionColors.entidad.bgIcon)}>
            <Icon className={cn('h-4 w-4', configuracionColors.entidad.icon)} />
          </div>
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className='grid grid-cols-2 md:grid-cols-3 gap-4'>
          {children}
        </div>
      </CardContent>
    </Card>
  );
}

// ============================================================================
// Zona de subida de logotipo
// ============================================================================

function LogoUploadZone({
  currentUrl,
  onFileSelect,
  preview,
  onClearPreview,
  uploading,
}: {
  currentUrl?: string | null;
  onFileSelect: (file: File) => void;
  preview: string | null;
  onClearPreview: () => void;
  uploading: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFile = useCallback(
    (file: File) => {
      if (!file.type.startsWith('image/')) return;
      onFileSelect(file);
    },
    [onFileSelect]
  );

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const displayUrl = preview || currentUrl;

  return (
    <div className='flex flex-col gap-3'>
      {/* Preview */}
      <div
        className={cn(
          'relative border-2 border-dashed rounded-xl flex items-center justify-center overflow-hidden transition-all',
          dragOver
            ? 'border-emerald-400 bg-emerald-50 dark:bg-emerald-950/40'
            : 'border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/50',
          'h-36 cursor-pointer group'
        )}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
      >
        {displayUrl ? (
          <>
            <img
              src={displayUrl}
              alt='Logotipo'
              className='max-h-28 max-w-full object-contain p-2'
            />
            {/* Overlay en hover */}
            <div className='absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity'>
              <div className='text-white text-center'>
                <Upload className='h-6 w-6 mx-auto mb-1' />
                <p className='text-xs font-medium'>Cambiar logo</p>
              </div>
            </div>
          </>
        ) : (
          <div className='text-center text-muted-foreground'>
            <ImageIcon className='h-8 w-8 mx-auto mb-2 opacity-40' />
            <p className='text-xs'>Arrastra aquí o haz clic</p>
            <p className='text-[10px] mt-0.5 opacity-60'>PNG, JPG, SVG (máx 2 MB)</p>
          </div>
        )}
        {uploading && (
          <div className='absolute inset-0 bg-black/50 flex items-center justify-center'>
            <Loader2 className='h-6 w-6 text-white animate-spin' />
          </div>
        )}
      </div>

      <input
        ref={inputRef}
        type='file'
        accept='image/*'
        aria-label='Seleccionar logotipo de la entidad'
        className='hidden'
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) handleFile(f);
        }}
      />

      <div className='flex gap-2'>
        <Button
          type='button'
          variant='outline'
          size='sm'
          className={cn('flex-1 text-xs gap-1.5', configuracionColors.entidad.icon)}
          onClick={() => inputRef.current?.click()}
          disabled={uploading}
        >
          <Upload className='h-3.5 w-3.5' />
          Seleccionar imagen
        </Button>
        {preview && (
          <Button
            type='button'
            variant='ghost'
            size='sm'
            onClick={(e) => { e.stopPropagation(); onClearPreview(); }}
            className='text-xs'
          >
            <X className='h-3.5 w-3.5' />
          </Button>
        )}
      </div>
    </div>
  );
}

// ============================================================================
// Skeleton de carga
// ============================================================================

function SkeletonCard() {
  return (
    <Card>
      <CardHeader className='pb-3'><Skeleton className='h-5 w-40' /></CardHeader>
      <CardContent>
        <div className='grid grid-cols-2 md:grid-cols-3 gap-4'>
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className='flex flex-col gap-2'>
              <Skeleton className='h-3 w-20' />
              <Skeleton className='h-4 w-32' />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

// ============================================================================
// Utilidades
// ============================================================================

function buildFormData(empresa: Empresa | undefined, user: User | null): FormData {
  return {
    nombre: empresa?.nombre ?? user?.empresa?.nombre ?? '',
    razon_social: empresa?.razon_social ?? '',
    email: empresa?.email ?? '',
    telefono: empresa?.telefono ?? '',
    direccion: empresa?.direccion ?? '',
    representante_legal: empresa?.representante_legal ?? '',
    cargo_representante: empresa?.cargo_representante ?? '',
    departamento: empresa?.departamento ?? '',
    ciudad: empresa?.ciudad ?? '',
    codigo_dane_municipio: empresa?.codigo_dane_municipio ?? '',
    tipo_horario: empresa?.tipo_horario ?? '',
  };
}

// ============================================================================
// Página principal
// ============================================================================

export function InformacionEntidadPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const esEICE = user?.empresa?.tipo === 'EICE';

  // Estado de UI
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState<FormData | null>(null);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoPreview, setLogoPreview] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // ---- Queries ----
  const { data: empresa, isLoading, error } = useQuery<Empresa, Error>({
    queryKey: ['empresa-detalle'],
    queryFn: () => empresaService.getEmpresa(),
    staleTime: 5 * 60 * 1000,
  });

  // ---- Mutation: actualizar datos ----
  const updateMutation = useMutation({
    mutationFn: (data: UpdateEmpresaDTO) => empresaService.updateEmpresa(data),
    onSuccess: async (updated) => {
      // Si hay logo pendiente, subirlo ahora
      if (logoFile) {
        await uploadLogoMutation.mutateAsync(logoFile);
      } else {
        await queryClient.invalidateQueries({ queryKey: ['empresa-detalle'] });
        setIsEditing(false);
        setSuccessMessage('Información actualizada correctamente');
        setTimeout(() => setSuccessMessage(null), 5000);
      }
    },
  });

  // ---- Mutation: subir logo ----
  const uploadLogoMutation = useMutation({
    mutationFn: (file: File) => empresaService.uploadLogo(file),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['empresa-detalle'] });
      setLogoFile(null);
      setLogoPreview(null);
      setIsEditing(false);
      setSuccessMessage('Información y logotipo actualizados correctamente');
      setTimeout(() => setSuccessMessage(null), 5000);
    },
  });

  // ---- Handlers ----
  const handleStartEdit = () => {
    setFormData(buildFormData(empresa, user));
    setIsEditing(true);
    setSuccessMessage(null);
  };

  const handleCancelEdit = () => {
    setIsEditing(false);
    setFormData(null);
    setLogoFile(null);
    setLogoPreview(null);
  };

  const handleFieldChange = (name: keyof FormData, value: string) => {
    setFormData((prev) => prev ? { ...prev, [name]: value } : prev);
  };

  const handleLogoSelect = (file: File) => {
    setLogoFile(file);
    setLogoPreview(URL.createObjectURL(file));
  };

  const handleClearLogoPreview = () => {
    setLogoFile(null);
    if (logoPreview) URL.revokeObjectURL(logoPreview);
    setLogoPreview(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData) return;

    const dto: UpdateEmpresaDTO = {};
    // Campos requeridos: solo incluir si tienen valor
    if (formData.nombre.trim()) dto.nombre = formData.nombre.trim();
    if (formData.email.trim()) dto.email = formData.email.trim();
    if (formData.departamento) dto.departamento = formData.departamento as DepartamentoColombia;
    if (formData.ciudad.trim()) dto.ciudad = formData.ciudad.trim();
    // Campos opcionales: incluir siempre (permiten blank=True en el modelo)
    dto.razon_social = formData.razon_social.trim();
    dto.telefono = formData.telefono.trim();
    dto.direccion = formData.direccion.trim();
    dto.representante_legal = formData.representante_legal.trim();
    dto.cargo_representante = formData.cargo_representante.trim();
    dto.codigo_dane_municipio = formData.codigo_dane_municipio.trim();
    // tipo_horario: solo incluir si tiene valor válido (tiene choices sin blank=True)
    if (formData.tipo_horario) dto.tipo_horario = formData.tipo_horario;

    // Si solo hay cambio de logo (sin otros cambios de datos), subir directamente
    const hasDataChanges = Object.keys(dto).length > 0;
    if (!hasDataChanges && logoFile) {
      uploadLogoMutation.mutate(logoFile);
    } else {
      updateMutation.mutate(dto);
    }
  };

  const isSaving = updateMutation.isPending || uploadLogoMutation.isPending;
  const saveError = updateMutation.error || uploadLogoMutation.error;

  // ---- Loading state ----
  if (isLoading) {
    return (
      <div className='p-6 space-y-6'>
        <div className='space-y-1'>
          <Skeleton className='h-7 w-64' />
          <Skeleton className='h-4 w-48' />
        </div>
        <SkeletonCard />
        <SkeletonCard />
      </div>
    );
  }

  if (error) {
    return (
      <div className='p-6'>
        <Alert variant='destructive'>
          <AlertCircle className='h-4 w-4' />
          <AlertDescription>
            Error al cargar la información de la entidad: {error.message}
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  const tipoDisplay = esEICE
    ? 'Empresa Industrial y Comercial del Estado (EICE)'
    : 'Entidad Pública Descentralizada';

  const fd = formData!;

  return (
    <form onSubmit={handleSubmit}>
      <div className='p-6 space-y-6 bg-background min-h-screen'>

        {/* ── Encabezado ── */}
        <div className='flex items-start justify-between gap-4'>
          <div>
            <h1 className='text-2xl font-bold text-foreground flex items-center gap-2'>
              <div className={cn('h-9 w-9 rounded-xl flex items-center justify-center', configuracionColors.moduleIcon)}>
                <Building2 className='h-5 w-5 text-white' />
              </div>
              Información de la Entidad
            </h1>
            <p className='text-muted-foreground text-sm mt-1'>
              {isEditing
                ? 'Editando datos — guarda los cambios cuando termines'
                : 'Datos generales registrados en el sistema'}
            </p>
          </div>
          <div className='flex items-center gap-2 flex-shrink-0'>
            <Badge
              className={cn('text-sm px-3 py-1', esEICE ? configuracionColors.estados.activo : configuracionColors.estados.info)}
            >
              {esEICE ? 'EICE' : 'Pública'}
            </Badge>
            {!isEditing ? (
              <Button
                type='button'
                size='sm'
                variant='outline'
                className={cn('gap-1.5', configuracionColors.entidad.icon)}
                onClick={handleStartEdit}
              >
                <Pencil className='h-3.5 w-3.5' />
                Editar
              </Button>
            ) : (
              <div className='flex gap-2'>
                <Button
                  type='button'
                  size='sm'
                  variant='ghost'
                  onClick={handleCancelEdit}
                  disabled={isSaving}
                  className='gap-1.5'
                >
                  <X className='h-3.5 w-3.5' />
                  Cancelar
                </Button>
                <Button
                  type='submit'
                  size='sm'
                  disabled={isSaving}
                  className={cn('gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white')}
                >
                  {isSaving ? (
                    <Loader2 className='h-3.5 w-3.5 animate-spin' />
                  ) : (
                    <Save className='h-3.5 w-3.5' />
                  )}
                  {isSaving ? 'Guardando...' : 'Guardar cambios'}
                </Button>
              </div>
            )}
          </div>
        </div>

        {/* ── Mensaje de éxito ── */}
        {successMessage && (
          <Alert className='border-emerald-200 bg-emerald-50 dark:bg-emerald-950/30 dark:border-emerald-800/50'>
            <CheckCircle2 className={cn('h-4 w-4', configuracionColors.entidad.icon)} />
            <AlertDescription className={configuracionColors.entidad.text}>
              {successMessage}
            </AlertDescription>
          </Alert>
        )}

        {/* ── Error de guardado ── */}
        {saveError && (
          <Alert variant='destructive'>
            <AlertCircle className='h-4 w-4' />
            <AlertDescription>
              {(saveError as Error).message || 'Error al guardar los cambios'}
            </AlertDescription>
          </Alert>
        )}

        {/* ══════════════════════════════════════════════ */}
        {/* Logotipo                                       */}
        {/* ══════════════════════════════════════════════ */}
        <Card className={cn(isEditing && 'ring-1 ring-emerald-200 dark:ring-emerald-800/60')}>
          <CardHeader className='pb-3'>
            <CardTitle className='flex items-center gap-2 text-base'>
              <div className={cn('h-7 w-7 rounded-lg flex items-center justify-center', configuracionColors.entidad.bgIcon)}>
                <ImageIcon className={cn('h-4 w-4', configuracionColors.entidad.icon)} />
              </div>
              Logotipo de la Entidad
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isEditing ? (
              <div className='max-w-xs'>
                <p className='text-xs text-muted-foreground mb-3'>
                  El logotipo aparecerá en todos los reportes generados por el sistema.
                  Se recomienda imagen con fondo transparente (PNG) o SVG.
                </p>
                <LogoUploadZone
                  currentUrl={empresa?.logotipo_url}
                  onFileSelect={handleLogoSelect}
                  preview={logoPreview}
                  onClearPreview={handleClearLogoPreview}
                  uploading={uploadLogoMutation.isPending}
                />
              </div>
            ) : empresa?.logotipo_url ? (
              <div className='flex items-center gap-6'>
                <div className='h-24 w-48 border rounded-lg flex items-center justify-center bg-slate-50 dark:bg-slate-900 overflow-hidden p-2'>
                  <img
                    src={empresa.logotipo_url}
                    alt={`Logo ${empresa.nombre}`}
                    className='max-h-20 max-w-full object-contain'
                  />
                </div>
                <div>
                  <p className='font-semibold text-lg'>{empresa.nombre}</p>
                  {empresa.razon_social && empresa.razon_social !== empresa.nombre && (
                    <p className='text-sm text-muted-foreground'>{empresa.razon_social}</p>
                  )}
                  <p className={cn('text-xs mt-1', configuracionColors.estados.completo, 'px-2 py-0.5 rounded-full inline-block')}>
                    Logotipo configurado
                  </p>
                </div>
              </div>
            ) : (
              <div className='flex items-center gap-4 text-muted-foreground'>
                <div className='h-24 w-48 border-2 border-dashed rounded-lg flex flex-col items-center justify-center bg-slate-50 dark:bg-slate-900'>
                  <ImageIcon className='h-8 w-8 opacity-30' />
                  <p className='text-xs mt-1 opacity-60'>Sin logotipo</p>
                </div>
                <div>
                  <p className='font-semibold text-foreground'>{empresa?.nombre ?? user?.empresa?.nombre}</p>
                  <p className='text-xs mt-1 text-muted-foreground'>
                    Haz clic en <strong>Editar</strong> para agregar un logotipo
                  </p>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* ══════════════════════════════════════════════ */}
        {/* Identificación                                 */}
        {/* ══════════════════════════════════════════════ */}
        <SeccionCard title='Identificación' icon={Hash} editing={isEditing}>
          {isEditing ? (
            <>
              <CampoEdicion label='Nombre' name='nombre' value={fd.nombre} onChange={handleFieldChange} required />
              <CampoEdicion label='Razón Social' name='razon_social' value={fd.razon_social} onChange={handleFieldChange} />
              {/* NIT — solo lectura */}
              <div className='flex flex-col gap-1.5'>
                <Label className='text-xs text-muted-foreground'>NIT <span className='text-xs text-slate-400'>(no editable)</span></Label>
                <Input value={empresa?.nit ?? user?.empresa?.nit ?? ''} disabled className='h-8 text-sm opacity-60' />
              </div>
              {/* Tipo — solo lectura */}
              <div className='flex flex-col gap-1.5'>
                <Label className='text-xs text-muted-foreground'>Tipo de Entidad <span className='text-xs text-slate-400'>(no editable)</span></Label>
                <Input value={tipoDisplay} disabled className='h-8 text-sm opacity-60' />
              </div>
              {empresa?.nuid && (
                <div className='flex flex-col gap-1.5'>
                  <Label className='text-xs text-muted-foreground'>NUID (SUI) <span className='text-xs text-slate-400'>(no editable)</span></Label>
                  <Input value={empresa.nuid} disabled className='h-8 text-sm opacity-60' />
                </div>
              )}
            </>
          ) : (
            <>
              <CampoVista label='Nombre' value={empresa?.nombre ?? user?.empresa?.nombre} />
              {empresa?.razon_social && empresa.razon_social !== empresa.nombre && (
                <CampoVista label='Razón Social' value={empresa.razon_social} />
              )}
              <CampoVista label='NIT' value={empresa?.nit ?? user?.empresa?.nit} />
              <div className='flex flex-col gap-1'>
                <p className='text-xs text-muted-foreground flex items-center gap-1'>
                  <Shield className='h-3 w-3' />
                  Tipo de Entidad
                </p>
                <p className='text-sm font-medium text-foreground'>{tipoDisplay}</p>
              </div>
              {empresa?.nuid && <CampoVista label='NUID (SUI)' value={empresa.nuid} icon={Globe} />}
              {empresa?.nups && <CampoVista label='NUPS (SUI)' value={empresa.nups} icon={Globe} />}
            </>
          )}
        </SeccionCard>

        {/* ══════════════════════════════════════════════ */}
        {/* Ubicación                                      */}
        {/* ══════════════════════════════════════════════ */}
        <SeccionCard title='Ubicación' icon={MapPin} editing={isEditing}>
          {isEditing ? (
            <>
              {/* Departamento select */}
              <div className='flex flex-col gap-1.5'>
                <Label className='text-xs text-muted-foreground'>Departamento</Label>
                <Select
                  value={fd.departamento}
                  onValueChange={(v) => handleFieldChange('departamento', v)}
                >
                  <SelectTrigger className='h-8 text-sm'>
                    <SelectValue placeholder='Seleccionar...' />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(DEPARTAMENTO_LABELS).map(([key, label]) => (
                      <SelectItem key={key} value={key}>{label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <CampoEdicion label='Ciudad / Municipio' name='ciudad' value={fd.ciudad} onChange={handleFieldChange} />
              <CampoEdicion label='Dirección' name='direccion' value={fd.direccion} onChange={handleFieldChange} />
              <CampoEdicion label='Código DANE' name='codigo_dane_municipio' value={fd.codigo_dane_municipio} onChange={handleFieldChange} placeholder='Ej: 52001' />
            </>
          ) : (
            <>
              <CampoVista label='Departamento' value={empresa?.departamento ? DEPARTAMENTO_LABELS[empresa.departamento] ?? empresa.departamento : undefined} />
              <CampoVista label='Ciudad / Municipio' value={empresa?.ciudad} />
              <CampoVista label='Dirección' value={empresa?.direccion} />
              {empresa?.codigo_dane_municipio && (
                <CampoVista label='Código DANE' value={empresa.codigo_dane_municipio} />
              )}
            </>
          )}
        </SeccionCard>

        {/* ══════════════════════════════════════════════ */}
        {/* Contacto                                       */}
        {/* ══════════════════════════════════════════════ */}
        <SeccionCard title='Contacto' icon={Phone} editing={isEditing}>
          {isEditing ? (
            <>
              <CampoEdicion label='Email Corporativo' name='email' value={fd.email} onChange={handleFieldChange} type='email' required />
              <CampoEdicion label='Teléfono' name='telefono' value={fd.telefono} onChange={handleFieldChange} placeholder='Ej: 3001234567' />
            </>
          ) : (
            <>
              <CampoVista label='Email Corporativo' value={empresa?.email} icon={Mail} />
              <CampoVista label='Teléfono' value={empresa?.telefono} icon={Phone} />
            </>
          )}
        </SeccionCard>

        {/* ══════════════════════════════════════════════ */}
        {/* Representación Legal                           */}
        {/* ══════════════════════════════════════════════ */}
        <SeccionCard title='Representación Legal' icon={Briefcase} editing={isEditing}>
          {isEditing ? (
            <>
              <CampoEdicion label='Representante Legal' name='representante_legal' value={fd.representante_legal} onChange={handleFieldChange} />
              <CampoEdicion label='Cargo' name='cargo_representante' value={fd.cargo_representante} onChange={handleFieldChange} />
            </>
          ) : (
            <>
              {empresa?.representante_legal ? (
                <CampoVista label='Representante Legal' value={empresa.representante_legal} icon={User2} />
              ) : (
                <div className='flex flex-col gap-1 col-span-2'>
                  <p className='text-xs text-muted-foreground'>Representante Legal</p>
                  <p className='text-sm text-muted-foreground italic'>No configurado</p>
                </div>
              )}
              {empresa?.cargo_representante && (
                <CampoVista label='Cargo' value={empresa.cargo_representante} />
              )}
            </>
          )}
        </SeccionCard>

        {/* ══════════════════════════════════════════════ */}
        {/* Configuración Laboral (solo si existe o en edición) */}
        {/* ══════════════════════════════════════════════ */}
        {(empresa?.tipo_horario || isEditing) && (
          <SeccionCard title='Configuración Laboral' icon={Clock} editing={isEditing}>
            {isEditing ? (
              <>
                <div className='flex flex-col gap-1.5'>
                  <Label className='text-xs text-muted-foreground'>Tipo de Horario</Label>
                  <Select
                    value={fd.tipo_horario || ''}
                    onValueChange={(v) => handleFieldChange('tipo_horario', v)}
                  >
                    <SelectTrigger className='h-8 text-sm'>
                      <SelectValue placeholder='Seleccionar...' />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value='LUN_VIE'>Lunes a Viernes</SelectItem>
                      <SelectItem value='LUN_SAB'>Lunes a Sábados</SelectItem>
                      <SelectItem value='MAR_SAB'>Martes a Sábados</SelectItem>
                      <SelectItem value='PERSONALIZADO'>Personalizado</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </>
            ) : (
              <>
                <CampoVista label='Tipo de Horario' value={empresa?.tipo_horario ? (HORARIO_LABELS[empresa.tipo_horario] ?? empresa.tipo_horario) : undefined} />
                {empresa?.dia_limite_pago_mes !== undefined && (
                  <CampoVista label='Día límite pago' value={empresa.dia_limite_pago_mes} />
                )}
                {empresa?.dia_inicio_rango_pago !== undefined && (
                  <CampoVista
                    label='Rango de pago'
                    value={`Del ${empresa.dia_inicio_rango_pago} al ${empresa.dia_fin_rango_pago} de cada mes`}
                  />
                )}
              </>
            )}
          </SeccionCard>
        )}

        {/* ── Nota informativa (solo en modo vista) ── */}
        {!isEditing && (
          <Alert>
            <Shield className='h-4 w-4' />
            <AlertDescription>
              <p>Los campos <strong>NIT</strong>, <strong>tipo de entidad</strong> y códigos SUI son de solo lectura. Para modificarlos, contacte al SuperAdmin de GESPRECON.</p>
            </AlertDescription>
          </Alert>
        )}

        {/* ── Botón guardar inferior (modo edición) ── */}
        {isEditing && (
          <div className='flex justify-end gap-3 pt-2 border-t'>
            <Button
              type='button'
              variant='ghost'
              onClick={handleCancelEdit}
              disabled={isSaving}
            >
              Cancelar
            </Button>
            <Button
              type='submit'
              disabled={isSaving}
              className='bg-emerald-600 hover:bg-emerald-700 text-white gap-2'
            >
              {isSaving ? <Loader2 className='h-4 w-4 animate-spin' /> : <Save className='h-4 w-4' />}
              {isSaving ? 'Guardando...' : 'Guardar todos los cambios'}
            </Button>
          </div>
        )}

      </div>
    </form>
  );
}

export default InformacionEntidadPage;
