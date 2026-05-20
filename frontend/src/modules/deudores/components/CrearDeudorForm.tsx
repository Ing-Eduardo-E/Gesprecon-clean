/**
 * Formulario para crear/editar Deudor
 * Terceros que deben dinero a la entidad (para Ingresos)
 */

import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Save,
  X,
  Building2,
  User,
  MapPin,
  Phone,
  AlertCircle,
  Loader2,
  Pencil,
} from 'lucide-react';
import { useCrearDeudor, useActualizarDeudor } from '../hooks';
import { logger } from '@/utils/logger'
import {
  TipoDeudor,
  TipoDeudorLabels,
  TipoPersona,
  TipoPersonaLabels,
  TipoIdentificacion,
  TipoIdentificacionLabels,
  type TipoDeudorType,
  type DeudorFormData,
  type Deudor,
} from '../types';

export interface CrearDeudorFormProps {
  /** Callback cuando se cierra el formulario */
  onClose: () => void;
  /** Callback cuando se crea/actualiza exitosamente el deudor */
  onSuccess?: (deudor: Deudor) => void;
  /** Deudor a editar (si es undefined, es modo creación) */
  deudorEditar?: Deudor | null;
  /** Valores iniciales para el formulario */
  valoresIniciales?: Partial<DeudorFormData>;
  /** Tipo de deudor preseleccionado (para filtrar opciones) */
  tipoDeudorInicial?: TipoDeudorType;
  /** Mostrar campos EICE (servicios públicos) */
  mostrarCamposEICE?: boolean;
}

export const CrearDeudorForm: React.FC<CrearDeudorFormProps> = ({
  onClose,
  onSuccess,
  deudorEditar,
  valoresIniciales,
  tipoDeudorInicial,
  mostrarCamposEICE = false,
}) => {
  const crearDeudorMutation = useCrearDeudor();
  const actualizarDeudorMutation = useActualizarDeudor();
  
  // Determinar si es modo edición
  const modoEdicion = !!deudorEditar;
  const isPending = crearDeudorMutation.isPending || actualizarDeudorMutation.isPending;

  // Estado del formulario
  const [formData, setFormData] = useState<DeudorFormData>(() => {
    // Si hay deudor a editar, cargar sus datos
    if (deudorEditar) {
      return {
        tipo_deudor: deudorEditar.tipo_deudor,
        tipo_persona: deudorEditar.tipo_persona,
        tipo_identificacion: deudorEditar.tipo_identificacion,
        numero_identificacion: deudorEditar.numero_identificacion,
        digito_verificacion: deudorEditar.digito_verificacion || '',
        primer_nombre: deudorEditar.primer_nombre || '',
        segundo_nombre: deudorEditar.segundo_nombre || '',
        primer_apellido: deudorEditar.primer_apellido || '',
        segundo_apellido: deudorEditar.segundo_apellido || '',
        razon_social: deudorEditar.razon_social || '',
        direccion: deudorEditar.direccion,
        ciudad: deudorEditar.ciudad || '',
        departamento: deudorEditar.departamento || '',
        telefono: deudorEditar.telefono || '',
        celular: deudorEditar.celular || '',
        email: deudorEditar.email || '',
        codigo_cliente: deudorEditar.codigo_cliente || '',
        numero_cuenta_servicio: deudorEditar.numero_cuenta_servicio || '',
        estrato: deudorEditar.estrato,
        zona: deudorEditar.zona || '',
        ruta: deudorEditar.ruta || '',
        observaciones: deudorEditar.observaciones || '',
      };
    }
    // Valores por defecto para creación
    return {
      tipo_deudor: tipoDeudorInicial || TipoDeudor.PERSONA_NATURAL,
      tipo_persona: TipoPersona.NATURAL,
      tipo_identificacion: TipoIdentificacion.CC,
      numero_identificacion: '',
      direccion: '',
      ...valoresIniciales,
    };
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [activeTab, setActiveTab] = useState('basico');

  // Actualizar tipo_persona cuando cambia tipo_deudor
  useEffect(() => {
    const tiposJuridicos: TipoDeudorType[] = [
      TipoDeudor.GOBIERNO_NACIONAL,
      TipoDeudor.GOBERNACION,
      TipoDeudor.MUNICIPIO,
      TipoDeudor.ENTIDAD_TERRITORIAL,
      TipoDeudor.ENTIDAD_PUBLICA,
      TipoDeudor.EMPRESA_PRIVADA,
    ];

    if (tiposJuridicos.includes(formData.tipo_deudor)) {
      setFormData((prev) => ({
        ...prev,
        tipo_persona: TipoPersona.JURIDICA,
        tipo_identificacion: TipoIdentificacion.NIT,
      }));
    }
  }, [formData.tipo_deudor]);

  // Handlers
  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    // Limpiar error del campo
    if (errors[name]) {
      setErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };

  const handleSelectChange = (name: string, value: string) => {
    setFormData((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };

  // Validaciones
  const validarFormulario = (): boolean => {
    const nuevosErrores: Record<string, string> = {};

    // Validar identificación
    if (!formData.numero_identificacion.trim()) {
      nuevosErrores.numero_identificacion = 'El número de identificación es requerido';
    }

    // Validar dirección
    if (!formData.direccion.trim()) {
      nuevosErrores.direccion = 'La dirección es requerida';
    }

    // Validar según tipo de persona
    if (formData.tipo_persona === TipoPersona.NATURAL) {
      if (!formData.primer_nombre?.trim()) {
        nuevosErrores.primer_nombre = 'El primer nombre es requerido';
      }
      if (!formData.primer_apellido?.trim()) {
        nuevosErrores.primer_apellido = 'El primer apellido es requerido';
      }
    } else {
      if (!formData.razon_social?.trim()) {
        nuevosErrores.razon_social = 'La razón social es requerida';
      }
    }

    // Validar email si se proporciona
    if (formData.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      nuevosErrores.email = 'El email no es válido';
    }

    setErrors(nuevosErrores);
    return Object.keys(nuevosErrores).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validarFormulario()) {
      setActiveTab('basico'); // Ir a la pestaña con errores
      return;
    }

    try {
      let resultado: Deudor;
      
      if (modoEdicion && deudorEditar) {
        // Modo edición
        resultado = await actualizarDeudorMutation.mutateAsync({
          id: deudorEditar.id,
          data: formData,
        });
      } else {
        // Modo creación
        resultado = await crearDeudorMutation.mutateAsync(formData);
      }
      
      onSuccess?.(resultado);
      onClose();
    } catch (error) {
      logger.error(`Error al ${modoEdicion ? 'actualizar' : 'crear'} deudor:`, error);
      setErrors((prev) => ({
        ...prev,
        submit: `Error al ${modoEdicion ? 'actualizar' : 'crear'} el deudor. Por favor, intente nuevamente.`,
      }));
    }
  };

  const esPersonaJuridica = formData.tipo_persona === TipoPersona.JURIDICA;

  return (
    <Card className="w-full max-w-2xl mx-auto bg-pres-bg">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
        <div>
          <CardTitle className="flex items-center gap-2">
            {modoEdicion ? <Pencil className="h-5 w-5" /> : <Building2 className="h-5 w-5" />}
            {modoEdicion ? 'Editar Deudor' : 'Registrar Nuevo Deudor'}
          </CardTitle>
          <CardDescription>
            {modoEdicion 
              ? `Modificando: ${deudorEditar?.nombre_completo}` 
              : 'Tercero que debe dinero a la entidad (para reconocimientos de ingreso)'
            }
          </CardDescription>
        </div>
        <Button variant="ghost" size="sm" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Error general */}
          {errors.submit && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{errors.submit}</AlertDescription>
            </Alert>
          )}

          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="basico" className="flex items-center gap-1">
                <User className="h-4 w-4" />
                Básico
              </TabsTrigger>
              <TabsTrigger value="ubicacion" className="flex items-center gap-1">
                <MapPin className="h-4 w-4" />
                Ubicación
              </TabsTrigger>
              <TabsTrigger value="contacto" className="flex items-center gap-1">
                <Phone className="h-4 w-4" />
                Contacto
              </TabsTrigger>
            </TabsList>

            {/* TAB: Información Básica */}
            <TabsContent value="basico" className="space-y-4 mt-4">
              {/* Tipo de Deudor */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="tipo_deudor">Tipo de Deudor *</Label>
                  <Select
                    value={formData.tipo_deudor}
                    onValueChange={(v) => handleSelectChange('tipo_deudor', v)}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(TipoDeudorLabels).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="tipo_persona">Tipo de Persona *</Label>
                  <Select
                    value={formData.tipo_persona}
                    onValueChange={(v) => handleSelectChange('tipo_persona', v)}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(TipoPersonaLabels).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Identificación */}
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="tipo_identificacion">Tipo ID *</Label>
                  <Select
                    value={formData.tipo_identificacion}
                    onValueChange={(v) => handleSelectChange('tipo_identificacion', v)}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(TipoIdentificacionLabels).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="numero_identificacion">Número *</Label>
                  <Input
                    id="numero_identificacion"
                    name="numero_identificacion"
                    value={formData.numero_identificacion}
                    onChange={handleChange}
                    placeholder="Ej: 123456789"
                    className={errors.numero_identificacion ? 'border-red-500' : ''}
                  />
                  {errors.numero_identificacion && (
                    <p className="text-xs text-red-500">{errors.numero_identificacion}</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="digito_verificacion">DV</Label>
                  <Input
                    id="digito_verificacion"
                    name="digito_verificacion"
                    value={formData.digito_verificacion || ''}
                    onChange={handleChange}
                    placeholder="0"
                    maxLength={1}
                    className="w-full"
                  />
                </div>
              </div>

              {/* Nombres según tipo de persona */}
              {esPersonaJuridica ? (
                <div className="space-y-2">
                  <Label htmlFor="razon_social">Razón Social *</Label>
                  <Input
                    id="razon_social"
                    name="razon_social"
                    value={formData.razon_social || ''}
                    onChange={handleChange}
                    placeholder="Ej: Alcaldía Municipal de Albán"
                    className={errors.razon_social ? 'border-red-500' : ''}
                  />
                  {errors.razon_social && (
                    <p className="text-xs text-red-500">{errors.razon_social}</p>
                  )}
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="primer_nombre">Primer Nombre *</Label>
                    <Input
                      id="primer_nombre"
                      name="primer_nombre"
                      value={formData.primer_nombre || ''}
                      onChange={handleChange}
                      placeholder="Ej: Juan"
                      className={errors.primer_nombre ? 'border-red-500' : ''}
                    />
                    {errors.primer_nombre && (
                      <p className="text-xs text-red-500">{errors.primer_nombre}</p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="segundo_nombre">Segundo Nombre</Label>
                    <Input
                      id="segundo_nombre"
                      name="segundo_nombre"
                      value={formData.segundo_nombre || ''}
                      onChange={handleChange}
                      placeholder="Ej: Carlos"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="primer_apellido">Primer Apellido *</Label>
                    <Input
                      id="primer_apellido"
                      name="primer_apellido"
                      value={formData.primer_apellido || ''}
                      onChange={handleChange}
                      placeholder="Ej: Pérez"
                      className={errors.primer_apellido ? 'border-red-500' : ''}
                    />
                    {errors.primer_apellido && (
                      <p className="text-xs text-red-500">{errors.primer_apellido}</p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="segundo_apellido">Segundo Apellido</Label>
                    <Input
                      id="segundo_apellido"
                      name="segundo_apellido"
                      value={formData.segundo_apellido || ''}
                      onChange={handleChange}
                      placeholder="Ej: Gómez"
                    />
                  </div>
                </div>
              )}
            </TabsContent>

            {/* TAB: Ubicación */}
            <TabsContent value="ubicacion" className="space-y-4 mt-4">
              <div className="space-y-2">
                <Label htmlFor="direccion">Dirección *</Label>
                <Input
                  id="direccion"
                  name="direccion"
                  value={formData.direccion}
                  onChange={handleChange}
                  placeholder="Ej: Calle 123 #45-67, Barrio Centro"
                  className={errors.direccion ? 'border-red-500' : ''}
                />
                {errors.direccion && (
                  <p className="text-xs text-red-500">{errors.direccion}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="ciudad">Ciudad</Label>
                  <Input
                    id="ciudad"
                    name="ciudad"
                    value={formData.ciudad || ''}
                    onChange={handleChange}
                    placeholder="Ej: Albán"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="departamento">Departamento</Label>
                  <Input
                    id="departamento"
                    name="departamento"
                    value={formData.departamento || ''}
                    onChange={handleChange}
                    placeholder="Ej: Cundinamarca"
                  />
                </div>
              </div>

              {/* Campos EICE (opcional) */}
              {mostrarCamposEICE && (
                <>
                  <div className="border-t pt-4 mt-4">
                    <h4 className="text-sm font-medium mb-3">
                      Información EICE (Servicios Públicos)
                    </h4>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label htmlFor="codigo_cliente">Código Cliente</Label>
                        <Input
                          id="codigo_cliente"
                          name="codigo_cliente"
                          value={formData.codigo_cliente || ''}
                          onChange={handleChange}
                          placeholder="Ej: CLI-001"
                        />
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="numero_cuenta_servicio">N° Cuenta/Servicio</Label>
                        <Input
                          id="numero_cuenta_servicio"
                          name="numero_cuenta_servicio"
                          value={formData.numero_cuenta_servicio || ''}
                          onChange={handleChange}
                          placeholder="Ej: 12345678"
                        />
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="estrato">Estrato</Label>
                        <Select
                          value={formData.estrato?.toString() || ''}
                          onValueChange={(v) =>
                            setFormData((prev) => ({ ...prev, estrato: parseInt(v) }))
                          }
                        >
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar" />
                          </SelectTrigger>
                          <SelectContent>
                            {[1, 2, 3, 4, 5, 6].map((e) => (
                              <SelectItem key={e} value={e.toString()}>
                                Estrato {e}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="zona">Zona/Sector</Label>
                        <Input
                          id="zona"
                          name="zona"
                          value={formData.zona || ''}
                          onChange={handleChange}
                          placeholder="Ej: Zona Norte"
                        />
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="ruta">Ruta</Label>
                        <Input
                          id="ruta"
                          name="ruta"
                          value={formData.ruta || ''}
                          onChange={handleChange}
                          placeholder="Ej: R-01"
                        />
                      </div>
                    </div>
                  </div>
                </>
              )}
            </TabsContent>

            {/* TAB: Contacto */}
            <TabsContent value="contacto" className="space-y-4 mt-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="telefono">Teléfono Fijo</Label>
                  <Input
                    id="telefono"
                    name="telefono"
                    value={formData.telefono || ''}
                    onChange={handleChange}
                    placeholder="Ej: 6011234567"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="celular">Celular</Label>
                  <Input
                    id="celular"
                    name="celular"
                    value={formData.celular || ''}
                    onChange={handleChange}
                    placeholder="Ej: 3001234567"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="email">Correo Electrónico</Label>
                <Input
                  id="email"
                  name="email"
                  type="email"
                  value={formData.email || ''}
                  onChange={handleChange}
                  placeholder="Ej: contacto@ejemplo.com"
                  className={errors.email ? 'border-red-500' : ''}
                />
                {errors.email && (
                  <p className="text-xs text-red-500">{errors.email}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="observaciones">Observaciones</Label>
                <Textarea
                  id="observaciones"
                  name="observaciones"
                  value={formData.observaciones || ''}
                  onChange={handleChange}
                  rows={3}
                  placeholder="Notas adicionales sobre el deudor..."
                />
              </div>
            </TabsContent>
          </Tabs>

          {/* Botones de acción */}
          <div className="flex justify-end gap-2 pt-4 border-t">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isPending}>
              {isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  {modoEdicion ? 'Actualizando...' : 'Guardando...'}
                </>
              ) : (
                <>
                  <Save className="h-4 w-4 mr-2" />
                  {modoEdicion ? 'Actualizar Deudor' : 'Guardar Deudor'}
                </>
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
};

export default CrearDeudorForm;