/**
 * Página de detalle de contrato con interface de tabs
 * Muestra información general, documentos, garantías, modificaciones
 */

import { useState } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import {
  ArrowLeft,
  FileText,
  Shield,
  Edit2,
  Calendar,
  DollarSign,
  User,
  MapPin,
  Clock,
  Loader2,
  FilePlus,
} from 'lucide-react';
import { useContrato, useContratoDocumentos } from '../hooks/useContratos';
import { GenerarDocumentoModal } from '../../documentos/components/GenerarDocumentoModal';
import { ImpactoContable } from '@/components/shared/impacto-contable';
import {
  ESTADO_CONTRATO_LABELS,
  ESTADO_CONTRATO_COLORS,
  TIPO_CONTRATACION_LABELS,
  MODALIDAD_SELECCION_LABELS,
} from '../types/contrato.types';
import { TIPO_DOCUMENTO_LABELS, ESTADO_DOCUMENTO_LABELS } from '../../documentos/types/documento.types';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';

// ============================================================================
// Componente Principal
// ============================================================================

export function DetalleContratoPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const contratoId = parseInt(id || '0');
  const defaultTab = searchParams.get('tab') || 'general';

  const [currentTab, setCurrentTab] = useState(defaultTab);
  const [showGenerarDocModal, setShowGenerarDocModal] = useState(false);

  // Hooks
  const { data: contrato, isLoading, error } = useContrato(contratoId);
  const { data: documentos, isLoading: loadingDocs } = useContratoDocumentos(contratoId);

  // =========================================================================
  // Helpers
  // =========================================================================

  const formatCurrency = (value: string | number) => {
    const num = typeof value === 'string' ? parseFloat(value) : value;
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
  };

  const formatDate = (dateString: string) => {
    try {
      return format(new Date(dateString), 'dd/MM/yyyy', { locale: es });
    } catch {
      return dateString;
    }
  };

  const formatDateLong = (dateString: string) => {
    try {
      return format(new Date(dateString), "d 'de' MMMM 'de' yyyy", { locale: es });
    } catch {
      return dateString;
    }
  };

  const getEstadoBadgeVariant = (estado: string): string => {
    const color = ESTADO_CONTRATO_COLORS[estado as keyof typeof ESTADO_CONTRATO_COLORS];

    const variantMap: Record<string, string> = {
      gray: 'secondary',
      yellow: 'warning',
      blue: 'info',
      green: 'success',
      red: 'destructive',
    };

    return variantMap[color] || 'default';
  };

  // =========================================================================
  // Render Loading/Error
  // =========================================================================

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error || !contrato) {
    return (
      <div className="container mx-auto py-8">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-destructive mb-2">Error</h2>
          <p className="text-muted-foreground">
            No se pudo cargar el contrato. {error?.message}
          </p>
          <Button onClick={() => navigate('/contratacion/contratos')} className="mt-4">
            Volver a contratos
          </Button>
        </div>
      </div>
    );
  }

  // =========================================================================
  // Render Principal
  // =========================================================================

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="sm" onClick={() => navigate('/contratacion/contratos')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Volver
          </Button>
          <div>
            <h1 className="text-3xl font-bold">{contrato.numero_contrato}</h1>
            <p className="text-muted-foreground mt-1">
              {TIPO_CONTRATACION_LABELS[contrato.tipo_contratacion]}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={getEstadoBadgeVariant(contrato.estado)} className="text-sm px-3 py-1">
            {ESTADO_CONTRATO_LABELS[contrato.estado]}
          </Badge>
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate(`/contratacion/contratos/${contrato.id}/editar`)}
          >
            <Edit2 className="h-4 w-4 mr-2" />
            Editar
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <Tabs value={currentTab} onValueChange={setCurrentTab}>
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="general">
            <FileText className="h-4 w-4 mr-2" />
            General
          </TabsTrigger>
          <TabsTrigger value="documentos">
            <FileText className="h-4 w-4 mr-2" />
            Documentos ({documentos?.length || 0})
          </TabsTrigger>
          <TabsTrigger value="garantias">
            <Shield className="h-4 w-4 mr-2" />
            Garantías
          </TabsTrigger>
          <TabsTrigger value="modificaciones">
            <Edit2 className="h-4 w-4 mr-2" />
            Modificaciones
          </TabsTrigger>
          <TabsTrigger value="contabilidad">
            <DollarSign className="h-4 w-4 mr-2" />
            Contabilidad
          </TabsTrigger>
        </TabsList>

        {/* Tab: General */}
        <TabsContent value="general" className="space-y-6 mt-6">
          {/* Información Básica */}
          <Card>
            <CardHeader>
              <CardTitle>Información Básica</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-medium text-muted-foreground">Número de Contrato</label>
                  <p className="text-lg font-semibold">{contrato.numero_contrato}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-muted-foreground">Modalidad de Selección</label>
                  <p className="text-lg">{MODALIDAD_SELECCION_LABELS[contrato.modalidad_seleccion]}</p>
                </div>
              </div>

              <Separator />

              <div>
                <label className="text-sm font-medium text-muted-foreground">Objeto Contractual</label>
                <p className="mt-2 text-sm leading-relaxed">{contrato.objeto_contractual}</p>
              </div>

              {contrato.alcance_objeto && (
                <>
                  <Separator />
                  <div>
                    <label className="text-sm font-medium text-muted-foreground">Alcance</label>
                    <p className="mt-2 text-sm leading-relaxed">{contrato.alcance_objeto}</p>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          {/* Partes del Contrato */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <User className="h-5 w-5" />
                Partes del Contrato
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium text-muted-foreground">Contratista</label>
                {contrato.contratista_data ? (
                  <div className="mt-2 space-y-1">
                    <p className="font-semibold">{contrato.contratista_data.nombre_completo}</p>
                    <p className="text-sm text-muted-foreground">
                      {contrato.contratista_data.tipo_persona} - {contrato.contratista_data.identificacion}
                    </p>
                    <p className="text-sm text-muted-foreground">{contrato.contratista_data.email}</p>
                    <p className="text-sm text-muted-foreground">{contrato.contratista_data.telefono}</p>
                  </div>
                ) : (
                  <p className="mt-2">ID: {contrato.contratista}</p>
                )}
              </div>

              {contrato.supervisor_data && (
                <>
                  <Separator />
                  <div>
                    <label className="text-sm font-medium text-muted-foreground">Supervisor</label>
                    <div className="mt-2 space-y-1">
                      <p className="font-semibold">{contrato.supervisor_data.nombre_completo}</p>
                      <p className="text-sm text-muted-foreground">{contrato.supervisor_data.cargo}</p>
                      <p className="text-sm text-muted-foreground">{contrato.supervisor_data.email}</p>
                    </div>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          {/* Valores y Plazos */}
          <div className="grid grid-cols-2 gap-6">
            {/* Valores */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Valores
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <label className="text-sm font-medium text-muted-foreground">Valor Total</label>
                  <p className="text-2xl font-bold text-primary">{formatCurrency(contrato.valor_total)}</p>
                </div>
                {parseFloat(contrato.valor_adiciones) > 0 && (
                  <>
                    <Separator />
                    <div>
                      <label className="text-sm font-medium text-muted-foreground">Adiciones</label>
                      <p className="text-lg font-semibold">{formatCurrency(contrato.valor_adiciones)}</p>
                    </div>
                    <div>
                      <label className="text-sm font-medium text-muted-foreground">Valor Final</label>
                      <p className="text-xl font-bold text-green-600">{formatCurrency(contrato.valor_final)}</p>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>

            {/* Plazos */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Clock className="h-5 w-5" />
                  Plazos
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <label className="text-sm font-medium text-muted-foreground">Plazo de Ejecución</label>
                  <p className="text-lg font-semibold">{contrato.plazo_dias} días ({contrato.plazo_meses} meses)</p>
                </div>
                <Separator />
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <label className="text-muted-foreground">Fecha Suscripción</label>
                    <p className="font-medium mt-1">{formatDate(contrato.fecha_suscripcion)}</p>
                  </div>
                  <div>
                    <label className="text-muted-foreground">Fecha Inicio</label>
                    <p className="font-medium mt-1">{formatDate(contrato.fecha_inicio)}</p>
                  </div>
                  <div className="col-span-2">
                    <label className="text-muted-foreground">Fecha Terminación</label>
                    <p className="font-medium mt-1">{formatDateLong(contrato.fecha_terminacion)}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Ejecución */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MapPin className="h-5 w-5" />
                Ejecución
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <label className="text-sm font-medium text-muted-foreground">Lugar de Ejecución</label>
                <p className="mt-1">{contrato.lugar_ejecucion}</p>
              </div>
              {contrato.forma_pago && (
                <>
                  <Separator />
                  <div>
                    <label className="text-sm font-medium text-muted-foreground">Forma de Pago</label>
                    <p className="mt-1">{contrato.forma_pago}</p>
                  </div>
                </>
              )}
              {contrato.observaciones && (
                <>
                  <Separator />
                  <div>
                    <label className="text-sm font-medium text-muted-foreground">Observaciones</label>
                    <p className="mt-1 text-sm">{contrato.observaciones}</p>
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab: Documentos */}
        <TabsContent value="documentos" className="space-y-4 mt-6">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-lg font-semibold">Documentos Contractuales</h3>
              <p className="text-sm text-muted-foreground">
                Documentos generados para este contrato
              </p>
            </div>
            <Button onClick={() => setShowGenerarDocModal(true)} size="sm">
              <FilePlus className="h-4 w-4 mr-2" />
              Generar Documento
            </Button>
          </div>

          {loadingDocs ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-primary" />
            </div>
          ) : !documentos || documentos.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <FileText className="h-12 w-12 text-muted-foreground mb-4 opacity-50" />
                <p className="text-muted-foreground">No hay documentos generados</p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowGenerarDocModal(true)}
                  className="mt-4"
                >
                  <FilePlus className="h-4 w-4 mr-2" />
                  Generar primer documento
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4">
              {documentos.map((doc) => (
                <Card key={doc.id} className="hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => navigate(`/contratacion/documentos/${doc.id}`)}>
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <CardTitle className="text-base">{doc.nombre_documento}</CardTitle>
                        <CardDescription className="mt-1">
                          {TIPO_DOCUMENTO_LABELS[doc.tipo_documento]} - {doc.numero_documento}
                        </CardDescription>
                      </div>
                      <Badge variant="secondary">
                        {ESTADO_DOCUMENTO_LABELS[doc.estado]}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center gap-4 text-sm text-muted-foreground">
                      <span>Versión {doc.version}</span>
                      <span>•</span>
                      <span>{formatDate(doc.fecha_creacion)}</span>
                      {doc.ruta_archivo && (
                        <>
                          <span>•</span>
                          <span className="text-primary">PDF disponible</span>
                        </>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        {/* Tab: Garantías */}
        <TabsContent value="garantias" className="mt-6">
          <Card>
            <CardContent className="flex flex-col items-center justify-center py-12">
              <Shield className="h-12 w-12 text-muted-foreground mb-4 opacity-50" />
              <p className="text-muted-foreground">Módulo de garantías en desarrollo</p>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab: Modificaciones */}
        <TabsContent value="modificaciones" className="mt-6">
          <Card>
            <CardContent className="flex flex-col items-center justify-center py-12">
              <Edit2 className="h-12 w-12 text-muted-foreground mb-4 opacity-50" />
              <p className="text-muted-foreground">Módulo de modificaciones en desarrollo</p>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab: Contabilidad */}
        <TabsContent value="contabilidad" className="space-y-4 mt-6">
          <ImpactoContable
            referenciaModulo="CONTRATACION_CONTRATO"
            referenciaId={contrato.id}
            titulo="Impacto Contable — Contingencias"
          />
        </TabsContent>
      </Tabs>

      {/* Modal de generar documento */}
      <GenerarDocumentoModal
        open={showGenerarDocModal}
        onOpenChange={setShowGenerarDocModal}
        contratoId={contrato.id}
        onDocumentoGenerado={() => {
          // Refrescar lista de documentos
          setCurrentTab('documentos');
        }}
      />
    </div>
  );
}
