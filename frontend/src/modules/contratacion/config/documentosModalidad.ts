import { ModalidadContratacion, EtapaProceso, TipoDocumento, ReferenciaLegal } from '../types/proceso.types';

export interface ConfigDocumentoModalidad {
    modalidad: ModalidadContratacion;
    etapa: EtapaProceso;
    documentos: {
        tipo: TipoDocumento;
        nombre: string;
        obligatorio: boolean;
        plantilla: string | null;
        normativa: ReferenciaLegal[];
        orden: number;
    }[];
}

export const DOCUMENTOS_POR_MODALIDAD: ConfigDocumentoModalidad[] = [
    // CONTRATACIÓN DIRECTA - PRESTACIÓN DE SERVICIOS
    {
        modalidad: 'CONTRATACION_DIRECTA',
        etapa: 'PRECONTRACTUAL',
        documentos: [
            {
                tipo: 'SOLICITUD_CONTRATACION',
                nombre: 'Solicitud de Contratación',
                obligatorio: true,
                plantilla: 'solicitud-contratacion.docx',
                normativa: [
                    { norma: 'Manual de Contratación', articulo: 'Capítulo III', descripcion: 'Del inicio del proceso contractual', vigente: true }
                ],
                orden: 1
            },
            {
                tipo: 'ESTUDIOS_PREVIOS',
                nombre: 'Estudios y Documentos Previos',
                obligatorio: true,
                plantilla: 'estudios-previos-cd.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.1.2.1.1', descripcion: 'Estudios y documentos previos', vigente: true },
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 25 Num. 12', descripcion: 'Principio de economía - estudios previos', vigente: true }
                ],
                orden: 2
            },
            {
                tipo: 'CERTIFICADO_INEXISTENCIA',
                nombre: 'Certificado de Inexistencia de Personal',
                obligatorio: true,
                plantilla: 'certificado-inexistencia.docx',
                normativa: [
                    { norma: 'Decreto 1068 de 2015', articulo: 'Art. 2.8.4.4.5', descripcion: 'Requisitos contratos de prestación de servicios', vigente: true },
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 83', descripcion: 'Supervisión e interventoría contractual', vigente: true }
                ],
                orden: 3
            },
            {
                tipo: 'ANALISIS_SECTOR',
                nombre: 'Análisis del Sector',
                obligatorio: true,
                plantilla: 'analisis-sector.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.1.1.6.1', descripcion: 'Deber de análisis de las Entidades Estatales', vigente: true }
                ],
                orden: 4
            },
            {
                tipo: 'MATRIZ_RIESGOS',
                nombre: 'Matriz de Riesgos',
                obligatorio: true,
                plantilla: 'matriz-riesgos.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.1.1.6.3', descripcion: 'Riesgos en la contratación', vigente: true },
                    { norma: 'Ley 1150 de 2007', articulo: 'Art. 4', descripcion: 'De la distribución de riesgos', vigente: true }
                ],
                orden: 5
            },
            {
                tipo: 'CDP',
                nombre: 'Certificado de Disponibilidad Presupuestal',
                obligatorio: true,
                plantilla: null, // Viene del módulo presupuestal
                normativa: [
                    { norma: 'Decreto 111 de 1996', articulo: 'Art. 71', descripcion: 'Estatuto Orgánico de Presupuesto', vigente: true }
                ],
                orden: 6
            },
            {
                tipo: 'IDONEIDAD_CONTRATISTA',
                nombre: 'Verificación de Idoneidad del Contratista',
                obligatorio: true,
                plantilla: 'verificacion-idoneidad.docx',
                normativa: [
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 32 Num. 3', descripcion: 'Contrato de prestación de servicios', vigente: true }
                ],
                orden: 7
            }
        ]
    },
    {
        modalidad: 'CONTRATACION_DIRECTA',
        etapa: 'CONTRACTUAL',
        documentos: [
            {
                tipo: 'MINUTA_CONTRATO',
                nombre: 'Minuta del Contrato',
                obligatorio: true,
                plantilla: 'minuta-contrato-psp.docx',
                normativa: [
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 39', descripcion: 'De la forma del contrato estatal', vigente: true },
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 41', descripcion: 'Del perfeccionamiento del contrato', vigente: true }
                ],
                orden: 1
            },
            {
                tipo: 'REGISTRO_PRESUPUESTAL',
                nombre: 'Registro Presupuestal (RP)',
                obligatorio: true,
                plantilla: null, // Viene del módulo presupuestal
                normativa: [
                    { norma: 'Decreto 111 de 1996', articulo: 'Art. 71', descripcion: 'Estatuto Orgánico de Presupuesto', vigente: true }
                ],
                orden: 2
            },
            {
                tipo: 'APROBACION_POLIZAS',
                nombre: 'Acto de Aprobación de Pólizas',
                obligatorio: true,
                plantilla: 'aprobacion-polizas.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.3.1.1', descripcion: 'Clases de garantías', vigente: true },
                    { norma: 'Ley 1150 de 2007', articulo: 'Art. 7', descripcion: 'De las garantías en la contratación', vigente: true }
                ],
                orden: 3
            },
            {
                tipo: 'DESIGNACION_SUPERVISOR',
                nombre: 'Acta de Designación de Supervisor',
                obligatorio: true,
                plantilla: 'designacion-supervisor.docx',
                normativa: [
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 83', descripcion: 'Supervisión e interventoría contractual', vigente: true },
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 84', descripcion: 'Facultades y deberes de supervisores', vigente: true }
                ],
                orden: 4
            },
            {
                tipo: 'AFILIACION_ARL',
                nombre: 'Constancia Afiliación ARL',
                obligatorio: true,
                plantilla: null, // Documento externo
                normativa: [
                    { norma: 'Decreto 723 de 2013', articulo: 'Art. 1', descripcion: 'Afiliación al Sistema de Riesgos Laborales', vigente: true }
                ],
                orden: 5
            },
            {
                tipo: 'ACTA_INICIO',
                nombre: 'Acta de Inicio',
                obligatorio: true,
                plantilla: 'acta-inicio.docx',
                normativa: [
                    { norma: 'Manual de Contratación', articulo: 'Capítulo IV', descripcion: 'De la ejecución contractual', vigente: true }
                ],
                orden: 6
            },
            {
                tipo: 'INFORME_SUPERVISION_MENSUAL',
                nombre: 'Informe de Supervisión Mensual',
                obligatorio: true,
                plantilla: 'informe-supervision.docx',
                normativa: [
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 84', descripcion: 'Facultades y deberes de supervisores', vigente: true }
                ],
                orden: 7
            },
            {
                tipo: 'CERTIFICACION_CUMPLIMIENTO',
                nombre: 'Certificación de Cumplimiento',
                obligatorio: true,
                plantilla: 'certificacion-cumplimiento.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.3.2.8', descripcion: 'Requisitos para el pago', vigente: true }
                ],
                orden: 8
            }
        ]
    },
    {
        modalidad: 'CONTRATACION_DIRECTA',
        etapa: 'POSTCONTRACTUAL',
        documentos: [
            {
                tipo: 'INFORME_FINAL_CONTRATISTA',
                nombre: 'Informe Final del Contratista',
                obligatorio: true,
                plantilla: 'informe-final-contratista.docx',
                normativa: [
                    { norma: 'Manual de Contratación', articulo: 'Capítulo V', descripcion: 'De la liquidación del contrato', vigente: true }
                ],
                orden: 1
            },
            {
                tipo: 'INFORME_FINAL_SUPERVISION',
                nombre: 'Informe Final de Supervisión',
                obligatorio: true,
                plantilla: 'informe-final-supervision.docx',
                normativa: [
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 84', descripcion: 'Facultades y deberes de supervisores', vigente: true }
                ],
                orden: 2
            },
            {
                tipo: 'ACTA_LIQUIDACION',
                nombre: 'Acta de Liquidación Bilateral',
                obligatorio: true,
                plantilla: 'acta-liquidacion.docx',
                normativa: [
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 60', descripcion: 'De la ocurrencia y contenido de la liquidación', vigente: true },
                    { norma: 'Ley 80 de 1993', articulo: 'Art. 61', descripcion: 'De la liquidación unilateral', vigente: true },
                    { norma: 'Ley 1150 de 2007', articulo: 'Art. 11', descripcion: 'Del plazo para la liquidación', vigente: true }
                ],
                orden: 3
            }
        ]
    },

    // MÍNIMA CUANTÍA
    {
        modalidad: 'MINIMA_CUANTIA',
        etapa: 'PRECONTRACTUAL',
        documentos: [
            {
                tipo: 'ESTUDIOS_PREVIOS',
                nombre: 'Estudios Previos Simplificados',
                obligatorio: true,
                plantilla: 'estudios-previos-mc.docx',
                normativa: [
                    { norma: 'Ley 1474 de 2011', articulo: 'Art. 94', descripcion: 'Proceso de mínima cuantía', vigente: true },
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.1.5.1', descripcion: 'Procedimiento para mínima cuantía', vigente: true }
                ],
                orden: 1
            },
            {
                tipo: 'CDP',
                nombre: 'Certificado de Disponibilidad Presupuestal',
                obligatorio: true,
                plantilla: null,
                normativa: [
                    { norma: 'Decreto 111 de 1996', articulo: 'Art. 71', descripcion: 'Estatuto Orgánico de Presupuesto', vigente: true }
                ],
                orden: 2
            },
            {
                tipo: 'INVITACION_PUBLICA',
                nombre: 'Invitación Pública',
                obligatorio: true,
                plantilla: 'invitacion-publica-mc.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.1.5.1', descripcion: 'Publicación en SECOP', vigente: true }
                ],
                orden: 3
            },
            {
                tipo: 'CUADRO_COMPARATIVO',
                nombre: 'Cuadro Comparativo de Ofertas',
                obligatorio: true,
                plantilla: 'cuadro-comparativo.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.1.5.2', descripcion: 'Evaluación de ofertas', vigente: true }
                ],
                orden: 4
            },
            {
                tipo: 'ACEPTACION_OFERTA',
                nombre: 'Comunicación de Aceptación de Oferta',
                obligatorio: true,
                plantilla: 'aceptacion-oferta-mc.docx',
                normativa: [
                    { norma: 'Decreto 1082 de 2015', articulo: 'Art. 2.2.1.2.1.5.2', descripcion: 'Aceptación de la oferta', vigente: true }
                ],
                orden: 5
            }
        ]
    }
];
