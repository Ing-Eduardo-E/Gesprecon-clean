/**
 * Modal para importación masiva de Deudores desde Excel/CSV
 * Diseñado especialmente para EICE con miles de suscriptores
 * 
 * Características:
 * - Drag & Drop de archivos Excel/CSV
 * - Vista previa de datos antes de importar
 * - Mapeo automático de columnas
 * - Validación en tiempo real
 * - Progreso de importación
 * - Reporte de errores detallado
 */

import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import * as XLSX from 'xlsx';
import { saveAs } from 'file-saver';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Upload,
  FileSpreadsheet,
  Download,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Loader2,
  FileWarning,
  Users,
  RefreshCw,
} from 'lucide-react';
import { toast } from 'sonner';
import { useImportarDeudores } from '../hooks';
import { logger } from '@/utils/logger'
import {
  TipoDeudor,
  TipoDeudorLabels,
  TipoPersona,
  TipoPersonaLabels,
  TipoIdentificacion,
  TipoIdentificacionLabels,
  type DeudorFormData,
  type ImportarDeudoresResult,
  type TipoDeudorType,
  type TipoIdentificacionType,
} from '../types';

// ===== CONFIGURACIÓN DE COLUMNAS =====

interface ColumnaConfig {
  key: keyof DeudorFormData | 'ignorar';
  label: string;
  requerido: boolean;
  ejemplo: string;
}

const COLUMNAS_DISPONIBLES: ColumnaConfig[] = [
  { key: 'tipo_deudor', label: 'Tipo de Deudor', requerido: true, ejemplo: 'USUARIO_SERVICIO' },
  { key: 'tipo_persona', label: 'Tipo de Persona', requerido: true, ejemplo: 'NATURAL' },
  { key: 'tipo_identificacion', label: 'Tipo ID', requerido: true, ejemplo: 'CC' },
  { key: 'numero_identificacion', label: 'Número ID', requerido: true, ejemplo: '123456789' },
  { key: 'digito_verificacion', label: 'DV', requerido: false, ejemplo: '1' },
  { key: 'primer_nombre', label: 'Primer Nombre', requerido: false, ejemplo: 'Juan' },
  { key: 'segundo_nombre', label: 'Segundo Nombre', requerido: false, ejemplo: 'Carlos' },
  { key: 'primer_apellido', label: 'Primer Apellido', requerido: false, ejemplo: 'Pérez' },
  { key: 'segundo_apellido', label: 'Segundo Apellido', requerido: false, ejemplo: 'García' },
  { key: 'razon_social', label: 'Razón Social', requerido: false, ejemplo: 'Empresa SAS' },
  { key: 'direccion', label: 'Dirección', requerido: true, ejemplo: 'Calle 123 #45-67' },
  { key: 'ciudad', label: 'Ciudad', requerido: false, ejemplo: 'Albán' },
  { key: 'departamento', label: 'Departamento', requerido: false, ejemplo: 'Cundinamarca' },
  { key: 'telefono', label: 'Teléfono', requerido: false, ejemplo: '6011234567' },
  { key: 'celular', label: 'Celular', requerido: false, ejemplo: '3001234567' },
  { key: 'email', label: 'Email', requerido: false, ejemplo: 'correo@ejemplo.com' },
  // Campos EICE
  { key: 'codigo_cliente', label: 'Código Cliente', requerido: false, ejemplo: 'CLI-001' },
  { key: 'numero_cuenta_servicio', label: 'N° Cuenta/Suscriptor', requerido: false, ejemplo: '12345678' },
  { key: 'estrato', label: 'Estrato', requerido: false, ejemplo: '3' },
  { key: 'zona', label: 'Zona/Sector', requerido: false, ejemplo: 'Zona Norte' },
  { key: 'ruta', label: 'Ruta', requerido: false, ejemplo: 'R-01' },
  { key: 'observaciones', label: 'Observaciones', requerido: false, ejemplo: 'Usuario activo' },
];

// ===== INTERFACES =====

export interface ImportarDeudoresModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: (resultado: ImportarDeudoresResult) => void;
  /** Tipo de deudor predeterminado para la importación */
  tipoDeudorPredeterminado?: string;
}

interface FilaExcel {
  [key: string]: string | number | undefined;
}

interface MapeoColumna {
  columnaExcel: string;
  campoDeudor: keyof DeudorFormData | 'ignorar';
}

interface ErrorFila {
  fila: number;
  errores: string[];
  datos: FilaExcel;
}

// ===== COMPONENTE PRINCIPAL =====

export const ImportarDeudoresModal: React.FC<ImportarDeudoresModalProps> = ({
  open,
  onOpenChange,
  onSuccess,
  tipoDeudorPredeterminado = TipoDeudor.USUARIO_SERVICIO,
}) => {
  // Estados
  const [paso, setPaso] = useState<'cargar' | 'mapear' | 'revisar' | 'importando' | 'resultado'>('cargar');
  const [archivo, setArchivo] = useState<File | null>(null);
  const [datosExcel, setDatosExcel] = useState<FilaExcel[]>([]);
  const [columnasExcel, setColumnasExcel] = useState<string[]>([]);
  const [mapeoColumnas, setMapeoColumnas] = useState<MapeoColumna[]>([]);
  const [datosParaImportar, setDatosParaImportar] = useState<DeudorFormData[]>([]);
  const [erroresValidacion, setErroresValidacion] = useState<ErrorFila[]>([]);
  const [progresoImportacion, setProgresoImportacion] = useState(0);
  const [resultado, setResultado] = useState<ImportarDeudoresResult | null>(null);

  const importarMutation = useImportarDeudores();

  // ===== DRAG & DROP =====
  const onDrop = useCallback((acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) {
      setArchivo(file);
      procesarArchivo(file);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'text/csv': ['.csv'],
    },
    maxFiles: 1,
  });

  // ===== PROCESAR ARCHIVO =====
  const procesarArchivo = async (file: File) => {
    try {
      const data = await file.arrayBuffer();
      const workbook = XLSX.read(data);
      const sheetName = workbook.SheetNames[0];
      const worksheet = workbook.Sheets[sheetName];
      const jsonData = XLSX.utils.sheet_to_json<FilaExcel>(worksheet, { defval: '' });

      if (jsonData.length === 0) {
        toast.error('El archivo está vacío');
        return;
      }

      // Obtener nombres de columnas
      const columnas = Object.keys(jsonData[0]);
      setColumnasExcel(columnas);
      setDatosExcel(jsonData);

      // Intentar mapeo automático
      const mapeoAutomatico = intentarMapeoAutomatico(columnas);
      setMapeoColumnas(mapeoAutomatico);

      setPaso('mapear');
      toast.success(`Archivo cargado: ${jsonData.length} registros encontrados`);
    } catch (error) {
      logger.error('Error al procesar archivo:', error);
      toast.error('Error al leer el archivo. Verifique el formato.');
    }
  };

  // ===== MAPEO AUTOMÁTICO =====
  const intentarMapeoAutomatico = (columnas: string[]): MapeoColumna[] => {
    const mapeoSugerencias: Record<string, string[]> = {
      'tipo_deudor': ['tipo_deudor'],
      'tipo_persona': ['tipo_persona'],
      'tipo_identificacion': ['tipo_identificacion', 'tipo_id', 'tipo_documento'],
      'numero_identificacion': ['numero_identificacion', 'identificacion', 'documento', 'cedula', 'nit'],
      'digito_verificacion': ['digito_verificacion', 'dv'],
      'primer_nombre': ['primer_nombre', 'nombre', 'nombres', 'name'],
      'segundo_nombre': ['segundo_nombre'],
      'primer_apellido': ['primer_apellido', 'apellido', 'apellidos'],
      'segundo_apellido': ['segundo_apellido'],
      'razon_social': ['razon_social', 'empresa', 'nombre_empresa'],
      'direccion': ['direccion', 'address', 'dir'],
      'ciudad': ['ciudad', 'municipio', 'city'],
      'departamento': ['departamento', 'depto'],
      'telefono': ['telefono', 'tel', 'fijo'],
      'celular': ['celular', 'movil', 'cel'],
      'email': ['email', 'correo', 'mail'],
      'codigo_cliente': ['codigo_cliente', 'codigo', 'cod_cliente'],
      'numero_cuenta_servicio': ['numero_cuenta_servicio', 'cuenta', 'suscriptor', 'numero_cuenta'],
      'estrato': ['estrato'],
      'zona': ['zona', 'sector'],
      'ruta': ['ruta'],
      'observaciones': ['observaciones', 'notas'],
    };

    return columnas.map((columna) => {
      const columnaLower = columna.toLowerCase().replace(/[\s_-]/g, '_');
      
      for (const [campo, aliases] of Object.entries(mapeoSugerencias)) {
        for (const alias of aliases) {
          if (columnaLower.includes(alias.toLowerCase())) {
            return {
              columnaExcel: columna,
              campoDeudor: campo as keyof DeudorFormData,
            };
          }
        }
      }

      return {
        columnaExcel: columna,
        campoDeudor: 'ignorar' as const,
      };
    });
  };

  // ===== ACTUALIZAR MAPEO =====
  const actualizarMapeo = (columnaExcel: string, campoDeudor: keyof DeudorFormData | 'ignorar') => {
    setMapeoColumnas((prev) =>
      prev.map((m) =>
        m.columnaExcel === columnaExcel ? { ...m, campoDeudor } : m
      )
    );
  };

  // ===== VALIDAR Y PREPARAR DATOS =====
  const validarYPrepararDatos = () => {
    const datos: DeudorFormData[] = [];
    const errores: ErrorFila[] = [];

    datosExcel.forEach((fila, index) => {
      const registro: Partial<DeudorFormData> = {
        tipo_deudor: tipoDeudorPredeterminado as TipoDeudorType,
        tipo_persona: TipoPersona.NATURAL,
        tipo_identificacion: TipoIdentificacion.CC,
      };
      const erroresFila: string[] = [];

      // Aplicar mapeo
      mapeoColumnas.forEach(({ columnaExcel, campoDeudor }) => {
        if (campoDeudor !== 'ignorar') {
          let valor = fila[columnaExcel];
          
          // Convertir a string y limpiar
          if (valor !== undefined && valor !== null) {
            valor = String(valor).trim();
            
            // Manejar campos numéricos
            if (campoDeudor === 'estrato' && valor) {
              registro[campoDeudor] = parseInt(valor) || undefined;
            } else if (valor) {
              (registro as Record<string, unknown>)[campoDeudor] = valor;
            }
          }
        }
      });

      // Normalizar tipo_deudor
      if (registro.tipo_deudor) {
        const tipoUpper = String(registro.tipo_deudor).toUpperCase().replace(/\s+/g, '_');
        if (Object.keys(TipoDeudor).includes(tipoUpper)) {
          registro.tipo_deudor = tipoUpper as TipoDeudorType;
        }
      }

      // Normalizar tipo_persona
      if (registro.tipo_persona) {
        const tipoUpper = String(registro.tipo_persona).toUpperCase();
        if (tipoUpper === 'NATURAL' || tipoUpper === 'PERSONA NATURAL' || tipoUpper === 'N') {
          registro.tipo_persona = TipoPersona.NATURAL;
        } else if (tipoUpper === 'JURIDICA' || tipoUpper === 'PERSONA JURIDICA' || tipoUpper === 'J') {
          registro.tipo_persona = TipoPersona.JURIDICA;
        }
      }

      // Normalizar tipo_identificacion
      if (registro.tipo_identificacion) {
        const tipoUpper = String(registro.tipo_identificacion).toUpperCase();
        if (Object.keys(TipoIdentificacion).includes(tipoUpper)) {
          registro.tipo_identificacion = tipoUpper as TipoIdentificacionType;
        }
      }

      // Validaciones
      if (!registro.numero_identificacion) {
        erroresFila.push('Número de identificación es requerido');
      }
      if (!registro.direccion) {
        erroresFila.push('Dirección es requerida');
      }

      // Validar según tipo de persona
      if (registro.tipo_persona === TipoPersona.NATURAL) {
        if (!registro.primer_nombre && !registro.razon_social) {
          erroresFila.push('Persona natural requiere nombre o razón social');
        }
      } else if (registro.tipo_persona === TipoPersona.JURIDICA) {
        if (!registro.razon_social) {
          erroresFila.push('Persona jurídica requiere razón social');
        }
      }

      if (erroresFila.length > 0) {
        errores.push({ fila: index + 2, errores: erroresFila, datos: fila });
      } else {
        datos.push(registro as DeudorFormData);
      }
    });

    setDatosParaImportar(datos);
    setErroresValidacion(errores);
    setPaso('revisar');
  };

  // ===== EJECUTAR IMPORTACIÓN =====
  const ejecutarImportacion = async () => {
    setPaso('importando');
    setProgresoImportacion(0);

    try {
      // Dividir en lotes para mostrar progreso
      const TAMANO_LOTE = 50;
      const lotes: DeudorFormData[][] = [];
      
      for (let i = 0; i < datosParaImportar.length; i += TAMANO_LOTE) {
        lotes.push(datosParaImportar.slice(i, i + TAMANO_LOTE));
      }

      let totalCreados = 0;
      let totalActualizados = 0;
      const todosErrores: Array<{ fila: number; error: string | Record<string, string[]> }> = [];

      for (let i = 0; i < lotes.length; i++) {
        const resultado = await importarMutation.mutateAsync(lotes[i]);
        totalCreados += resultado.creados;
        totalActualizados += resultado.actualizados;
        todosErrores.push(...resultado.errores);
        
        setProgresoImportacion(Math.round(((i + 1) / lotes.length) * 100));
      }

      const resultadoFinal: ImportarDeudoresResult = {
        creados: totalCreados,
        actualizados: totalActualizados,
        errores: todosErrores,
      };

      setResultado(resultadoFinal);
      setPaso('resultado');
      onSuccess?.(resultadoFinal);
      
      toast.success(`Importación completada: ${totalCreados} creados, ${totalActualizados} actualizados`);
    } catch (error) {
      logger.error('Error en importación:', error);
      toast.error('Error durante la importación');
      setPaso('revisar');
    }
  };

  // ===== DESCARGAR PLANTILLA =====
  const descargarPlantilla = () => {
    const plantilla = [
      {
        tipo_deudor: 'USUARIO_SERVICIO',
        tipo_persona: 'NATURAL',
        tipo_identificacion: 'CC',
        numero_identificacion: '123456789',
        digito_verificacion: '',
        primer_nombre: 'Juan',
        segundo_nombre: 'Carlos',
        primer_apellido: 'Pérez',
        segundo_apellido: 'García',
        razon_social: '',
        direccion: 'Calle 123 #45-67',
        ciudad: 'Albán',
        departamento: 'Cundinamarca',
        telefono: '6011234567',
        celular: '3001234567',
        email: 'juan.perez@email.com',
        codigo_cliente: 'CLI-001',
        numero_cuenta_servicio: '12345678',
        estrato: '3',
        zona: 'Centro',
        ruta: 'R-01',
        observaciones: 'Usuario activo',
      },
      {
        tipo_deudor: 'USUARIO_SERVICIO',
        tipo_persona: 'JURIDICA',
        tipo_identificacion: 'NIT',
        numero_identificacion: '900123456',
        digito_verificacion: '1',
        primer_nombre: '',
        segundo_nombre: '',
        primer_apellido: '',
        segundo_apellido: '',
        razon_social: 'Empresa de Ejemplo SAS',
        direccion: 'Carrera 45 #12-34',
        ciudad: 'Albán',
        departamento: 'Cundinamarca',
        telefono: '6019876543',
        celular: '3109876543',
        email: 'contacto@empresa.com',
        codigo_cliente: 'CLI-002',
        numero_cuenta_servicio: '87654321',
        estrato: '4',
        zona: 'Industrial',
        ruta: 'R-02',
        observaciones: 'Empresa comercial',
      },
    ];

    const ws = XLSX.utils.json_to_sheet(plantilla);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Deudores');

    // Agregar hoja de instrucciones
    const instrucciones = [
      ['INSTRUCCIONES PARA IMPORTACIÓN DE DEUDORES'],
      [''],
      ['Campos Requeridos:'],
      ['- numero_identificacion: Número de documento del deudor'],
      ['- direccion: Dirección completa'],
      [''],
      ['Tipos de Deudor válidos:'],
      ...Object.entries(TipoDeudorLabels).map(([key, label]) => [`- ${key}: ${label}`]),
      [''],
      ['Tipos de Persona:'],
      ['- NATURAL: Persona Natural'],
      ['- JURIDICA: Persona Jurídica'],
      [''],
      ['Tipos de Identificación:'],
      ...Object.entries(TipoIdentificacionLabels).map(([key, label]) => [`- ${key}: ${label}`]),
      [''],
      ['Campos EICE (Empresas de Servicios):'],
      ['- codigo_cliente: Código interno del cliente'],
      ['- numero_cuenta_servicio: Número de cuenta o suscriptor'],
      ['- estrato: Estrato socioeconómico (1-6)'],
      ['- zona: Zona o sector'],
      ['- ruta: Ruta de lectura'],
    ];

    const wsInstrucciones = XLSX.utils.aoa_to_sheet(instrucciones);
    XLSX.utils.book_append_sheet(wb, wsInstrucciones, 'Instrucciones');

    const excelBuffer = XLSX.write(wb, { bookType: 'xlsx', type: 'array' });
    const blob = new Blob([excelBuffer], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
    saveAs(blob, 'plantilla_importacion_deudores.xlsx');
    
    toast.success('Plantilla descargada');
  };

  // ===== REINICIAR =====
  const reiniciar = () => {
    setPaso('cargar');
    setArchivo(null);
    setDatosExcel([]);
    setColumnasExcel([]);
    setMapeoColumnas([]);
    setDatosParaImportar([]);
    setErroresValidacion([]);
    setProgresoImportacion(0);
    setResultado(null);
  };

  // ===== CERRAR =====
  const handleClose = () => {
    reiniciar();
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            Importar Deudores desde Excel
          </DialogTitle>
          <DialogDescription>
            Cargue un archivo Excel o CSV con los datos de suscriptores/usuarios para importación masiva
          </DialogDescription>
        </DialogHeader>

        <div className="flex-1 overflow-auto">
          {/* PASO 1: CARGAR ARCHIVO */}
          {paso === 'cargar' && (
            <div className="space-y-4">
              {/* Zona de Drop */}
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors
                  ${isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}`}
              >
                <input {...getInputProps()} />
                <FileSpreadsheet className="h-12 w-12 mx-auto mb-4 text-gray-400" />
                {isDragActive ? (
                  <p className="text-blue-600 font-medium">Suelte el archivo aquí...</p>
                ) : (
                  <>
                    <p className="text-gray-600 font-medium">
                      Arrastre un archivo Excel/CSV aquí o haga clic para seleccionar
                    </p>
                    <p className="text-sm text-gray-400 mt-2">
                      Formatos soportados: .xlsx, .xls, .csv
                    </p>
                  </>
                )}
              </div>

              {/* Descargar Plantilla */}
              <Alert>
                <Download className="h-4 w-4" />
                <AlertDescription className="flex items-center justify-between">
                  <span>¿No tiene un archivo? Descargue la plantilla con el formato correcto.</span>
                  <Button variant="outline" size="sm" onClick={descargarPlantilla}>
                    <Download className="h-4 w-4 mr-2" />
                    Descargar Plantilla
                  </Button>
                </AlertDescription>
              </Alert>
            </div>
          )}

          {/* PASO 2: MAPEAR COLUMNAS */}
          {paso === 'mapear' && (
            <div className="space-y-4">
              <Alert>
                <FileSpreadsheet className="h-4 w-4" />
                <AlertDescription>
                  <strong>{archivo?.name}</strong> - {datosExcel.length} registros encontrados.
                  Verifique que las columnas estén correctamente mapeadas.
                </AlertDescription>
              </Alert>

              <ScrollArea className="h-[400px]">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Columna en Excel</TableHead>
                      <TableHead>Mapear a Campo</TableHead>
                      <TableHead>Ejemplo de Datos</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {mapeoColumnas.map((mapeo) => (
                      <TableRow key={mapeo.columnaExcel}>
                        <TableCell className="font-medium">{mapeo.columnaExcel}</TableCell>
                        <TableCell>
                          <Select
                            value={mapeo.campoDeudor}
                            onValueChange={(v) => actualizarMapeo(mapeo.columnaExcel, v as keyof DeudorFormData | 'ignorar')}
                          >
                            <SelectTrigger className="w-[200px]">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="ignorar">— Ignorar —</SelectItem>
                              {COLUMNAS_DISPONIBLES.map((col) => (
                                <SelectItem key={col.key} value={col.key}>
                                  {col.label} {col.requerido && '*'}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </TableCell>
                        <TableCell className="text-gray-500 text-sm max-w-[200px] truncate">
                          {datosExcel[0]?.[mapeo.columnaExcel]?.toString() || '—'}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </ScrollArea>

              <div className="flex justify-between pt-4 border-t">
                <Button variant="outline" onClick={reiniciar}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Cargar otro archivo
                </Button>
                <Button onClick={validarYPrepararDatos}>
                  Validar y Continuar
                </Button>
              </div>
            </div>
          )}

          {/* PASO 3: REVISAR ANTES DE IMPORTAR */}
          {paso === 'revisar' && (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div className="bg-green-50 p-4 rounded-lg text-center">
                  <CheckCircle2 className="h-8 w-8 mx-auto mb-2 text-green-600" />
                  <div className="text-2xl font-bold text-green-700">{datosParaImportar.length}</div>
                  <div className="text-sm text-green-600">Registros válidos</div>
                </div>
                <div className="bg-red-50 p-4 rounded-lg text-center">
                  <XCircle className="h-8 w-8 mx-auto mb-2 text-red-600" />
                  <div className="text-2xl font-bold text-red-700">{erroresValidacion.length}</div>
                  <div className="text-sm text-red-600">Con errores</div>
                </div>
                <div className="bg-blue-50 p-4 rounded-lg text-center">
                  <Users className="h-8 w-8 mx-auto mb-2 text-blue-600" />
                  <div className="text-2xl font-bold text-blue-700">{datosExcel.length}</div>
                  <div className="text-sm text-blue-600">Total en archivo</div>
                </div>
              </div>

              <Tabs defaultValue="validos">
                <TabsList>
                  <TabsTrigger value="validos">
                    Registros Válidos ({datosParaImportar.length})
                  </TabsTrigger>
                  <TabsTrigger value="errores">
                    Errores ({erroresValidacion.length})
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="validos" className="mt-4">
                  <ScrollArea className="h-[250px]">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>#</TableHead>
                          <TableHead>Identificación</TableHead>
                          <TableHead>Nombre/Razón Social</TableHead>
                          <TableHead>Dirección</TableHead>
                          <TableHead>Código Cliente</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {datosParaImportar.slice(0, 50).map((deudor, idx) => (
                          <TableRow key={idx}>
                            <TableCell>{idx + 1}</TableCell>
                            <TableCell className="font-mono">
                              {deudor.tipo_identificacion} {deudor.numero_identificacion}
                            </TableCell>
                            <TableCell>
                              {deudor.razon_social || 
                               `${deudor.primer_nombre || ''} ${deudor.primer_apellido || ''}`.trim()}
                            </TableCell>
                            <TableCell className="max-w-[200px] truncate">
                              {deudor.direccion}
                            </TableCell>
                            <TableCell>{deudor.codigo_cliente || '—'}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                    {datosParaImportar.length > 50 && (
                      <p className="text-center text-gray-500 py-2">
                        ... y {datosParaImportar.length - 50} registros más
                      </p>
                    )}
                  </ScrollArea>
                </TabsContent>

                <TabsContent value="errores" className="mt-4">
                  {erroresValidacion.length === 0 ? (
                    <Alert>
                      <CheckCircle2 className="h-4 w-4" />
                      <AlertDescription>
                        ¡Todos los registros son válidos!
                      </AlertDescription>
                    </Alert>
                  ) : (
                    <ScrollArea className="h-[250px]">
                      {erroresValidacion.map((error, idx) => (
                        <div key={idx} className="p-3 mb-2 bg-red-50 rounded-lg">
                          <div className="flex items-center gap-2 mb-1">
                            <FileWarning className="h-4 w-4 text-red-500" />
                            <span className="font-medium text-red-700">
                              Fila {error.fila}
                            </span>
                          </div>
                          <ul className="text-sm text-red-600 list-disc list-inside">
                            {error.errores.map((e, i) => (
                              <li key={i}>{e}</li>
                            ))}
                          </ul>
                        </div>
                      ))}
                    </ScrollArea>
                  )}
                </TabsContent>
              </Tabs>

              <div className="flex justify-between pt-4 border-t">
                <Button variant="outline" onClick={() => setPaso('mapear')}>
                  Volver a Mapeo
                </Button>
                <Button 
                  onClick={ejecutarImportacion}
                  disabled={datosParaImportar.length === 0}
                >
                  <Upload className="h-4 w-4 mr-2" />
                  Importar {datosParaImportar.length} Registros
                </Button>
              </div>
            </div>
          )}

          {/* PASO 4: IMPORTANDO */}
          {paso === 'importando' && (
            <div className="py-8 text-center space-y-6">
              <Loader2 className="h-12 w-12 mx-auto animate-spin text-blue-500" />
              <div>
                <h3 className="text-lg font-medium">Importando deudores...</h3>
                <p className="text-gray-500">Por favor espere, no cierre esta ventana</p>
              </div>
              <div className="max-w-md mx-auto">
                <Progress value={progresoImportacion} className="h-3" />
                <p className="text-sm text-gray-500 mt-2">{progresoImportacion}% completado</p>
              </div>
            </div>
          )}

          {/* PASO 5: RESULTADO */}
          {paso === 'resultado' && resultado && (
            <div className="space-y-4">
              <Alert className="border-green-500 bg-green-50">
                <CheckCircle2 className="h-4 w-4 text-green-600" />
                <AlertDescription className="text-green-700">
                  <strong>¡Importación completada exitosamente!</strong>
                </AlertDescription>
              </Alert>

              <div className="grid grid-cols-3 gap-4">
                <div className="bg-green-50 p-4 rounded-lg text-center">
                  <div className="text-2xl font-bold text-green-700">{resultado.creados}</div>
                  <div className="text-sm text-green-600">Nuevos creados</div>
                </div>
                <div className="bg-blue-50 p-4 rounded-lg text-center">
                  <div className="text-2xl font-bold text-blue-700">{resultado.actualizados}</div>
                  <div className="text-sm text-blue-600">Actualizados</div>
                </div>
                <div className="bg-red-50 p-4 rounded-lg text-center">
                  <div className="text-2xl font-bold text-red-700">{resultado.errores.length}</div>
                  <div className="text-sm text-red-600">Con errores</div>
                </div>
              </div>

              {resultado.errores.length > 0 && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>
                    <p className="mb-2">Algunos registros no pudieron importarse:</p>
                    <ScrollArea className="h-[150px]">
                      {resultado.errores.map((error, idx) => (
                        <div key={idx} className="text-sm mb-1">
                          <strong>Fila {error.fila}:</strong>{' '}
                          {typeof error.error === 'string'
                            ? error.error
                            : JSON.stringify(error.error)}
                        </div>
                      ))}
                    </ScrollArea>
                  </AlertDescription>
                </Alert>
              )}

              <div className="flex justify-end pt-4 border-t">
                <Button onClick={handleClose}>Cerrar</Button>
              </div>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default ImportarDeudoresModal;