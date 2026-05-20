/**
 * Servicio API para Documentos Contractuales
 * Basado en: backend/apps/contratacion/presentation/api/views/documento_contractual_viewset.py
 */

import api from '@/services/api';
import type {
  DocumentoContractual,
  GenerarDocumentoData,
  GenerarDocumentoResponse,
  ExportarPDFData,
  ExportarWordData,
  DocumentosFilters,
  DocumentosPaginatedResponse,
  EstadoDocumentoType,
} from '../types/documento.types';

/**
 * Servicio de Documentos Contractuales
 * Implementación singleton
 */
class DocumentoService {
  private baseURL = '/contratacion/documentos';

  /**
   * Listar documentos con filtros
   */
  async list(params?: DocumentosFilters): Promise<DocumentosPaginatedResponse> {
    const response = await api.get<DocumentosPaginatedResponse>(
      `${this.baseURL}/`,
      { params }
    );
    return response.data;
  }

  /**
   * Obtener documento por ID
   */
  async get(id: number): Promise<DocumentoContractual> {
    const response = await api.get<DocumentoContractual>(`${this.baseURL}/${id}/`);
    return response.data;
  }

  /**
   * Crear documento manual
   */
  async create(data: Partial<DocumentoContractual>): Promise<DocumentoContractual> {
    const response = await api.post<DocumentoContractual>(`${this.baseURL}/`, data);
    return response.data;
  }

  /**
   * Actualizar documento
   */
  async update(id: number, data: Partial<DocumentoContractual>): Promise<DocumentoContractual> {
    const response = await api.put<DocumentoContractual>(`${this.baseURL}/${id}/`, data);
    return response.data;
  }

  /**
   * Actualización parcial
   */
  async patch(id: number, data: Partial<DocumentoContractual>): Promise<DocumentoContractual> {
    const response = await api.patch<DocumentoContractual>(`${this.baseURL}/${id}/`, data);
    return response.data;
  }

  /**
   * Eliminar documento
   */
  async delete(id: number): Promise<void> {
    await api.delete(`${this.baseURL}/${id}/`);
  }

  // =========================================================================
  // Acciones Custom
  // =========================================================================

  /**
   * Generar documento desde plantilla
   * POST /api/contratacion/documentos/generar/
   */
  async generar(data: GenerarDocumentoData): Promise<GenerarDocumentoResponse> {
    const response = await api.post<GenerarDocumentoResponse>(
      `${this.baseURL}/generar/`,
      data
    );
    return response.data;
  }

  /**
   * Exportar documento a PDF
   * POST /api/contratacion/documentos/{id}/exportar_pdf/
   *
   * Retorna el archivo binario directamente
   */
  async exportarPDF(id: number, data?: ExportarPDFData): Promise<Blob> {
    const response = await api.post(
      `${this.baseURL}/${id}/exportar_pdf/`,
      data || {},
      {
        responseType: 'blob',
        headers: {
          'Accept': 'application/pdf',
        },
      }
    );
    return response.data;
  }

  /**
   * Exportar documento a Word
   * POST /api/contratacion/documentos/{id}/exportar_word/
   *
   * Retorna el archivo binario directamente
   */
  async exportarWord(id: number, data?: ExportarWordData): Promise<Blob> {
    const response = await api.post(
      `${this.baseURL}/${id}/exportar_word/`,
      data || {},
      {
        responseType: 'blob',
        headers: {
          'Accept': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        },
      }
    );
    return response.data;
  }

  /**
   * Vista previa del documento en HTML
   * GET /api/contratacion/documentos/{id}/preview/
   *
   * Retorna HTML para renderizar en iframe
   */
  async preview(id: number): Promise<string> {
    const response = await api.get<string>(
      `${this.baseURL}/${id}/preview/`,
      {
        headers: {
          'Accept': 'text/html',
        },
      }
    );
    return response.data;
  }

  /**
   * Crear nueva versión del documento
   * POST /api/contratacion/documentos/{id}/nueva_version/
   */
  async nuevaVersion(
    id: number,
    datos?: { contenido_json?: Record<string, unknown> }
  ): Promise<DocumentoContractual> {
    const response = await api.post<DocumentoContractual>(
      `${this.baseURL}/${id}/nueva_version/`,
      datos || {}
    );
    return response.data;
  }

  /**
   * Publicar documento en SEC (futuro)
   * POST /api/contratacion/documentos/{id}/publicar_sec/
   */
  async publicarSEC(id: number): Promise<{
    success: boolean;
    numero_publicacion_sec: string;
    fecha_publicacion_sec: string;
  }> {
    const response = await api.post(
      `${this.baseURL}/${id}/publicar_sec/`
    );
    return response.data;
  }

  // =========================================================================
  // Utilidades
  // =========================================================================

  /**
   * Descargar PDF (helper que maneja la descarga del blob)
   */
  async descargarPDF(
    id: number,
    nombreArchivo?: string,
    watermark?: string
  ): Promise<void> {
    const blob = await this.exportarPDF(id, { watermark, save_to_storage: true });
    this.downloadBlob(blob, nombreArchivo || `documento-${id}.pdf`);
  }

  /**
   * Descargar Word (helper que maneja la descarga del blob)
   */
  async descargarWord(
    id: number,
    nombreArchivo?: string,
    useContext = false
  ): Promise<void> {
    const blob = await this.exportarWord(id, { use_context: useContext, save_to_storage: true });
    this.downloadBlob(blob, nombreArchivo || `documento-${id}.docx`);
  }

  /**
   * Helper privado para descargar blobs
   */
  private downloadBlob(blob: Blob, filename: string): void {
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  }

  /**
   * Obtener URL del archivo PDF (si existe)
   */
  getURLPDF(documento: DocumentoContractual): string | null {
    if (!documento.ruta_archivo) return null;

    // Construir URL relativa al MEDIA_URL del backend
    const mediaURL = import.meta.env.VITE_API_URL?.replace('/api', '') || '';
    return `${mediaURL}/media/${documento.ruta_archivo}`;
  }

  /**
   * Obtener URL del archivo Word (si existe)
   */
  getURLWord(documento: DocumentoContractual): string | null {
    if (!documento.ruta_archivo_word) return null;

    const mediaURL = import.meta.env.VITE_API_URL?.replace('/api', '') || '';
    return `${mediaURL}/media/${documento.ruta_archivo_word}`;
  }

  /**
   * Obtener todas las versiones de un documento
   */
  async getVersiones(documentoOriginalId: number): Promise<DocumentoContractual[]> {
    const response = await this.list({
      // Buscar por documento_original o el mismo documento
      // El backend debería soportar este filtro
    });

    // Filtrar localmente las versiones relacionadas
    return response.results.filter(
      doc => doc.documento_original === documentoOriginalId || doc.id === documentoOriginalId
    ).sort((a, b) => b.version - a.version);
  }

  /**
   * Cambiar estado del documento
   */
  async cambiarEstado(
    id: number,
    estado: string,
    observaciones?: string
  ): Promise<DocumentoContractual> {
    return this.patch(id, { estado: estado as EstadoDocumentoType, observaciones });
  }
}

// Exportar instancia singleton
export const documentoService = new DocumentoService();

// Exportar clase para casos especiales
export default DocumentoService;
