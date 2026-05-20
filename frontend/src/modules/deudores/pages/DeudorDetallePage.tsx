/**
 * Página de Detalle de Deudor
 * Muestra toda la información del deudor en modo consulta
 */

import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import {
  Dialog,
  DialogContent,
  DialogTitle,
} from '@/components/ui/dialog';
import { VisuallyHidden } from '@radix-ui/react-visually-hidden';
import {
  ArrowLeft,
  Pencil,
  User,
  Building2,
  MapPin,
  Phone,
  Mail,
  Hash,
  FileText,
  Calendar,
  RefreshCw,
  AlertCircle,
  Zap,
} from 'lucide-react';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';

import { useDeudor } from '../hooks';
import { CrearDeudorForm } from '../components';
import {
  TipoDeudorLabels,
  TipoPersonaLabels,
  TipoIdentificacionLabels,
  EstadoDeudor,
  EstadoDeudorLabels,
  type Deudor,
} from '../types';

// Componente para mostrar un campo con etiqueta y valor
interface CampoInfoProps {
  label: string;
  value: string | number | null | undefined;
  icon?: React.ReactNode;
}

const CampoInfo: React.FC<CampoInfoProps> = ({ label, value, icon }) => {
  if (!value && value !== 0) return null;
  
  return (
    <div className="flex flex-col space-y-1">
      <span className="text-sm text-muted-foreground flex items-center gap-1">
        {icon}
        {label}
      </span>
      <span className="font-medium">{value}</span>
    </div>
  );
};

// Componente para sección con título
interface SeccionProps {
  titulo: string;
  icon: React.ReactNode;
  children: React.ReactNode;
}

const Seccion: React.FC<SeccionProps> = ({ titulo, icon, children }) => (
  <div className="space-y-4">
    <h3 className="text-lg font-semibold flex items-center gap-2 text-primary">
      {icon}
      {titulo}
    </h3>
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {children}
    </div>
  </div>
);

export const DeudorDetallePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [mostrarEditar, setMostrarEditar] = useState(false);

  const { data: deudor, isLoading, error, refetch } = useDeudor(Number(id));

  // Badge de estado con color
  const getBadgeVariant = (estado: string) => {
    switch (estado) {
      case EstadoDeudor.ACTIVO:
        return 'default';
      case EstadoDeudor.INACTIVO:
        return 'secondary';
      case EstadoDeudor.SUSPENDIDO:
        return 'destructive';
      case EstadoDeudor.EN_COBRO_COACTIVO:
        return 'destructive';
      default:
        return 'outline';
    }
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-primary" />
        <span className="ml-2 text-lg">Cargando deudor...</span>
      </div>
    );
  }

  // Error state
  if (error || !deudor) {
    return (
      <Card className="max-w-2xl mx-auto mt-8">
        <CardContent className="pt-6">
          <div className="flex flex-col items-center text-center space-y-4">
            <AlertCircle className="h-12 w-12 text-destructive" />
            <h2 className="text-xl font-semibold">Deudor no encontrado</h2>
            <p className="text-muted-foreground">
              No se pudo cargar la información del deudor solicitado.
            </p>
            <Button onClick={() => navigate('/dashboard/ingresos/deudores')}>
              <ArrowLeft className="h-4 w-4 mr-2" />
              Volver al listado
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  // Verificar si tiene datos EICE
  const tieneInfoEICE = deudor.codigo_cliente || deudor.numero_cuenta_servicio || 
                        deudor.estrato || deudor.zona || deudor.ruta;

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          <Button 
            variant="outline" 
            size="sm"
            onClick={() => navigate('/dashboard/ingresos/deudores')}
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Volver
          </Button>
          <div>
            <h1 className="text-2xl font-bold">{deudor.nombre_completo}</h1>
            <p className="text-muted-foreground">{deudor.identificacion_completa}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={getBadgeVariant(deudor.estado)}>
            {deudor.estado_display || EstadoDeudorLabels[deudor.estado]}
          </Badge>
          <Button onClick={() => setMostrarEditar(true)}>
            <Pencil className="h-4 w-4 mr-2" />
            Editar
          </Button>
        </div>
      </div>

      {/* Contenido principal */}
      <div className="grid gap-6">
        {/* Información General */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <User className="h-5 w-5" />
              Información General
            </CardTitle>
            <CardDescription>
              Datos básicos de identificación del deudor
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <CampoInfo 
                label="Tipo de Deudor" 
                value={deudor.tipo_deudor_display || TipoDeudorLabels[deudor.tipo_deudor]}
                icon={<Building2 className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Tipo de Persona" 
                value={deudor.tipo_persona_display || TipoPersonaLabels[deudor.tipo_persona]}
                icon={<User className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Tipo de Identificación" 
                value={deudor.tipo_identificacion_display || TipoIdentificacionLabels[deudor.tipo_identificacion]}
                icon={<FileText className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Número de Identificación" 
                value={deudor.numero_identificacion}
                icon={<Hash className="h-3 w-3" />}
              />
              {deudor.digito_verificacion && (
                <CampoInfo 
                  label="Dígito de Verificación" 
                  value={deudor.digito_verificacion}
                />
              )}
              {deudor.razon_social && (
                <CampoInfo 
                  label="Razón Social" 
                  value={deudor.razon_social}
                  icon={<Building2 className="h-3 w-3" />}
                />
              )}
              {deudor.primer_nombre && (
                <>
                  <CampoInfo label="Primer Nombre" value={deudor.primer_nombre} />
                  <CampoInfo label="Segundo Nombre" value={deudor.segundo_nombre} />
                  <CampoInfo label="Primer Apellido" value={deudor.primer_apellido} />
                  <CampoInfo label="Segundo Apellido" value={deudor.segundo_apellido} />
                </>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Dirección y Contacto */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MapPin className="h-5 w-5" />
              Dirección y Contacto
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <CampoInfo 
                label="Dirección" 
                value={deudor.direccion}
                icon={<MapPin className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Ciudad" 
                value={deudor.ciudad}
              />
              <CampoInfo 
                label="Departamento" 
                value={deudor.departamento}
              />
              <CampoInfo 
                label="Teléfono" 
                value={deudor.telefono}
                icon={<Phone className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Celular" 
                value={deudor.celular}
                icon={<Phone className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Email" 
                value={deudor.email}
                icon={<Mail className="h-3 w-3" />}
              />
            </div>
          </CardContent>
        </Card>

        {/* Información EICE (solo si aplica) */}
        {tieneInfoEICE && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Zap className="h-5 w-5" />
                Información de Servicio (EICE)
              </CardTitle>
              <CardDescription>
                Datos del suscriptor de servicios públicos
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <CampoInfo 
                  label="Código de Cliente" 
                  value={deudor.codigo_cliente}
                  icon={<Hash className="h-3 w-3" />}
                />
                <CampoInfo 
                  label="Número de Cuenta/Servicio" 
                  value={deudor.numero_cuenta_servicio}
                />
                <CampoInfo 
                  label="Estrato" 
                  value={deudor.estrato}
                />
                <CampoInfo 
                  label="Zona" 
                  value={deudor.zona}
                />
                <CampoInfo 
                  label="Ruta" 
                  value={deudor.ruta}
                />
              </div>
            </CardContent>
          </Card>
        )}

        {/* Observaciones */}
        {deudor.observaciones && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                Observaciones
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm whitespace-pre-wrap">{deudor.observaciones}</p>
            </CardContent>
          </Card>
        )}

        {/* Auditoría */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Información de Auditoría
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <CampoInfo 
                label="Fecha de Creación" 
                value={deudor.created_at ? format(new Date(deudor.created_at), "PPP 'a las' p", { locale: es }) : undefined}
                icon={<Calendar className="h-3 w-3" />}
              />
              <CampoInfo 
                label="Última Actualización" 
                value={deudor.updated_at ? format(new Date(deudor.updated_at), "PPP 'a las' p", { locale: es }) : undefined}
                icon={<Calendar className="h-3 w-3" />}
              />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Modal Editar */}
      <Dialog open={mostrarEditar} onOpenChange={setMostrarEditar}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" aria-describedby={undefined}>
          <VisuallyHidden>
            <DialogTitle>Editar Deudor</DialogTitle>
          </VisuallyHidden>
          <CrearDeudorForm
            deudorEditar={deudor}
            onClose={() => setMostrarEditar(false)}
            onSuccess={() => {
              setMostrarEditar(false);
              refetch();
            }}
          />
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default DeudorDetallePage;