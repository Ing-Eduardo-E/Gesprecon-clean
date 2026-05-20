export interface ReporteSiaObserva {
    entidad: {
        nit: string;
        nombre: string;
        departamento: string;
        municipio: string;
    };
    periodoReporte: PeriodoReporteParams;
    contratos: ContratoSiaObserva[];
}

export interface ContratoSiaObserva {
    numeroContrato: string;
    anioContrato: number;
    tipoContrato: string;
    modalidadSeleccion: string;
    objeto: string;
    valorInicial: number;
    valorFinal: number;
    valorAdiciones: number;
    fechaSuscripcion: string;
    fechaInicio: string;
    fechaTerminacion: string;
    plazoEjecucionDias: number;
    estadoContrato: string;
    contratista: {
        tipoDocumento: string;
        numeroDocumento: string;
        nombre: string;
        tipoPersona: 'NATURAL' | 'JURIDICA';
    };
    cdpNumero: string;
    rpNumero: string;
    supervisor: {
        nombre: string;
        cargo: string;
    };
}

export interface PeriodoReporteParams {
    anio: number;
    trimestre: number;
}
