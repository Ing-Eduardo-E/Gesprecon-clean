/**
 * Tipos para la consulta de contratos del SECOP II
 * Datos del repositorio abierto: datos.gov.co/resource/jbjy-vk9h
 */

/** Un contrato normalizado tal como lo retorna el proxy backend */
export interface ContratoSecop {
    nombreEntidad: string;
    nitEntidad: string;
    departamento: string;
    ciudad: string;
    procesoDeCompra: string;
    idContrato: string;
    referenciaContrato: string;
    estadoContrato: string;
    tipoContrato: string;
    modalidadContratacion: string;
    justificacionModalidad: string;
    fechaDeFirma: string;
    fechaInicio: string;
    fechaFin: string;
    proveedorAdjudicado: string;
    documentoProveedor: string;
    tipoDocProveedor: string;
    valorContrato: string;
    objetoContrato: string;
    duracionContrato: string;
    ordenadorGasto: string;
    supervisor: string;
    urlProceso: string;
}

/** Respuesta paginada del endpoint proxy */
export interface SecopConsultaResponse {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    results: ContratoSecop[];
}

/** Parámetros de búsqueda */
export interface SecopConsultaParams {
    q?: string;
    departamento?: string;
    entidad?: string;
    anio?: string;
    page?: number;
    page_size?: number;
}

/** 
 * Datos que se pre-llenan en el asistente al seleccionar un contrato de SECOP.
 * Mapea ContratoSecop → estructura interna del proceso de contratación.
 */
export interface DatosPrellenadosDesdeSecop {
    objetoContrato: string;
    valorEstimado: number;
    proveedor: string;
    documentoProveedor: string;
    tipoDocProveedor: string;
    duracionDias: number;
    supervisor: string;
    ordenadorGasto: string;
    referenciaProceso: string;
    urlSecop: string;
    entidad: string;
    departamento: string;
    fechaFirmaOriginal: string;
}

/** Extrae los datos prellenables de un contrato SECOP */
export function mapearContratoSecopAPrellenado(
    contrato: ContratoSecop
): DatosPrellenadosDesdeSecop {
    // Intentar parsear duración como días
    let duracionDias = 0;
    const durStr = contrato.duracionContrato ?? '';
    const matchDias = durStr.match(/(\d+)\s*D\w*/i);
    const matchMeses = durStr.match(/(\d+)\s*M\w*/i);
    if (matchDias) {
        duracionDias = parseInt(matchDias[1], 10);
    } else if (matchMeses) {
        duracionDias = parseInt(matchMeses[1], 10) * 30;
    }

    return {
        objetoContrato: contrato.objetoContrato,
        valorEstimado: parseFloat(contrato.valorContrato) || 0,
        proveedor: contrato.proveedorAdjudicado,
        documentoProveedor: contrato.documentoProveedor,
        tipoDocProveedor: contrato.tipoDocProveedor,
        duracionDias,
        supervisor: contrato.supervisor,
        ordenadorGasto: contrato.ordenadorGasto,
        referenciaProceso: contrato.referenciaContrato,
        urlSecop: contrato.urlProceso,
        entidad: contrato.nombreEntidad,
        departamento: contrato.departamento,
        fechaFirmaOriginal: contrato.fechaDeFirma,
    };
}
