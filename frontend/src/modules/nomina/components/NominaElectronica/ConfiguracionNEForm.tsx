/**
 * Formulario de Configuración de Nómina Electrónica
 * Permite configurar los parámetros de integración con DIAN
 */

import { useState, useEffect } from 'react';
import {
  Settings,
  Save,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Eye,
  EyeOff,
  HelpCircle,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { Separator } from '@/components/ui/separator';

import type {
  ConfigNominaElectronica,
  ConfigNEUpdateData,
  ValidacionConfig,
} from '../../types/nominaElectronica.types';
import { AMBIENTES_NE, PROVEEDORES_NE } from '../../types/nominaElectronica.types';

interface ConfiguracionNEFormProps {
  config: ConfigNominaElectronica | null;
  validacion: ValidacionConfig | null;
  loading: boolean;
  saving: boolean;
  onGuardar: (data: ConfigNEUpdateData) => Promise<{ success: boolean; error?: string }>;
}

export function ConfiguracionNEForm({
  config,
  validacion,
  loading,
  saving,
  onGuardar,
}: ConfiguracionNEFormProps) {
  const [formData, setFormData] = useState<ConfigNEUpdateData>({
    ambiente: '',
    proveedor: '',
  });
  const [showPin, setShowPin] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [mensaje, setMensaje] = useState<{ tipo: 'success' | 'error'; texto: string } | null>(null);

  // Inicializar form con config actual
  useEffect(() => {
    if (config) {
      setFormData({
        habilitado: config.habilitado,
        ambiente: config.ambiente,
        proveedor: config.proveedor,
        numero_resolucion: config.numero_resolucion || '',
        fecha_resolucion: config.fecha_resolucion || '',
        prefijo: config.prefijo,
        rango_desde: config.rango_desde,
        rango_hasta: config.rango_hasta,
        software_id: config.software_id || '',
        certificado_url: config.certificado_url || '',
        test_set_id: config.test_set_id || '',
      });
    }
  }, [config]);

  const handleChange = (field: keyof ConfigNEUpdateData, value: unknown) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMensaje(null);

    const result = await onGuardar(formData);

    if (result.success) {
      setMensaje({ tipo: 'success', texto: 'Configuración guardada correctamente' });
      // Limpiar campos sensibles
      setFormData((prev) => ({ ...prev, software_pin: undefined }));
    } else {
      setMensaje({ tipo: 'error', texto: result.error || 'Error al guardar' });
    }
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="py-8">
          <div className="flex items-center justify-center">
            <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Settings className="h-5 w-5" />
          Configuración de Nómina Electrónica
        </CardTitle>
        <CardDescription>
          Configure los parámetros de integración con DIAN para nómina electrónica
        </CardDescription>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Validación */}
          {validacion && (
            <Alert variant={validacion.valido ? 'default' : 'destructive'}>
              {validacion.valido ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                <AlertTriangle className="h-4 w-4" />
              )}
              <AlertTitle>
                {validacion.valido ? 'Configuración válida' : 'Configuración incompleta'}
              </AlertTitle>
              {!validacion.valido && (
                <AlertDescription>
                  <ul className="list-disc list-inside mt-2 space-y-1">
                    {validacion.errores.map((error, idx) => (
                      <li key={idx} className="text-sm">{error}</li>
                    ))}
                  </ul>
                </AlertDescription>
              )}
            </Alert>
          )}

          {/* Estado de habilitación */}
          <div className="flex items-center justify-between p-4 bg-nomin-ne-inset rounded-lg">
            <div className="space-y-0.5">
              <Label htmlFor="habilitado">Nómina Electrónica Habilitada</Label>
              <p className="text-sm text-muted-foreground">
                Activa la generación y envío de documentos electrónicos a DIAN
              </p>
            </div>
            <Switch
              id="habilitado"
              checked={formData.habilitado ?? false}
              onCheckedChange={(checked) => handleChange('habilitado', checked)}
            />
          </div>

          <Separator />

          {/* Ambiente y Proveedor */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="ambiente">Ambiente</Label>
              <Select
                value={formData.ambiente}
                onValueChange={(value) => handleChange('ambiente', value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccione ambiente" />
                </SelectTrigger>
                <SelectContent>
                  {AMBIENTES_NE.map((amb) => (
                    <SelectItem key={amb.value} value={amb.value}>
                      {amb.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Use "Pruebas" para el proceso de habilitación DIAN
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="proveedor">Proveedor Tecnológico</Label>
              <Select
                value={formData.proveedor}
                onValueChange={(value) => handleChange('proveedor', value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccione proveedor" />
                </SelectTrigger>
                <SelectContent>
                  {PROVEEDORES_NE.map((prov) => (
                    <SelectItem key={prov.value} value={prov.value}>
                      {prov.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <Separator />

          {/* Resolución de Autorización */}
          <div>
            <h3 className="text-sm font-medium mb-4 flex items-center gap-2">
              Resolución de Autorización
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <HelpCircle className="h-4 w-4 text-muted-foreground" />
                  </TooltipTrigger>
                  <TooltipContent className="max-w-xs">
                    Datos de la resolución DIAN que autoriza a la empresa
                    a emitir nómina electrónica
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-2">
                <Label htmlFor="numero_resolucion">Número Resolución</Label>
                <Input
                  id="numero_resolucion"
                  value={formData.numero_resolucion || ''}
                  onChange={(e) => handleChange('numero_resolucion', e.target.value)}
                  placeholder="18762000001234"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="fecha_resolucion">Fecha Resolución</Label>
                <Input
                  id="fecha_resolucion"
                  type="date"
                  value={formData.fecha_resolucion || ''}
                  onChange={(e) => handleChange('fecha_resolucion', e.target.value)}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="prefijo">Prefijo</Label>
                <Input
                  id="prefijo"
                  value={formData.prefijo || ''}
                  onChange={(e) => handleChange('prefijo', e.target.value.toUpperCase())}
                  placeholder="NE"
                  maxLength={4}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              <div className="space-y-2">
                <Label htmlFor="rango_desde">Rango Desde</Label>
                <Input
                  id="rango_desde"
                  type="number"
                  value={formData.rango_desde || ''}
                  onChange={(e) => handleChange('rango_desde', parseInt(e.target.value) || 0)}
                  placeholder="1"
                  min={1}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="rango_hasta">Rango Hasta</Label>
                <Input
                  id="rango_hasta"
                  type="number"
                  value={formData.rango_hasta || ''}
                  onChange={(e) => handleChange('rango_hasta', parseInt(e.target.value) || 0)}
                  placeholder="1000000"
                  min={1}
                />
              </div>
            </div>
          </div>

          <Separator />

          {/* Credenciales Software */}
          <div>
            <h3 className="text-sm font-medium mb-4 flex items-center gap-2">
              Credenciales de Software
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <HelpCircle className="h-4 w-4 text-muted-foreground" />
                  </TooltipTrigger>
                  <TooltipContent className="max-w-xs">
                    Credenciales proporcionadas por DIAN al registrar el software
                    de facturación electrónica
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="software_id">Software ID</Label>
                <Input
                  id="software_id"
                  value={formData.software_id || ''}
                  onChange={(e) => handleChange('software_id', e.target.value)}
                  placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="software_pin">Software PIN</Label>
                <div className="relative">
                  <Input
                    id="software_pin"
                    type={showPin ? 'text' : 'password'}
                    value={formData.software_pin || ''}
                    onChange={(e) => handleChange('software_pin', e.target.value)}
                    placeholder="Dejar vacío para mantener actual"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="absolute right-0 top-0 h-full px-3"
                    onClick={() => setShowPin(!showPin)}
                  >
                    {showPin ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
              </div>
            </div>

            {formData.ambiente === 'pruebas' && (
              <div className="space-y-2 mt-4">
                <Label htmlFor="test_set_id">Test Set ID (Habilitación)</Label>
                <Input
                  id="test_set_id"
                  value={formData.test_set_id || ''}
                  onChange={(e) => handleChange('test_set_id', e.target.value)}
                  placeholder="ID de set de pruebas DIAN"
                />
                <p className="text-xs text-muted-foreground">
                  Requerido para el proceso de habilitación en ambiente de pruebas
                </p>
              </div>
            )}
          </div>

          <Separator />

          {/* Certificado Digital */}
          <div>
            <h3 className="text-sm font-medium mb-4 flex items-center gap-2">
              Certificado Digital
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <HelpCircle className="h-4 w-4 text-muted-foreground" />
                  </TooltipTrigger>
                  <TooltipContent className="max-w-xs">
                    Certificado digital (.p12 o .pfx) requerido para firmar los
                    documentos XML antes de enviarlos a la DIAN
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </h3>

            <Alert className="mb-4">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                El certificado digital es obligatorio para firmar los documentos XML.
                Debe ser un certificado de firma digital vigente emitido por una entidad
                certificadora autorizada en Colombia.
              </AlertDescription>
            </Alert>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2 md:col-span-2">
                <Label htmlFor="certificado_url">Ruta del Certificado (.p12 / .pfx)</Label>
                <Input
                  id="certificado_url"
                  value={formData.certificado_url || ''}
                  onChange={(e) => handleChange('certificado_url', e.target.value)}
                  placeholder="/ruta/al/certificado.p12"
                />
                <p className="text-xs text-muted-foreground">
                  Ruta del archivo de certificado en el servidor
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="certificado_password">Contraseña del Certificado</Label>
                <div className="relative">
                  <Input
                    id="certificado_password"
                    type={showPassword ? 'text' : 'password'}
                    value={formData.certificado_password || ''}
                    onChange={(e) => handleChange('certificado_password', e.target.value)}
                    placeholder="Dejar vacío para mantener actual"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="absolute right-0 top-0 h-full px-3"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
              </div>
            </div>
          </div>

          {/* Mensaje de resultado */}
          {mensaje && (
            <Alert variant={mensaje.tipo === 'success' ? 'default' : 'destructive'}>
              {mensaje.tipo === 'success' ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                <AlertTriangle className="h-4 w-4" />
              )}
              <AlertDescription>{mensaje.texto}</AlertDescription>
            </Alert>
          )}

          {/* Botón guardar */}
          <div className="flex justify-end">
            <Button type="submit" disabled={saving}>
              {saving ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Save className="h-4 w-4 mr-2" />
              )}
              Guardar Configuración
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

export default ConfiguracionNEForm;
