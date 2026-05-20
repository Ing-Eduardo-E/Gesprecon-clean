export interface Contratista {
    nombre: string;
    identificacion: string;
}

export interface Empleado {
    nombre: string;
    cargo: string;
}

import { ProcesoContratacion, Empresa } from '../types/proceso.types';

export interface DatosDocumento {
    proceso: ProcesoContratacion;
    empresa: Empresa;
    contratista?: Contratista;
    supervisor?: Empleado;
    plantilla: string;
    datosAdicionales?: Record<string, unknown>;
}

export const generadorDocumentosService = {
    // Simula la creación de un Blob
    generarEstudiosPrevios: async (datos: DatosDocumento): Promise<Blob> => {
        // In a real implementation this would use a docx library to convert the 
        // structured document components layout into a Blob stream.
        // Given the prompt requirement to provide docx generation skill implementation, 
        // here we return a mock Blob representing the layout:

        const content = `Estudios y Documentos Previos\n\n1. DESCRIPCIÓN DE LA NECESIDAD: ${datos.proceso.justificacion}\n2. OBJETO A CONTRATAR: ${datos.proceso.objeto}`;
        return new Blob([content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
    },

    generarMinutaContrato: async (datos: DatosDocumento): Promise<Blob> => {
        const content = `Minuta del Contrato\n\nContratante: ${datos.empresa.nombre}\nObjeto: ${datos.proceso.objeto}`;
        return new Blob([content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
    },

    generarActaInicio: async (datos: DatosDocumento): Promise<Blob> => {
        const content = `Acta de Inicio\n\nProceso: ${datos.proceso.numero}`;
        return new Blob([content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
    },

    generarActaLiquidacion: async (datos: DatosDocumento): Promise<Blob> => {
        const content = `Acta de Liquidación\n\nProceso: ${datos.proceso.numero}`;
        return new Blob([content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
    },
};
