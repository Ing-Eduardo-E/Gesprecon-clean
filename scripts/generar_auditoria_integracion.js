const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, LevelFormat,
  TableOfContents, HeadingLevel, BorderStyle, WidthType, ShadingType,
  PageNumber, PageBreak
} = require('docx');
const fs = require('fs');

// ─── Constantes ──────────────────────────────────────────────────
const PAGE_WIDTH = 12240;
const MARGIN = 1440;
const CONTENT_W = PAGE_WIDTH - 2 * MARGIN; // 9360
const FONT = 'Arial';
const COLOR_HEADER = '1B3A5C';
const COLOR_OK = '27AE60';
const COLOR_WARN = 'E67E22';
const COLOR_FAIL = 'E74C3C';
const COLOR_HEADER_BG = 'D5E8F0';
const COLOR_ALT_ROW = 'F2F7FB';

const border = { style: BorderStyle.SINGLE, size: 1, color: 'CCCCCC' };
const borders = { top: border, bottom: border, left: border, right: border };
const cellMargins = { top: 60, bottom: 60, left: 100, right: 100 };

// ─── Helpers ─────────────────────────────────────────────────────
function heading(text, level = HeadingLevel.HEADING_1) {
  return new Paragraph({ heading: level, children: [new TextRun({ text, font: FONT })] });
}

function p(text, opts = {}) {
  return new Paragraph({
    spacing: { after: 120 },
    ...opts.paragraphOpts,
    children: [new TextRun({ text, font: FONT, size: 22, ...opts })]
  });
}

function bold(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: 22, bold: true, ...opts });
}

function normal(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: 22, ...opts });
}

function statusIcon(status) {
  if (status === 'ok') return new TextRun({ text: 'IMPLEMENTADO', font: FONT, size: 20, bold: true, color: COLOR_OK });
  if (status === 'partial') return new TextRun({ text: 'PARCIAL', font: FONT, size: 20, bold: true, color: COLOR_WARN });
  return new TextRun({ text: 'NO EXISTE', font: FONT, size: 20, bold: true, color: COLOR_FAIL });
}

function headerCell(text, width) {
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA },
    shading: { fill: COLOR_HEADER_BG, type: ShadingType.CLEAR },
    margins: cellMargins,
    verticalAlign: 'center',
    children: [new Paragraph({ children: [bold(text, { size: 20 })] })]
  });
}

function cell(children, width, shade = false) {
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA },
    margins: cellMargins,
    ...(shade ? { shading: { fill: COLOR_ALT_ROW, type: ShadingType.CLEAR } } : {}),
    children: Array.isArray(children) ? children : [new Paragraph({ children: [children] })]
  });
}

function simpleTable(headers, rows, colWidths) {
  const totalW = colWidths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: totalW, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [
      new TableRow({ children: headers.map((h, i) => headerCell(h, colWidths[i])) }),
      ...rows.map((row, ri) => new TableRow({
        children: row.map((c, ci) => {
          if (typeof c === 'string') {
            return cell([new Paragraph({ children: [normal(c, { size: 20 })] })], colWidths[ci], ri % 2 === 1);
          }
          return cell([new Paragraph({ children: [c] })], colWidths[ci], ri % 2 === 1);
        })
      }))
    ]
  });
}

function bulletList(items, ref = 'bullets') {
  return items.map(t => new Paragraph({
    numbering: { reference: ref, level: 0 },
    spacing: { after: 60 },
    children: [normal(t, { size: 20 })]
  }));
}

function spacer() { return new Paragraph({ spacing: { after: 200 }, children: [] }); }

// ─── Documento ───────────────────────────────────────────────────
const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 36, bold: true, font: FONT, color: COLOR_HEADER },
        paragraph: { spacing: { before: 360, after: 240 }, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 30, bold: true, font: FONT, color: COLOR_HEADER },
        paragraph: { spacing: { before: 280, after: 180 }, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 26, bold: true, font: FONT, color: '2C5F8A' },
        paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
    ]
  },
  numbering: {
    config: [
      { reference: 'bullets',
        levels: [{ level: 0, format: LevelFormat.BULLET, text: '\u2022', alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: 'numbers',
        levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ]
  },
  sections: [
    // ═══════════ PORTADA ═══════════
    {
      properties: {
        page: { size: { width: PAGE_WIDTH, height: 15840 }, margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN } }
      },
      children: [
        spacer(), spacer(), spacer(), spacer(), spacer(),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [
          new TextRun({ text: 'GESPRECON', font: FONT, size: 56, bold: true, color: COLOR_HEADER })
        ] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [
          new TextRun({ text: 'Gestión Presupuestal y Contable', font: FONT, size: 28, color: '555555' })
        ] }),
        spacer(),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [
          new TextRun({ text: 'AUDITORÍA DE INTEGRACIÓN', font: FONT, size: 44, bold: true, color: COLOR_HEADER })
        ] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [
          new TextRun({ text: 'MÓDULOS DEL SISTEMA vs. MÓDULO CONTABLE', font: FONT, size: 30, color: '333333' })
        ] }),
        spacer(), spacer(),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [
          normal(`Fecha: ${new Date().toLocaleDateString('es-CO', { year: 'numeric', month: 'long', day: 'numeric' })}`, { size: 24 })
        ] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [
          normal('Versión 1.0 — Documento generado automáticamente', { size: 20, color: '888888' })
        ] }),
      ]
    },
    // ═══════════ TOC + CONTENIDO ═══════════
    {
      properties: {
        page: { size: { width: PAGE_WIDTH, height: 15840 }, margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN } }
      },
      headers: {
        default: new Header({ children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          children: [normal('GESPRECON — Auditoría de Integración Contable', { size: 16, color: '999999' })]
        })] })
      },
      footers: {
        default: new Footer({ children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [normal('Página ', { size: 16 }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16 })]
        })] })
      },
      children: [
        heading('Tabla de Contenidos'),
        new TableOfContents('Tabla de Contenidos', { hyperlink: true, headingStyleRange: '1-3' }),
        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 1. RESUMEN EJECUTIVO ═══════════
        heading('1. Resumen Ejecutivo'),
        p('Este documento presenta una auditoría exhaustiva del estado de integración de todos los módulos del sistema GESPRECON con el módulo de Contabilidad. La revisión se realizó módulo por módulo, identificando las integraciones existentes, las parcialmente implementadas y las completamente faltantes.'),
        spacer(),
        heading('1.1 Estadísticas Generales', HeadingLevel.HEADING_2),
        simpleTable(
          ['Indicador', 'Valor'],
          [
            ['Total de módulos analizados', '7 (Presupuestal, Nómina, Contratación, Comercial, Beneficiarios, Centros de Costos, Deudores)'],
            ['Integraciones implementadas', '14 flujos contables activos'],
            ['Integraciones parciales', '6 flujos con gaps'],
            ['Integraciones faltantes', '18 flujos sin implementar'],
            ['Completitud global estimada', '55% - 60%'],
            ['Brechas críticas (P0)', '8'],
            ['Brechas altas (P1)', '10'],
            ['Brechas medias (P2)', '12'],
          ],
          [5000, 4360]
        ),
        spacer(),
        heading('1.2 Motor Contable — Capacidades Actuales', HeadingLevel.HEADING_2),
        p('El motor contable (MotorContabilidad) es el servicio central que genera comprobantes y asientos contables automáticos. Actualmente soporta 5 métodos de generación:'),
        simpleTable(
          ['Método', 'Disparador', 'Tipo Comprobante', 'Estado'],
          [
            ['generar_asiento_presupuestal()', statusIcon('ok'), normal('OP — Causación'), statusIcon('ok')],
            ['generar_asiento_pago()', statusIcon('ok'), normal('CE — Egreso'), statusIcon('ok')],
            ['generar_asiento_ingreso_reconocido()', statusIcon('ok'), normal('CR — Reconocimiento'), statusIcon('ok')],
            ['generar_asiento_recaudo()', statusIcon('ok'), normal('CI — Ingreso Banco'), statusIcon('ok')],
            ['generar_asiento_nomina()', statusIcon('partial'), normal('NO — Nómina'), statusIcon('partial')],
            ['generar_asiento_factura_comercial()', statusIcon('fail'), normal('IF — Facturación'), statusIcon('fail')],
            ['generar_asiento_recaudo_comercial()', statusIcon('fail'), normal('RC — Recaudo Com.'), statusIcon('fail')],
            ['generar_asiento_anulacion_op()', statusIcon('fail'), normal('Reversión OP'), statusIcon('fail')],
            ['generar_asiento_anulacion_pago()', statusIcon('fail'), normal('Reversión PP'), statusIcon('fail')],
          ],
          [2800, 2200, 2200, 2160]
        ),
        spacer(),
        heading('1.3 Checklist de Características del Módulo Contable', HeadingLevel.HEADING_2),
        simpleTable(
          ['Característica', 'Estado', 'Observación'],
          [
            ['Motor contable (generación automática)', statusIcon('ok'), normal('5 métodos activos vía Django signals')],
            ['Parametrización contable', statusIcon('ok'), normal('ConfiguracionContable + configuracion_helper.py')],
            ['Interfaz contable (signals)', statusIcon('ok'), normal('post_save en OP, PP, Ingresos, Nómina')],
            ['Libro Diario', statusIcon('ok'), normal('LibroDiario model + ViewSet')],
            ['Libro Mayor', statusIcon('ok'), normal('LibroMayor model + actualizar endpoint')],
            ['Balance de Comprobación', statusIcon('ok'), normal('balance_comprobacion_service.py')],
            ['Estados Financieros (ESF, ERI, ECPN, EFE)', statusIcon('ok'), normal('4 estados con comparativo')],
            ['Cierre Anual', statusIcon('ok'), normal('cierre_anual_service.py — GOB y EICE')],
            ['Apertura Contable', statusIcon('ok'), normal('contabilidad_inicial_service.py')],
            ['Conciliación Bancaria', statusIcon('ok'), normal('LibroAuxiliarBancos + pendientes_conciliacion')],
            ['Depreciación Automática', statusIcon('ok'), normal('ActivoFijo + DepreciacionMensual trimestral')],
            ['Notas a Estados Financieros', statusIcon('ok'), normal('NotaEstadosFinancieros model + ViewSet')],
            ['Centros de Costo en asientos', statusIcon('partial'), normal('FK existe pero motor no la usa')],
            ['Terceros (Beneficiarios) en asientos', statusIcon('ok'), normal('FK a Beneficiario usada en motor')],
            ['Ajustes por inflación/TC', statusIcon('fail'), normal('No existe modelo ni servicio')],
            ['Exportación CHIP/SIA/SUI/XBRL', statusIcon('ok'), normal('15+ endpoints de exportación')],
          ],
          [3200, 1800, 4360]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 2. PRESUPUESTAL ═══════════
        heading('2. Módulo Presupuestal ↔ Contabilidad'),
        p('El módulo presupuestal implementa el ciclo CDP → RP → OP → PP según el Decreto 111/1996. Es el módulo con la integración contable más madura.'),

        heading('2.1 Integraciones Implementadas', HeadingLevel.HEADING_2),
        heading('2.1.1 OP → Comprobante de Causación', HeadingLevel.HEADING_3),
        p('Cuando una Obligación Presupuestal (OP) cambia a estado CAUSADA, el signal post_save dispara MotorContabilidad.generar_asiento_presupuestal(). Genera un ComprobanteContable tipo OP con:'),
        ...bulletList([
          'DÉBITO: contabilidad_2 del Rubro (Gasto clase 5/6) = valor OP',
          'CRÉDITO: contabilidad_1 del Rubro (Pasivo clase 2) = valor OP',
          'Trazabilidad: referencia_modulo="PRESUPUESTO_OP", referencia_id=op.id',
        ]),
        spacer(),
        heading('2.1.2 PP → Comprobante de Egreso', HeadingLevel.HEADING_3),
        p('Cuando un Pago Presupuestal (PP) cambia a estado PAGADO, genera un Comprobante de Egreso (tipo CE) con:'),
        ...bulletList([
          'DÉBITO: contabilidad_1 del Rubro (Pasivo clase 2) = valor PP bruto',
          'CRÉDITOS: Cuentas de retención por cada descuento (ICA, renta, IVA, estampillas)',
          'CRÉDITO: Cuenta banco defecto (111005 EICE) = neto a pagar',
          'Soporta retenciones tributarias y estampillas desde ConfigRetencionTributaria y ConfigEstampilla',
        ]),
        spacer(),
        heading('2.1.3 Ingresos Presupuestales', HeadingLevel.HEADING_3),
        p('Dos flujos activos para ingresos:'),
        ...bulletList([
          'IngresoReconocido (RECONOCIDO) → Comprobante CR: DB CxC clase 1.3, CR Ingresos clase 4',
          'IngresoRecaudado (RECAUDADO) → Comprobante CI: DB Banco clase 1.1, CR CxC clase 1.3',
        ]),
        spacer(),
        heading('2.2 Brechas Identificadas', HeadingLevel.HEADING_2),
        simpleTable(
          ['#', 'Brecha', 'Impacto', 'Prioridad'],
          [
            ['P-1', normal('Anulación de OP NO genera comprobante de reversión'), normal('OP anulada permanece registrada contablemente — balance desequilibrado'), statusIcon('fail')],
            ['P-2', normal('Anulación de PP NO genera comprobante de reversión'), normal('Comprobante de egreso "fantasma" en libros — auditoría rechaza'), statusIcon('fail')],
            ['P-3', normal('Signals de presupuestal deshabilitados en apps.py'), normal('Línea 18 de presupuestal/apps.py tiene signals comentados'), statusIcon('partial')],
            ['P-4', normal('RP expedido no genera nota memorándum contable'), normal('Sin trazabilidad de compromisos para auditoría NICSP'), statusIcon('partial')],
            ['P-5', normal('contabilidad_1 y contabilidad_2 son strings, no FK'), normal('Sin integridad referencial entre rubros y plan de cuentas'), statusIcon('partial')],
            ['P-6', normal('Sin UI de impacto contable en documentos presupuestales'), normal('No hay enlace OP → Comprobante en frontend'), statusIcon('fail')],
            ['P-7', normal('Sin dashboard de reconciliación presupuestal-contable'), normal('Imposible validar en tiempo real la congruencia'), statusIcon('fail')],
          ],
          [500, 3200, 3500, 2160]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 3. NÓMINA ═══════════
        heading('3. Módulo Nómina ↔ Contabilidad'),
        p('El módulo de nómina (160+ modelos) tiene una integración funcional compleja que incluye presupuestal y contabilidad, pero con gaps significativos en automatización.'),

        heading('3.1 Integraciones Implementadas', HeadingLevel.HEADING_2),
        simpleTable(
          ['Integración', 'Mecanismo', 'Estado'],
          [
            ['Comprobante de Egreso de Nómina', normal('ComprobanteEgresoNomina vía _generar_comprobantes_inmutables()'), statusIcon('ok')],
            ['Comprobante Pago PILA', normal('GeneradorComprobantePILA con DetalleEmpleadoPILA'), statusIcon('ok')],
            ['Asiento de Causación de Nómina', normal('MotorContabilidad.generar_asiento_nomina() — MANUAL'), statusIcon('partial')],
            ['ConfiguracionContable (mapping cuentas)', normal('cuenta_gasto_salarios, cuenta_pasivo_salud, etc.'), statusIcon('ok')],
            ['Flujo Presupuestal Nómina (CDP→RP→OP→PP)', normal('orquestar_post_aprobacion() en nomina_views.py'), statusIcon('ok')],
          ],
          [3200, 4200, 1960]
        ),
        spacer(),

        heading('3.2 Brechas Identificadas', HeadingLevel.HEADING_2),
        simpleTable(
          ['#', 'Brecha', 'Detalle', 'Prioridad'],
          [
            ['N-1', normal('Causación contable NO es automática'), normal('Requiere POST manual a /contabilizar/. Debería dispararse con signal al aprobar periodo'), statusIcon('fail')],
            ['N-2', normal('Provisiones mensuales NO se contabilizan'), normal('NominaEmpleado tiene provision_cesantias, provision_prima, etc. pero NO generan asientos'), statusIcon('fail')],
            ['N-3', normal('Aportes patronales sin comprobante de egreso'), normal('aporte_salud_patronal, aporte_pension_patronal, ARL, parafiscales calculados pero NO contabilizados'), statusIcon('fail')],
            ['N-4', normal('Reversión de retroactivos no anula asientos'), normal('retroactivos_use_cases.py anula CE pero NO ComprobanteContable ni AsientoContable'), statusIcon('fail')],
            ['N-5', normal('PuntoIntegracionContable es placeholder'), normal('Modelo existe con TODO: "Integrar con módulo contable Q3 2026" — tabla vacía'), statusIcon('partial')],
            ['N-6', normal('ConfiguracionContable tiene campos de provisión sin uso'), normal('cuenta_provision_cesantias, cuenta_provision_intereses, etc. definidos pero nunca usados'), statusIcon('partial')],
          ],
          [500, 2800, 3900, 2160]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 4. CONTRATACIÓN ═══════════
        heading('4. Módulo Contratación ↔ Contabilidad'),
        p('El módulo de contratación implementa la Ley 80/1993. Tiene integración fuerte con presupuestal (RP → Contrato) pero CERO integración directa con contabilidad.'),

        heading('4.1 Integración con Presupuestal (Implementada)', HeadingLevel.HEADING_2),
        ...bulletList([
          'ContratoModel tiene FK directa a RegistroPresupuestal (RP)',
          'Use case completo para crear contratos desde RP',
          'Pre-población automática de datos del RP al contrato',
          'Generación de 27+ documentos con Jinja2 + pdfkit/weasyprint',
        ]),
        spacer(),

        heading('4.2 Integración con Contabilidad (NO existe)', HeadingLevel.HEADING_2),
        simpleTable(
          ['Modelo', 'Asientos', 'FK Contable', 'Signals', 'Use Case'],
          [
            ['ContratoModel', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail')],
            ['GarantiaModel', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail')],
            ['LiquidacionModel', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail')],
            ['ModificacionModel', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail')],
          ],
          [2200, 1800, 1800, 1760, 1800]
        ),
        spacer(),

        heading('4.3 Brechas Identificadas', HeadingLevel.HEADING_2),
        simpleTable(
          ['#', 'Brecha', 'Normativa', 'Prioridad'],
          [
            ['C-1', normal('Registro de contrato NO genera comprobante'), normal('Debería crear comprobante de registro contractual'), statusIcon('fail')],
            ['C-2', normal('Garantías/pólizas NO registran pasivo contingente'), normal('NICSP requiere reconocimiento de responsabilidades contingentes'), statusIcon('fail')],
            ['C-3', normal('Anticipos NO generan asiento de activo'), normal('Anticipo = activo a favor de la entidad → debe registrarse'), statusIcon('fail')],
            ['C-4', normal('Liquidación de contrato NO genera cierre contable'), normal('Reversión de contingencias + cierre de saldos'), statusIcon('fail')],
            ['C-5', normal('Actas de avance NO generan devengación parcial'), normal('Avances de obra = reconocimiento progresivo'), statusIcon('partial')],
            ['C-6', normal('Adiciones/modificaciones NO actualizan registros contables'), normal('Ampliación presupuestal + OPs/PPs adicionales'), statusIcon('partial')],
          ],
          [500, 3000, 3700, 2160]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 5. COMERCIAL ═══════════
        heading('5. Módulo Comercial ↔ Contabilidad'),
        p('El módulo comercial maneja facturación de servicios públicos (acueducto, alcantarillado, aseo). Actualmente no tiene NINGUNA integración contable implementada. Las 3 páginas frontend usan datos mock.'),

        heading('5.1 Estado Actual', HeadingLevel.HEADING_2),
        simpleTable(
          ['Servicio', 'Función', 'Llama a Contabilidad'],
          [
            ['tariff_calculator.py', normal('Cálculo tarifas CRA'), statusIcon('fail')],
            ['preliquidacion_service.py', normal('Generación preliquidaciones'), statusIcon('fail')],
            ['liquidacion_service.py', normal('Conversión a facturas'), statusIcon('fail')],
            ['AplicacionPagosService', normal('Distribución FIFO de pagos'), statusIcon('fail')],
            ['CarteraService', normal('Análisis de deuda vencida'), statusIcon('fail')],
          ],
          [3000, 4000, 2360]
        ),
        spacer(),

        heading('5.2 Brechas Identificadas', HeadingLevel.HEADING_2),
        simpleTable(
          ['#', 'Brecha', 'Impacto', 'Prioridad'],
          [
            ['CM-1', normal('Facturación NO genera comprobante de ingreso'), normal('DB CxC clase 1.3 + CR Ingresos clase 4 — totalmente faltante'), statusIcon('fail')],
            ['CM-2', normal('Recaudo NO genera comprobante de recaudo'), normal('DB Banco clase 1.1 + CR CxC clase 1.3 — totalmente faltante'), statusIcon('fail')],
            ['CM-3', normal('ConceptoFacturacion NO tiene cuenta_contable'), normal('Falta FK a CatalogoContable para mapear conceptos a cuentas'), statusIcon('fail')],
            ['CM-4', normal('Factura NO tiene FK a CuentaPorCobrar'), normal('No hay vinculación con auxiliar de CxC'), statusIcon('fail')],
            ['CM-5', normal('Cartera vencida NO genera deterioro contable'), normal('NICSP requiere reconocimiento de deterioro por incobrabilidad'), statusIcon('fail')],
            ['CM-6', normal('Frontend comercial usa datos mock'), normal('3 páginas sin hooks ni llamadas API reales'), statusIcon('fail')],
          ],
          [600, 3000, 3600, 2160]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 6. MÓDULOS AUXILIARES ═══════════
        heading('6. Módulos Auxiliares ↔ Contabilidad'),

        heading('6.1 Beneficiarios — Integración 85%', HeadingLevel.HEADING_2),
        p('Es el módulo auxiliar mejor integrado. AsientoContable.tercero, CuentaPorCobrar.cliente y CuentaPorPagar.proveedor tienen FK a Beneficiario. El motor contable extrae tercero desde RP.beneficiario.'),
        heading('Gaps menores:', HeadingLevel.HEADING_3),
        ...bulletList([
          'FK tercero es nullable — permite asientos sin identificación de tercero',
          'No hay related_name para queries de auditoría ("¿En qué asientos aparece este tercero?")',
          'Sin validación de tipo_beneficiario vs tipo de cuenta contable',
        ]),
        spacer(),

        heading('6.2 Centros de Costos — Integración 30%', HeadingLevel.HEADING_2),
        p('Situación contradictoria: AsientoContable.centro_costo (FK) EXISTE en el modelo ORM, pero un management command (fix_database_schema.py) la DROPEA de la base de datos.'),
        simpleTable(
          ['#', 'Brecha', 'Severidad'],
          [
            ['CC-1', normal('FK centro_costo existe en modelo pero command la dropea de la BD'), statusIcon('fail')],
            ['CC-2', normal('Motor contable NO asigna centro_costo al generar asientos'), statusIcon('fail')],
            ['CC-3', normal('Distribución % de configuración NO se aplica automáticamente'), statusIcon('partial')],
            ['CC-4', normal('CDPs/RPs NO vinculan a centros de costo'), statusIcon('partial')],
            ['CC-5', normal('No hay endpoint para consultar asientos por centro de costo'), statusIcon('partial')],
          ],
          [600, 6600, 2160]
        ),
        spacer(),

        heading('6.3 Deudores — Integración 5%', HeadingLevel.HEADING_2),
        p('Módulo esencialmente aislado de contabilidad. El modelo Deudor es INDEPENDIENTE de Beneficiario, lo que genera duplicidad conceptual. La única conexión indirecta es DeudorMorosoBDME (reporte normativo) que vive en contabilidad.'),
        simpleTable(
          ['#', 'Brecha', 'Severidad'],
          [
            ['D-1', normal('Deudor NO tiene FK a Beneficiario — modelos separados'), statusIcon('fail')],
            ['D-2', normal('Deudor NO tiene FK a CuentaPorCobrar'), statusIcon('fail')],
            ['D-3', normal('No hay generación automática CxC → Deudor'), statusIcon('fail')],
            ['D-4', normal('Envejecimiento/deterioro de deuda NO vinculado a contabilidad'), statusIcon('partial')],
          ],
          [600, 6600, 2160]
        ),
        spacer(),

        heading('6.4 Configuración — Integración 50%', HeadingLevel.HEADING_2),
        p('Parámetros contables están definidos (ConfigEstampilla, ConfigRetencionTributaria con FK a CatalogoContable) pero NO todos se usan en el motor contable.'),
        ...bulletList([
          'ConfigEstampilla y ConfigRetencion: parámetros configurados pero parcialmente aplicados',
          'Distribuciones % de centros de costo: definidas pero no integradas con presupuestal',
          'No hay tabla de mapeo genérica (tipo_documento → cuenta_contable)',
          'No hay versionado de parámetros para auditoría de cambios',
        ]),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 7. MATRIZ CONSOLIDADA ═══════════
        heading('7. Matriz Consolidada de Brechas'),
        p('Total de brechas identificadas: 30. Clasificadas por prioridad y módulo.'),
        spacer(),

        heading('7.1 Brechas Críticas (P0) — Requieren acción inmediata', HeadingLevel.HEADING_2),
        simpleTable(
          ['ID', 'Módulo', 'Brecha', 'Normativa'],
          [
            ['P-1', normal('Presupuestal'), normal('Anulación de OP no genera reversión contable'), normal('Decreto 111/1996 Art. 78')],
            ['P-2', normal('Presupuestal'), normal('Anulación de PP no genera reversión contable'), normal('Tesorería — Auditoría')],
            ['N-1', normal('Nómina'), normal('Causación contable de nómina es manual, no automática'), normal('NICSP Devengo')],
            ['N-2', normal('Nómina'), normal('Provisiones mensuales no se contabilizan'), normal('Ley 50/1990 Arts. 95-99')],
            ['N-3', normal('Nómina'), normal('Aportes patronales sin comprobante de egreso'), normal('PILA — Seguridad Social')],
            ['CM-1', normal('Comercial'), normal('Facturación no genera comprobante de ingreso'), normal('RCP-CGN')],
            ['CM-2', normal('Comercial'), normal('Recaudo no genera comprobante contable'), normal('RCP-CGN')],
            ['CC-1', normal('Centros Costos'), normal('Contradicción schema BD vs modelo ORM'), normal('Integridad técnica')],
          ],
          [600, 1600, 4200, 2960]
        ),
        spacer(),

        heading('7.2 Brechas Altas (P1)', HeadingLevel.HEADING_2),
        simpleTable(
          ['ID', 'Módulo', 'Brecha'],
          [
            ['N-4', normal('Nómina'), normal('Reversión de retroactivos no anula asientos contables')],
            ['C-1', normal('Contratación'), normal('Registro de contrato no genera comprobante')],
            ['C-2', normal('Contratación'), normal('Garantías/pólizas no registran pasivo contingente NICSP')],
            ['C-3', normal('Contratación'), normal('Anticipos no generan asiento de activo')],
            ['CM-3', normal('Comercial'), normal('ConceptoFacturacion sin FK a cuenta contable')],
            ['CM-4', normal('Comercial'), normal('Factura sin FK a CuentaPorCobrar')],
            ['D-1', normal('Deudores'), normal('Deudor no tiene FK a Beneficiario — modelos duplicados')],
            ['D-2', normal('Deudores'), normal('Deudor no tiene FK a CuentaPorCobrar')],
            ['P-6', normal('Presupuestal'), normal('Sin UI de impacto contable en documentos presupuestales')],
            ['P-7', normal('Presupuestal'), normal('Sin dashboard de reconciliación presupuestal-contable')],
          ],
          [600, 1600, 7160]
        ),
        spacer(),

        heading('7.3 Brechas Medias (P2)', HeadingLevel.HEADING_2),
        simpleTable(
          ['ID', 'Módulo', 'Brecha'],
          [
            ['P-3', normal('Presupuestal'), normal('Signals de presupuestal deshabilitados en apps.py')],
            ['P-4', normal('Presupuestal'), normal('RP expedido sin nota memorándum contable')],
            ['P-5', normal('Presupuestal'), normal('contabilidad_1/2 son strings, no FK')],
            ['N-5', normal('Nómina'), normal('PuntoIntegracionContable es placeholder sin uso')],
            ['N-6', normal('Nómina'), normal('Campos de provisión en ConfiguracionContable sin uso')],
            ['C-4', normal('Contratación'), normal('Liquidación de contrato sin cierre contable')],
            ['C-5', normal('Contratación'), normal('Actas de avance sin devengación parcial')],
            ['C-6', normal('Contratación'), normal('Adiciones/modificaciones sin actualización contable')],
            ['CM-5', normal('Comercial'), normal('Cartera vencida sin deterioro contable')],
            ['CM-6', normal('Comercial'), normal('Frontend comercial usa datos mock')],
            ['CC-2', normal('Centros Costos'), normal('Motor contable no asigna centro_costo al generar asientos')],
            ['CC-3', normal('Centros Costos'), normal('Distribución % no se aplica automáticamente')],
          ],
          [600, 1600, 7160]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 8. MAPA DE INTEGRACIÓN ═══════════
        heading('8. Mapa de Integración por Módulo'),
        simpleTable(
          ['Módulo', 'FK Contable', 'Motor Contable', 'Signals', 'Frontend', '% Integración'],
          [
            ['Presupuestal', statusIcon('ok'), statusIcon('ok'), statusIcon('ok'), statusIcon('partial'), normal('70%')],
            ['Nómina', statusIcon('ok'), statusIcon('partial'), statusIcon('partial'), statusIcon('partial'), normal('55%')],
            ['Contratación', statusIcon('partial'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), normal('15%')],
            ['Comercial', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), normal('0%')],
            ['Beneficiarios', statusIcon('ok'), statusIcon('ok'), normal('N/A'), normal('N/A'), normal('85%')],
            ['Centros Costos', statusIcon('partial'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), normal('30%')],
            ['Deudores', statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), statusIcon('fail'), normal('5%')],
          ],
          [1700, 1400, 1500, 1200, 1360, 1200]
        ),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 9. PLAN DE ACCIÓN ═══════════
        heading('9. Plan de Acción Recomendado'),

        heading('9.1 Sprint 1 — Reversiones y Automatización (P0)', HeadingLevel.HEADING_2),
        p('Objetivo: Corregir las brechas que causan inconsistencia contable.'),
        ...bulletList([
          'Implementar generar_asiento_anulacion_op() y generar_asiento_anulacion_pago() en MotorContabilidad',
          'Agregar signals para detectar estado ANULADA en OP y PP',
          'Automatizar causación de nómina: signal al aprobar PeriodoNomina → generar_asiento_nomina()',
          'Resolver contradicción centro_costo: decidir si mantener o eliminar FK',
          'Tests E2E: flujo OP → Comprobante → Anulación → Comprobante Inverso',
        ]),
        spacer(),

        heading('9.2 Sprint 2 — Provisiones y Aportes Nómina (P0)', HeadingLevel.HEADING_2),
        p('Objetivo: Completar la contabilización de nómina según normativa colombiana.'),
        ...bulletList([
          'Implementar contabilización de provisiones mensuales (cesantías, prima, vacaciones)',
          'Crear comprobante de egreso para aportes patronales (salud 8.5%, pensión 12%, ARL, parafiscales)',
          'Usar campos cuenta_provision_* de ConfiguracionContable que ya existen',
          'Vincular reversión de retroactivos con anulación de asientos contables',
        ]),
        spacer(),

        heading('9.3 Sprint 3 — Integración Comercial (P0-P1)', HeadingLevel.HEADING_2),
        p('Objetivo: Conectar facturación y recaudos con contabilidad.'),
        ...bulletList([
          'Agregar FK cuenta_contable a ConceptoFacturacion',
          'Implementar generar_asiento_factura_comercial() en MotorContabilidad',
          'Implementar generar_asiento_recaudo_comercial() en MotorContabilidad',
          'Crear signals: post_save en Factura (LIQUIDADA) y RecaudoComercial',
          'Vincular Factura → CuentaPorCobrar para auxiliar de CxC',
          'Reemplazar datos mock del frontend comercial con hooks reales',
        ]),
        spacer(),

        heading('9.4 Sprint 4 — Contratación y Deudores (P1)', HeadingLevel.HEADING_2),
        p('Objetivo: Integrar contratos con contabilidad y unificar deudores.'),
        ...bulletList([
          'Evaluar unificación Deudor ↔ Beneficiario (posible merge como tipo_beneficiario=DEUDOR)',
          'Implementar registro contable de contratos (comprobante de registro)',
          'Registrar pasivos contingentes por garantías/pólizas según NICSP',
          'Crear asientos de activo para anticipos contractuales',
          'Vincular Deudor → CuentaPorCobrar',
        ]),
        spacer(),

        heading('9.5 Sprint 5 — Frontend y Reportes (P1-P2)', HeadingLevel.HEADING_2),
        p('Objetivo: Visibilidad y trazabilidad en la interfaz.'),
        ...bulletList([
          'Agregar enlace OP → Comprobante generado en frontend presupuestal',
          'Dashboard de reconciliación presupuestal-contable',
          'Integrar centros de costo en generación de asientos del motor',
          'Completar distribución automática de centros de costo',
          'Implementar ajustes por inflación/diferencia en cambio',
        ]),

        new Paragraph({ children: [new PageBreak()] }),

        // ═══════════ 10. CONCLUSIONES ═══════════
        heading('10. Conclusiones'),
        p('El módulo contable de GESPRECON tiene una base sólida con un motor de contabilización funcional, estados financieros completos (ESF, ERI, ECPN, EFE), ciclo de apertura-cierre, libros auxiliares y exportación regulatoria (CHIP, SIA, SUI, XBRL). La arquitectura basada en signals permite una integración limpia y desacoplada.'),
        spacer(),
        p('Sin embargo, existen 30 brechas de integración identificadas, de las cuales 8 son críticas (P0). Las más urgentes son:'),
        ...bulletList([
          'Las anulaciones presupuestales NO generan reversiones contables — viola principios de auditoría',
          'La causación de nómina es manual — debería ser automática al aprobar',
          'El módulo comercial tiene CERO integración contable — facturación y recaudos no generan asientos',
          'Los centros de costos tienen una contradicción técnica entre modelo ORM y BD',
        ]),
        spacer(),
        p('La implementación del plan de acción propuesto en 5 sprints elevaría la integración global del 55-60% actual a un 90-95% estimado, cumpliendo con la normativa RCP-CGN, NICSP y los requerimientos de auditoría de la Contraloría General de la República.'),
        spacer(),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 600 }, children: [
          normal('— Fin del Documento —', { size: 20, color: '999999', italics: true })
        ] }),
      ]
    }
  ]
});

// ─── Generar archivo ─────────────────────────────────────────────
const OUTPUT = 'AUDITORIA_INTEGRACION_CONTABLE.docx';
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(OUTPUT, buffer);
  console.log(`Documento generado: ${OUTPUT} (${(buffer.length / 1024).toFixed(0)} KB)`);
});
