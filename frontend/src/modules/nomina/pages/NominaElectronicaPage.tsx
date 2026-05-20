/**
 * Página Principal de Nómina Electrónica DIAN
 * Gestión de documentos electrónicos de nómina para Colombia
 *
 * Resolución DIAN 000013 de 2021
 * Anexo Técnico de Nómina Electrónica v1.0
 */

import { useState, useCallback } from 'react';
import {
  FileText,
  Send,
  Settings,
  RefreshCw,
  Upload,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Download,
  Info,
  FileEdit,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { useToast } from '@/hooks/use-toast';

import {
  EstadisticasNEWidget,
  DocumentosNETable,
  ConfiguracionNEForm,
  NotaAjusteModal,
} from '../components/NominaElectronica';
import {
  useNominaElectronica,
  useDocumentoNEDetalle,
} from '../hooks/useNominaElectronica';
import { useNominaPeriodos } from '../hooks/useNominaPeriodos';
import type { DocumentoNEListItem, TipoNotaAjuste } from '../types/nominaElectronica.types';

export function NominaElectronicaPage() {
  const { toast } = useToast();
  const [periodoId, setPeriodoId] = useState<number | null>(null);
  const [tabActiva, setTabActiva] = useState('documentos');
  const [documentoIdDetalle, setDocumentoIdDetalle] = useState<number | null>(null);
  const [modalGenerarAbierto, setModalGenerarAbierto] = useState(false);
  const [modalEnviarAbierto, setModalEnviarAbierto] = useState(false);
  const [modalNotaAjusteAbierto, setModalNotaAjusteAbierto] = useState(false);
  const [documentoParaNota, setDocumentoParaNota] = useState<DocumentoNEListItem | null>(null);

  // Hooks de datos — traer todos los periodos y filtrar los válidos para NE
  const { periodos: todosPeriodos } = useNominaPeriodos();
  const periodos = todosPeriodos.filter(
    (p) => !['borrador', 'anulado'].includes(p.estado)
  );
  const ne = useNominaElectronica(periodoId || undefined);
  const detalleDoc = useDocumentoNEDetalle(documentoIdDetalle);

  // Handlers
  const handlePeriodoChange = (value: string) => {
    const id = parseInt(value);
    setPeriodoId(id);
    ne.cambiarFiltros({ periodo: id });
  };

  const handleGenerarPeriodo = async () => {
    if (!periodoId) return;

    const result = await ne.generarPeriodo(periodoId);

    if (result.success) {
      toast({
        title: 'Documentos generados',
        description: `${result.data?.exitosos || 0} documentos generados correctamente`,
      });
      ne.refrescarTodo();
    } else {
      toast({
        title: 'Error al generar',
        description: result.error,
        variant: 'destructive',
      });
    }

    setModalGenerarAbierto(false);
  };

  const handleEnviarPendientes = async () => {
    if (!periodoId) return;

    const result = await ne.enviarPendientes(50, periodoId);

    if (result.success) {
      toast({
        title: 'Envío completado',
        description: `${result.data?.exitosos || 0} documentos enviados a DIAN`,
      });
      ne.refrescarTodo();
    } else {
      toast({
        title: 'Error en envío',
        description: result.error,
        variant: 'destructive',
      });
    }

    setModalEnviarAbierto(false);
  };

  const handleEnviarDocumento = useCallback(async (documentoId: number) => {
    const result = await ne.enviarDocumento(documentoId);

    if (result.success) {
      toast({
        title: 'Documento enviado',
        description: `Estado: ${result.data?.estado_dian}`,
      });
      ne.refrescarDocumentos();
    } else {
      toast({
        title: 'Error al enviar',
        description: result.error,
        variant: 'destructive',
      });
    }
  }, [ne, toast]);

  const handleDescargarXML = useCallback(async (documentoId: number, nombre: string) => {
    const result = await ne.descargarXML(documentoId, nombre);

    if (!result.success) {
      toast({
        title: 'Error al descargar',
        description: result.error,
        variant: 'destructive',
      });
    }
  }, [ne, toast]);

  const handleConsultarEstado = useCallback(async (documentoId: number) => {
    const result = await ne.consultarEstado(documentoId);

    if (result.success) {
      toast({
        title: 'Estado actualizado',
        description: `Estado DIAN: ${result.data?.estado_dian}`,
      });
      ne.refrescarDocumentos();
    } else {
      toast({
        title: 'Error al consultar',
        description: result.error,
        variant: 'destructive',
      });
    }
  }, [ne, toast]);

  const handleVerDetalle = useCallback((documentoId: number) => {
    setDocumentoIdDetalle(documentoId);
  }, []);

  const handleAbrirNotaAjuste = useCallback((documento: DocumentoNEListItem) => {
    setDocumentoParaNota(documento);
    setModalNotaAjusteAbierto(true);
  }, []);

  const handleGenerarNotaAjuste = useCallback(async (
    documentoId: number,
    tipoNota: TipoNotaAjuste,
    _observaciones: string
  ) => {
    // El backend usa nomina_empleado_id, que se obtiene del documento
    // El endpoint actual recibe documento_original_id + nomina_empleado_id
    // Para la nota de ajuste, necesitamos el ID del documento original
    const result = await ne.generarNotaAjuste(documentoId, documentoId, tipoNota);

    if (result.success) {
      toast({
        title: 'Nota de ajuste generada',
        description: 'La nota de ajuste se generó correctamente. Debe enviarla a la DIAN.',
      });
      ne.refrescarTodo();
    } else {
      toast({
        title: 'Error al generar nota',
        description: result.error,
        variant: 'destructive',
      });
    }

    setModalNotaAjusteAbierto(false);
    setDocumentoParaNota(null);
  }, [ne, toast]);

  return (
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold flex items-center gap-2">
              <FileText className="h-6 w-6 text-nomin-ne-accent" />
              Nómina Electrónica DIAN
            </h1>
            <p className="text-muted-foreground">
              Gestión de documentos electrónicos según Resolución 000013 de 2021
            </p>
          </div>

          <div className="flex items-center gap-3">
            {/* Selector de periodo */}
            <Select
              value={periodoId?.toString() || ''}
              onValueChange={handlePeriodoChange}
            >
              <SelectTrigger className="w-[220px]">
                <SelectValue placeholder="Seleccione periodo" />
              </SelectTrigger>
              <SelectContent>
                {periodos.map((p) => (
                  <SelectItem key={p.id} value={p.id.toString()}>
                    {p.codigo} - {p.mes_nombre}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* Botón refrescar */}
            <Button
              variant="outline"
              size="icon"
              onClick={ne.refrescarTodo}
              disabled={ne.documentosLoading}
            >
              <RefreshCw className={`h-4 w-4 ${ne.documentosLoading ? 'animate-spin' : ''}`} />
            </Button>
          </div>
        </div>

        {/* Alerta de configuración */}
        {ne.validacion && !ne.validacion.valido && (
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertTitle>Configuración incompleta</AlertTitle>
            <AlertDescription>
              La configuración de nómina electrónica está incompleta.
              <Button
                variant="link"
                className="pl-1"
                onClick={() => setTabActiva('configuracion')}
              >
                Ir a configuración
              </Button>
            </AlertDescription>
          </Alert>
        )}

        {/* Tabs */}
        <Tabs value={tabActiva} onValueChange={setTabActiva}>
          <TabsList>
            <TabsTrigger value="documentos" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Documentos
            </TabsTrigger>
            <TabsTrigger value="configuracion" className="flex items-center gap-2">
              <Settings className="h-4 w-4" />
              Configuración
            </TabsTrigger>
          </TabsList>

          {/* Tab: Documentos */}
          <TabsContent value="documentos" className="space-y-6">
            {periodoId ? (
              <>
                {/* Estadísticas */}
                <EstadisticasNEWidget
                  estadisticas={ne.estadisticas}
                  loading={ne.estadisticasLoading}
                  onRefresh={ne.refrescarEstadisticas}
                  fechaFinPeriodo={periodos.find(p => p.id === periodoId)?.fecha_fin}
                />

                {/* Acciones masivas */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Acciones del Periodo</CardTitle>
                    <CardDescription>
                      Generar y enviar documentos electrónicos masivamente
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-wrap gap-3">
                      <Button
                        onClick={() => setModalGenerarAbierto(true)}
                        disabled={ne.procesando || !ne.config?.habilitado}
                      >
                        {ne.procesando ? (
                          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        ) : (
                          <Upload className="h-4 w-4 mr-2" />
                        )}
                        Generar Documentos
                      </Button>

                      <Button
                        variant="secondary"
                        onClick={() => setModalEnviarAbierto(true)}
                        disabled={
                          ne.procesando ||
                          !ne.config?.habilitado ||
                          (ne.estadisticas?.por_estado.generado || 0) === 0
                        }
                      >
                        <Send className="h-4 w-4 mr-2" />
                        Enviar Pendientes ({ne.estadisticas?.por_estado.generado || 0})
                      </Button>
                    </div>

                    {!ne.config?.habilitado && (
                      <p className="text-sm text-muted-foreground mt-3">
                        La nómina electrónica está deshabilitada.
                        <Button
                          variant="link"
                          className="pl-1"
                          onClick={() => setTabActiva('configuracion')}
                        >
                          Habilitar en configuración
                        </Button>
                      </p>
                    )}
                  </CardContent>
                </Card>

                {/* Info: Notas de ajuste y retroactivos */}
                {ne.estadisticas && ne.estadisticas.por_estado.aceptado > 0 && (
                  <Alert>
                    <Info className="h-4 w-4" />
                    <AlertTitle>Notas de Ajuste y Retroactivos</AlertTitle>
                    <AlertDescription>
                      Si se han aplicado retroactivos (incrementos salariales, auxilios) que afectan
                      periodos con documentos ya transmitidos a la DIAN, debe generar{' '}
                      <strong>notas de ajuste tipo reemplazo</strong> para cada documento afectado
                      (Oficio DIAN 901706/2022). Use la opción &quot;Generar Nota de Ajuste&quot; en
                      el menú de acciones de cada documento aceptado.
                    </AlertDescription>
                  </Alert>
                )}

                {/* Tabla de documentos */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Documentos Electrónicos</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <DocumentosNETable
                      documentos={ne.documentos}
                      loading={ne.documentosLoading}
                      pagination={ne.pagination}
                      filters={ne.filters}
                      onCambiarPagina={ne.cambiarPagina}
                      onCambiarFiltros={ne.cambiarFiltros}
                      onEnviar={handleEnviarDocumento}
                      onDescargarXML={handleDescargarXML}
                      onConsultarEstado={handleConsultarEstado}
                      onVerDetalle={handleVerDetalle}
                      onGenerarNotaAjuste={handleAbrirNotaAjuste}
                      enviando={ne.procesando}
                    />
                  </CardContent>
                </Card>
              </>
            ) : (
              <Card>
                <CardContent className="py-12 text-center">
                  <FileText className="h-16 w-16 mx-auto text-muted-foreground/30" />
                  <h3 className="mt-4 text-lg font-medium">Seleccione un periodo</h3>
                  <p className="mt-2 text-muted-foreground">
                    Elija un periodo de nómina aprobado para ver y gestionar sus documentos electrónicos
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Tab: Configuración */}
          <TabsContent value="configuracion">
            <ConfiguracionNEForm
              config={ne.config}
              validacion={ne.validacion}
              loading={ne.configLoading}
              saving={ne.configSaving}
              onGuardar={ne.actualizarConfig}
            />
          </TabsContent>
        </Tabs>

        {/* Modal: Generar documentos */}
        <Dialog open={modalGenerarAbierto} onOpenChange={setModalGenerarAbierto}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Generar Documentos Electrónicos</DialogTitle>
              <DialogDescription>
                Se generarán documentos XML para todos los empleados del periodo que
                aún no tengan documento electrónico.
              </DialogDescription>
            </DialogHeader>

            {ne.estadisticas && (
              <div className="py-4">
                <p className="text-sm">
                  <strong>Periodo:</strong>{' '}
                  {periodos.find((p) => p.id === periodoId)?.codigo}
                </p>
                <p className="text-sm">
                  <strong>Pendientes de generar:</strong>{' '}
                  {ne.estadisticas.pendientes_generar} documentos
                </p>
              </div>
            )}

            <DialogFooter>
              <Button
                variant="outline"
                onClick={() => setModalGenerarAbierto(false)}
                disabled={ne.procesando}
              >
                Cancelar
              </Button>
              <Button onClick={handleGenerarPeriodo} disabled={ne.procesando}>
                {ne.procesando ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4 mr-2" />
                )}
                Generar
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Modal: Enviar pendientes */}
        <Dialog open={modalEnviarAbierto} onOpenChange={setModalEnviarAbierto}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Enviar Documentos a DIAN</DialogTitle>
              <DialogDescription>
                Se enviarán todos los documentos generados pendientes de envío a DIAN.
                Este proceso puede tomar varios minutos.
              </DialogDescription>
            </DialogHeader>

            {ne.estadisticas && (
              <div className="py-4">
                <p className="text-sm">
                  <strong>Documentos a enviar:</strong>{' '}
                  {ne.estadisticas.por_estado.generado}
                </p>
                <p className="text-sm text-muted-foreground">
                  Se procesarán en lotes de 50 documentos
                </p>
              </div>
            )}

            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                Asegúrese de que la configuración del certificado digital sea correcta
                antes de enviar documentos a DIAN.
              </AlertDescription>
            </Alert>

            <DialogFooter>
              <Button
                variant="outline"
                onClick={() => setModalEnviarAbierto(false)}
                disabled={ne.procesando}
              >
                Cancelar
              </Button>
              <Button onClick={handleEnviarPendientes} disabled={ne.procesando}>
                {ne.procesando ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Send className="h-4 w-4 mr-2" />
                )}
                Enviar a DIAN
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Modal: Detalle de documento */}
        <Dialog
          open={documentoIdDetalle !== null}
          onOpenChange={(open) => !open && setDocumentoIdDetalle(null)}
        >
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>Detalle del Documento</DialogTitle>
            </DialogHeader>

            {detalleDoc.loading ? (
              <div className="py-8 text-center">
                <Loader2 className="h-8 w-8 animate-spin mx-auto text-nomin-ne-accent" />
              </div>
            ) : detalleDoc.documento ? (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm text-muted-foreground">Número</p>
                    <p className="font-medium">{detalleDoc.documento.numero_completo}</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Tipo</p>
                    <p className="font-medium">{detalleDoc.documento.tipo_documento_display}</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Estado DIAN</p>
                    <p className="font-medium">{detalleDoc.documento.estado_dian_display}</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">CUNE</p>
                    <p className="font-mono text-xs break-all">
                      {detalleDoc.documento.cune || 'Sin generar'}
                    </p>
                  </div>
                </div>

                {/* Referencia a documento original (para notas de ajuste) */}
                {detalleDoc.documento.documento_referencia_numero && (
                  <div className="bg-nomin-ne-ref-bg border border-nomin-ne-ref-border rounded-lg p-3">
                    <p className="text-sm text-nomin-ne-ref-text">
                      <strong>Nota de ajuste de:</strong>{' '}
                      {detalleDoc.documento.documento_referencia_numero}
                    </p>
                  </div>
                )}

                {detalleDoc.documento.empleado && (
                  <div className="border-t pt-4">
                    <h4 className="text-sm font-medium mb-2">Empleado</h4>
                    <p>{detalleDoc.documento.empleado.nombre_completo}</p>
                    <p className="text-sm text-muted-foreground">
                      {detalleDoc.documento.empleado.tipo_identificacion}{' '}
                      {detalleDoc.documento.empleado.numero_identificacion}
                    </p>
                    {detalleDoc.documento.empleado.cargo && (
                      <p className="text-sm text-muted-foreground">
                        Cargo: {detalleDoc.documento.empleado.cargo}
                      </p>
                    )}
                  </div>
                )}

                {/* Periodo */}
                {detalleDoc.documento.periodo && (
                  <div className="border-t pt-4">
                    <h4 className="text-sm font-medium mb-2">Periodo</h4>
                    <div className="grid grid-cols-2 gap-2 text-sm">
                      <div>
                        <span className="text-muted-foreground">Código:</span>{' '}
                        {detalleDoc.documento.periodo.codigo}
                      </div>
                      <div>
                        <span className="text-muted-foreground">Tipo:</span>{' '}
                        {detalleDoc.documento.periodo.tipo_periodo}
                      </div>
                      <div>
                        <span className="text-muted-foreground">Desde:</span>{' '}
                        {detalleDoc.documento.fecha_inicio_pago}
                      </div>
                      <div>
                        <span className="text-muted-foreground">Hasta:</span>{' '}
                        {detalleDoc.documento.fecha_fin_pago}
                      </div>
                    </div>
                  </div>
                )}

                <div className="border-t pt-4">
                  <h4 className="text-sm font-medium mb-2">Valores</h4>
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <p className="text-xs text-muted-foreground">Devengados</p>
                      <p className="font-semibold text-nomin-ne-val-positive">
                        ${detalleDoc.documento.devengados.toLocaleString('es-CO')}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Deducciones</p>
                      <p className="font-semibold text-nomin-ne-val-negative">
                        ${detalleDoc.documento.deducciones.toLocaleString('es-CO')}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Total a Pagar</p>
                      <p className="font-semibold text-nomin-ne-val-total">
                        ${detalleDoc.documento.total_pagar.toLocaleString('es-CO')}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Timeline de procesamiento */}
                <div className="border-t pt-4">
                  <h4 className="text-sm font-medium mb-2">Trazabilidad</h4>
                  <div className="space-y-2 text-sm">
                    {detalleDoc.documento.fecha_generacion && (
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-2 rounded-full bg-blue-500" />
                        <span className="text-muted-foreground">Generado:</span>
                        <span>{new Date(detalleDoc.documento.fecha_generacion).toLocaleString('es-CO')}</span>
                      </div>
                    )}
                    {detalleDoc.documento.fecha_envio && (
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-2 rounded-full bg-yellow-500" />
                        <span className="text-muted-foreground">Enviado:</span>
                        <span>{new Date(detalleDoc.documento.fecha_envio).toLocaleString('es-CO')}</span>
                      </div>
                    )}
                    {detalleDoc.documento.fecha_respuesta && (
                      <div className="flex items-center gap-2">
                        <div className={`h-2 w-2 rounded-full ${detalleDoc.documento.estado_dian === 'aceptado' ? 'bg-green-500' : 'bg-red-500'}`} />
                        <span className="text-muted-foreground">Respuesta:</span>
                        <span>{new Date(detalleDoc.documento.fecha_respuesta).toLocaleString('es-CO')}</span>
                      </div>
                    )}
                    {detalleDoc.documento.track_id && (
                      <div className="flex items-center gap-2">
                        <span className="text-muted-foreground">Track ID:</span>
                        <span className="font-mono text-xs">{detalleDoc.documento.track_id}</span>
                      </div>
                    )}
                    {detalleDoc.documento.intentos_envio > 0 && (
                      <div className="flex items-center gap-2">
                        <span className="text-muted-foreground">Intentos de envío:</span>
                        <span>{detalleDoc.documento.intentos_envio}</span>
                      </div>
                    )}
                  </div>
                </div>

                {detalleDoc.documento.mensaje_respuesta && (
                  <div className="border-t pt-4">
                    <h4 className="text-sm font-medium mb-2">Respuesta DIAN</h4>
                    <p className="text-sm">{detalleDoc.documento.mensaje_respuesta}</p>
                    {detalleDoc.documento.codigo_respuesta && (
                      <p className="text-xs text-muted-foreground mt-1">
                        Código: {detalleDoc.documento.codigo_respuesta}
                      </p>
                    )}
                  </div>
                )}

                {detalleDoc.documento.observaciones && (
                  <div className="border-t pt-4">
                    <h4 className="text-sm font-medium mb-2">Observaciones</h4>
                    <p className="text-sm text-muted-foreground">{detalleDoc.documento.observaciones}</p>
                  </div>
                )}

                {detalleDoc.documento.ultimo_error && (
                  <Alert variant="destructive">
                    <AlertTriangle className="h-4 w-4" />
                    <AlertDescription>{detalleDoc.documento.ultimo_error}</AlertDescription>
                  </Alert>
                )}
              </div>
            ) : null}

            <DialogFooter>
              {detalleDoc.documento?.estado_dian === 'aceptado' &&
                detalleDoc.documento?.tipo_documento === 'NOM' && (
                <Button
                  variant="outline"
                  onClick={() => {
                    setDocumentoIdDetalle(null);
                    // Construimos un DocumentoNEListItem parcial para el modal
                    const doc = detalleDoc.documento!;
                    handleAbrirNotaAjuste({
                      id: doc.id,
                      numero_completo: doc.numero_completo,
                      tipo_documento: doc.tipo_documento,
                      tipo_documento_display: doc.tipo_documento_display,
                      empleado_codigo: doc.empleado?.codigo || '',
                      empleado_nombre: doc.empleado?.nombre_completo || '',
                      periodo_codigo: doc.periodo?.codigo || '',
                      fecha_generacion: doc.fecha_generacion,
                      fecha_emision: doc.fecha_emision,
                      devengados: doc.devengados,
                      deducciones: doc.deducciones,
                      total_pagar: doc.total_pagar,
                      estado_dian: doc.estado_dian,
                      estado_dian_display: doc.estado_dian_display,
                      cune: doc.cune,
                      intentos_envio: doc.intentos_envio,
                      created_at: doc.created_at,
                    });
                  }}
                >
                  <FileEdit className="h-4 w-4 mr-2" />
                  Generar Nota de Ajuste
                </Button>
              )}
              {detalleDoc.documento?.cune && (
                <Button
                  variant="outline"
                  onClick={() =>
                    handleDescargarXML(
                      detalleDoc.documento!.id,
                      detalleDoc.documento!.numero_completo
                    )
                  }
                >
                  <Download className="h-4 w-4 mr-2" />
                  Descargar XML
                </Button>
              )}
              <Button variant="secondary" onClick={() => setDocumentoIdDetalle(null)}>
                Cerrar
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Modal: Nota de Ajuste */}
        <NotaAjusteModal
          open={modalNotaAjusteAbierto}
          onOpenChange={setModalNotaAjusteAbierto}
          documento={documentoParaNota}
          onConfirmar={handleGenerarNotaAjuste}
          procesando={ne.procesando}
        />
      </div>
  );
}

export default NominaElectronicaPage;
