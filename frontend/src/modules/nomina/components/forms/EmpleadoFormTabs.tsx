import React from 'react'
import { UseFormRegister, FieldErrors, UseFormWatch, UseFormSetValue } from 'react-hook-form'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { AlertCircle } from 'lucide-react'
import { cn } from '@/lib/theme'
import { n, inputCls, dateCls } from '../../styles/nomina-classes'
import { FormData } from './EmpleadoFormSchema'

interface EFTabProps {
  register: UseFormRegister<FormData>
  errors: FieldErrors<FormData>
  watch: UseFormWatch<FormData>
  setValue: UseFormSetValue<FormData>
  catalogos?: Record<string, { id: number; nombre: string }[]> | null
  loadingCatalogos: boolean
}

// ── Tab: Información Personal ─────────────────────────────────────────────────
export const TabPersonal: React.FC<EFTabProps> = ({ register, errors, watch, setValue }) => {
  return (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Tipo Documento */}
                  <div className="space-y-1.5">
                    <Label htmlFor="tipo_documento" className={n.label}>Tipo de Documento *</Label>
                    <Select
                      value={watch('tipo_documento')}
                      onValueChange={(value) => setValue('tipo_documento', value as FormData['tipo_documento'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="CC">Cédula de Ciudadanía</SelectItem>
                        <SelectItem value="CE">Cédula de Extranjería</SelectItem>
                        <SelectItem value="PA">Pasaporte</SelectItem>
                        <SelectItem value="TI">Tarjeta de Identidad</SelectItem>
                      </SelectContent>
                    </Select>
                    {errors.tipo_documento && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.tipo_documento.message}</p>
                    )}
                  </div>

                  {/* Número Documento */}
                  <div className="space-y-1.5">
                    <Label htmlFor="numero_documento" className={n.label}>Número de Documento *</Label>
                    <Input
                      {...register('numero_documento')}
                      placeholder="Ej: 1234567890"
                      className={inputCls(!!errors.numero_documento)}
                    />
                    {errors.numero_documento && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.numero_documento.message}</p>
                    )}
                  </div>

                  {/* Primer Nombre */}
                  <div className="space-y-1.5">
                    <Label htmlFor="primer_nombre" className={n.label}>Primer Nombre *</Label>
                    <Input
                      {...register('primer_nombre')}
                      placeholder="Ej: Juan"
                      className={inputCls(!!errors.primer_nombre)}
                    />
                    {errors.primer_nombre && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.primer_nombre.message}</p>
                    )}
                  </div>

                  {/* Segundo Nombre */}
                  <div className="space-y-1.5">
                    <Label htmlFor="segundo_nombre" className={n.label}>Segundo Nombre</Label>
                    <Input
                      {...register('segundo_nombre')}
                      placeholder="Ej: Carlos"
                      className={n.input}
                    />
                  </div>

                  {/* Primer Apellido */}
                  <div className="space-y-1.5">
                    <Label htmlFor="primer_apellido" className={n.label}>Primer Apellido *</Label>
                    <Input
                      {...register('primer_apellido')}
                      placeholder="Ej: García"
                      className={inputCls(!!errors.primer_apellido)}
                    />
                    {errors.primer_apellido && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.primer_apellido.message}</p>
                    )}
                  </div>

                  {/* Segundo Apellido */}
                  <div className="space-y-1.5">
                    <Label htmlFor="segundo_apellido" className={n.label}>Segundo Apellido</Label>
                    <Input
                      {...register('segundo_apellido')}
                      placeholder="Ej: Pérez"
                      className={n.input}
                    />
                  </div>

                  {/* Fecha Nacimiento */}
                  <div className="space-y-1.5">
                    <Label htmlFor="fecha_nacimiento" className={n.label}>Fecha de Nacimiento *</Label>
                    <Input
                      type="date"
                      {...register('fecha_nacimiento')}
                      className={cn(dateCls(), !!errors.fecha_nacimiento && 'border-red-400 dark:border-red-600')}
                    />
                    {errors.fecha_nacimiento && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.fecha_nacimiento.message}</p>
                    )}
                  </div>

                  {/* Género */}
                  <div className="space-y-1.5">
                    <Label htmlFor="genero" className={n.label}>Género *</Label>
                    <Select
                      value={watch('genero')}
                      onValueChange={(value) => setValue('genero', value as FormData['genero'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="M">Masculino</SelectItem>
                        <SelectItem value="F">Femenino</SelectItem>
                        <SelectItem value="O">Otro</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Estado Civil */}
                  <div className="space-y-1.5">
                    <Label htmlFor="estado_civil" className={n.label}>Estado Civil *</Label>
                    <Select
                      value={watch('estado_civil')}
                      onValueChange={(value) => setValue('estado_civil', value as FormData['estado_civil'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="S">Soltero(a)</SelectItem>
                        <SelectItem value="C">Casado(a)</SelectItem>
                        <SelectItem value="U">Unión Libre</SelectItem>
                        <SelectItem value="V">Viudo(a)</SelectItem>
                        <SelectItem value="D">Divorciado(a)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Email */}
                  <div className="space-y-1.5">
                    <Label htmlFor="email" className={n.label}>Email</Label>
                    <Input
                      type="email"
                      {...register('email')}
                      placeholder="ejemplo@correo.com"
                      className={inputCls(!!errors.email)}
                    />
                    {errors.email && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.email.message}</p>
                    )}
                  </div>

                  {/* Teléfono */}
                  <div className="space-y-1.5">
                    <Label htmlFor="telefono" className={n.label}>Teléfono</Label>
                    <Input
                      {...register('telefono')}
                      placeholder="3001234567"
                      className={n.input}
                    />
                  </div>

                  {/* Dirección */}
                  <div className="space-y-1.5">
                    <Label htmlFor="direccion" className={n.label}>Dirección</Label>
                    <Input
                      {...register('direccion')}
                      placeholder="Calle 123 #45-67"
                      className={n.input}
                    />
                  </div>

                  {/* Ciudad */}
                  <div className="space-y-1.5">
                    <Label htmlFor="ciudad" className={n.label}>Ciudad</Label>
                    <Input
                      {...register('ciudad')}
                      placeholder="Bogotá"
                      className={n.input}
                    />
                  </div>
                </div>
  )
}

// ── Tab: Información Bancaria ─────────────────────────────────────────────────
export const TabBancaria: React.FC<EFTabProps> = ({ register, watch, setValue, catalogos, loadingCatalogos }) => {
  return (<>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Banco */}
                  <div className="space-y-1.5">
                    <Label htmlFor="banco" className={n.label}>Banco</Label>
                    <Select
                      value={watch('banco')?.toString() || ''}
                      onValueChange={(value) => setValue('banco', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar banco..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.bancos?.map((banco) => (
                            <SelectItem key={banco.id} value={banco.id.toString()}>
                              {banco.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Tipo Cuenta */}
                  <div className="space-y-1.5">
                    <Label htmlFor="tipo_cuenta" className={n.label}>Tipo de Cuenta</Label>
                    <Select
                      value={watch('tipo_cuenta') || ''}
                      onValueChange={(value) => setValue('tipo_cuenta', value as FormData['tipo_cuenta'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar tipo..." />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="AHORROS">Ahorros</SelectItem>
                        <SelectItem value="CORRIENTE">Corriente</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Número Cuenta */}
                  <div className="space-y-1.5 md:col-span-2">
                    <Label htmlFor="numero_cuenta" className={n.label}>Número de Cuenta</Label>
                    <Input
                      {...register('numero_cuenta')}
                      placeholder="Ej: 1234567890"
                      className={n.input}
                    />
                  </div>
                </div>

                <Alert className={n.alertInfo}>
                  <AlertCircle className={cn('h-4 w-4', n.alertInfoIcon)} />
                  <AlertDescription>
                    La información bancaria es opcional pero necesaria para la dispersión de nómina.
                  </AlertDescription>
                </Alert>
  </>)
}

// ── Tab: Seguridad Social ─────────────────────────────────────────────────────
export const TabSeguridad: React.FC<EFTabProps> = ({ watch, setValue, errors, catalogos, loadingCatalogos }) => {
  return (<>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* EPS */}
                  <div className="space-y-1.5">
                    <Label htmlFor="eps" className={n.label}>EPS</Label>
                    <Select
                      value={watch('eps')?.toString() || ''}
                      onValueChange={(value) => setValue('eps', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar EPS..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.eps?.map((eps) => (
                            <SelectItem key={eps.id} value={eps.id.toString()}>
                              {eps.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Fondo Pensión */}
                  <div className="space-y-1.5">
                    <Label htmlFor="fondo_pension" className={n.label}>Fondo de Pensión</Label>
                    <Select
                      value={watch('fondo_pension')?.toString() || ''}
                      onValueChange={(value) => setValue('fondo_pension', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar fondo..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.fondos_pension?.map((fondo) => (
                            <SelectItem key={fondo.id} value={fondo.id.toString()}>
                              {fondo.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Fondo Cesantías */}
                  <div className="space-y-1.5">
                    <Label htmlFor="fondo_cesantias" className={n.label}>Fondo de Cesantías</Label>
                    <Select
                      value={watch('fondo_cesantias')?.toString() || ''}
                      onValueChange={(value) => setValue('fondo_cesantias', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar fondo..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.fondos_cesantias?.map((fondo) => (
                            <SelectItem key={fondo.id} value={fondo.id.toString()}>
                              {fondo.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Caja Compensación */}
                  <div className="space-y-1.5">
                    <Label htmlFor="caja_compensacion" className={n.label}>Caja de Compensación</Label>
                    <Select
                      value={watch('caja_compensacion')?.toString() || ''}
                      onValueChange={(value) => setValue('caja_compensacion', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar caja..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.cajas_compensacion?.map((caja) => (
                            <SelectItem key={caja.id} value={caja.id.toString()}>
                              {caja.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* ARL */}
                  <div className="space-y-1.5">
                    <Label htmlFor="arl" className={n.label}>ARL</Label>
                    <Select
                      value={watch('arl')?.toString() || ''}
                      onValueChange={(value) => setValue('arl', value ? parseInt(value) : undefined)}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue placeholder="Seleccionar ARL..." />
                      </SelectTrigger>
                      <SelectContent>
                        {loadingCatalogos ? (
                          <SelectItem value="loading" disabled>Cargando...</SelectItem>
                        ) : (
                          catalogos?.arl?.map((arl) => (
                            <SelectItem key={arl.id} value={arl.id.toString()}>
                              {arl.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Clase Riesgo */}
                  <div className="space-y-1.5">
                    <Label htmlFor="clase_riesgo" className={n.label}>Clase de Riesgo ARL *</Label>
                    <Select
                      value={watch('clase_riesgo')}
                      onValueChange={(value) => setValue('clase_riesgo', value as FormData['clase_riesgo'])}
                    >
                      <SelectTrigger className={cn(n.select, !!errors.clase_riesgo && 'border-red-400 dark:border-red-600')}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="I">Clase I - Riesgo Mínimo (0.522%)</SelectItem>
                        <SelectItem value="II">Clase II - Riesgo Bajo (1.044%)</SelectItem>
                        <SelectItem value="III">Clase III - Riesgo Medio (2.436%)</SelectItem>
                        <SelectItem value="IV">Clase IV - Riesgo Alto (4.350%)</SelectItem>
                        <SelectItem value="V">Clase V - Riesgo Máximo (6.960%)</SelectItem>
                      </SelectContent>
                    </Select>
                    {errors.clase_riesgo && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.clase_riesgo.message}</p>
                    )}
                  </div>
                </div>

                <Alert className={n.alertWarn}>
                  <AlertCircle className={cn('h-4 w-4', n.alertWarnIcon)} />
                  <AlertDescription>
                    La afiliación a seguridad social es obligatoria. La clase de riesgo determina el porcentaje de aporte a ARL.
                  </AlertDescription>
                </Alert>
  </>)
}
