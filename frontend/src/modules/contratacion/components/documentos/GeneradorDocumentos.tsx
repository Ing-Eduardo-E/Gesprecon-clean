// components/documentos/GeneradorDocumentos.tsx
import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

import {
  FileText, Download, Eye, Check, AlertCircle,
  Scale
} from 'lucide-react';
import { DOCUMENTOS_POR_MODALIDAD, type ConfigDocumentoModalidad } from '../../config/documentosModalidad';
import { generadorDocumentosService } from '../../services/generadorDocumentos';
import { ProcesoContratacion } from '../../types/proceso.types';

type DocumentoConfig = ConfigDocumentoModalidad['documentos'][number];

interface GeneradorDocumentosProps {
  proceso: ProcesoContratacion;
}

export function GeneradorDocumentos({ proceso }: GeneradorDocumentosProps) {
  // Obtener documentos configurados para esta modalidad y etapa
  const documentosConfig = DOCUMENTOS_POR_MODALIDAD.filter(
    config => config.modalidad === proceso.modalidad
  );

  // Agrupar por etapa
  const documentosPorEtapa = documentosConfig.reduce<Record<string, DocumentoConfig[]>>((acc, config) => {
    acc[config.etapa] = config.documentos;
    return acc;
  }, {});

  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const generarMutation = useMutation({
    mutationFn: async (tipoDocumento: string) => {
      // mapping generic doc generation method per type string name
      const fnName = 'generar' + tipoDocumento.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join('');

      const service = generadorDocumentosService as Record<string, unknown>;
      const fn = typeof service[fnName] === 'function'
        ? (service[fnName] as typeof generadorDocumentosService.generarEstudiosPrevios)
        : generadorDocumentosService.generarEstudiosPrevios;

      const blob = await fn({
        proceso,
        empresa: proceso.empresa,
        plantilla: tipoDocumento,
      });

      // Descargar archivo
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${tipoDocumento}_${proceso.numero}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    },
    onError: (error: Error) => {
      setErrorMsg(error.message || 'Error al generar el documento');
    },
    onSuccess: () => setErrorMsg(null),
  });

  return (
    <div className="space-y-6">
      {errorMsg && (
        <div role="alert" aria-live="polite" className="flex items-center gap-2 p-3 rounded-md bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 text-sm border border-red-200 dark:border-red-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {errorMsg}
        </div>
      )}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Documentos del Proceso {proceso.numero}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground mb-4">
            Modalidad: <Badge>{proceso.modalidad}</Badge>
          </p>

          {/* Documentos por etapa */}
          {Object.entries(documentosPorEtapa).map(([etapa, docs]) => (
            <div key={etapa} className="mb-6">
              <h3 className="font-semibold mb-3 flex items-center gap-2">
                <Badge variant="outline">{etapa}</Badge>
              </h3>

              <div className="grid gap-3">
                {docs.map((doc, index) => {
                  const yaGenerado = proceso.documentos.some(
                    d => d.tipoDocumento === doc.tipo && d.estado === 'GENERADO'
                  );
                  return (
                    <div
                      key={doc.tipo}
                      className={`p-4 border rounded-lg flex items-center justify-between
                          ${yaGenerado ? 'bg-green-50 dark:bg-green-950' : 'bg-white dark:bg-slate-900'}
                        `}
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-muted-foreground font-mono">
                          {String(index + 1).padStart(2, '0')}
                        </span>
                        <div>
                          <p className="font-medium">{doc.nombre}</p>
                          <div className="flex items-center gap-2 mt-1">
                            {doc.obligatorio && (
                              <Badge variant="destructive" className="text-xs bg-red-100 text-red-800">
                                Obligatorio
                              </Badge>
                            )}
                            {/* Mostrar normativa */}
                            {doc.normativa.slice(0, 1).map((n, i) => (
                              <Badge key={i} variant="outline" className="text-xs">
                                <Scale className="h-3 w-3 mr-1 inline-block" />
                                {n.norma} - {n.articulo}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {yaGenerado ? (
                          <>
                            <Check className="h-5 w-5 text-green-600" />
                            <Button variant="outline" size="sm">
                              <Eye className="h-4 w-4 mr-1 inline-block" />
                              Ver
                            </Button>
                            <Button variant="outline" size="sm">
                              <Download className="h-4 w-4 mr-1 inline-block" />
                              Descargar
                            </Button>
                          </>
                        ) : (
                          <Button
                            size="sm"
                            onClick={() => generarMutation.mutate(doc.tipo)}
                            disabled={generarMutation.isPending || !doc.plantilla}
                          >
                            <FileText className="h-4 w-4 mr-1 inline-block" />
                            Generar
                          </Button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
