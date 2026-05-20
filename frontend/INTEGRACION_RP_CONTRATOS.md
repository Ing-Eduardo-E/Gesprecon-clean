# Integración Módulo Presupuestal → Módulo de Contratación

## Resumen

Este documento describe la integración completa entre el Módulo Presupuestal (RPs) y el Módulo de Contratación (Contratos), implementada en **Fase 6 del Plan de Contratación**.

La integración permite crear **automáticamente** procesos de contratación completos desde un Registro Presupuestal (RP) expedido, pre-poblando el 70-80% de los datos del contrato y generando documentos iniciales según estándares de la plataforma SIA OBSERVA de la Contraloría General de la Nación.

---

## Flujo de Usuario

### 1. Crear y Expedir un RP

El usuario crea y expide un RP en el módulo presupuestal:

```
Presupuestal → Registros Presupuestales → Crear RP → Expedir RP
```

**Requisito:** El RP debe estar en estado `EXPEDIDO` y no estar anulado.

### 2. Iniciar Creación de Contrato

Una vez expedido el RP, aparecen **dos formas** de crear el contrato:

#### Opción A: Botón directo (recomendado)
- Icono: `FileSignature` (color púrpura)
- Ubicación: Fila de acciones del RP
- Tooltip: "Crear proceso de contratación desde este RP"

#### Opción B: Menú desplegable
- Icono: `MoreVertical` (⋮)
- Opción del menú: "Crear proceso de contratación"
- Ubicación: Primera opción del menú de acciones

### 3. Wizard Multi-Paso

Al hacer clic, se abre el **CrearDesdeRPModal** con 3 pasos:

#### **Paso 1: Validación del RP**
- Valida automáticamente que el RP cumple requisitos
- Muestra resumen del RP:
  - Número: RP-2025-001
  - Objeto: [Objeto contractual]
  - Valor: $4.200.000
  - Beneficiario: JUAN PEREZ GOMEZ
- Permite cancelar o continuar

#### **Paso 2: Formulario de Datos Adicionales**

El formulario pre-puebla automáticamente desde el RP:
- ✅ Objeto contractual
- ✅ Valor del contrato
- ✅ Beneficiario (contratista)
- ✅ Tipo de contrato
- ✅ Modalidad de selección
- ✅ Cronograma de pagos
- ✅ Información presupuestal (CDP, RP, rubro)

El usuario **solo completa** campos adicionales no disponibles en el RP:
- **Supervisor del contrato** (búsqueda de beneficiarios)
- **Plazo de ejecución:**
  - Días (ej: 180)
  - Meses calculados automáticamente (ej: 6)
- **Descripción de la necesidad** (opcional, pre-poblado con objeto)
- **Lugar de ejecución** (ej: "Municipio de Bogotá D.C.")
- **Obligaciones del contratista** (texto largo)
- **Obligaciones del contratante** (texto largo)
- **Forma de pago** (ej: "Transferencia electrónica")
- **Cuenta bancaria** (ej: "1234567890 - Banco XYZ")
- **Checkbox:** "Generar documentos iniciales automáticamente" (marcado por defecto)

**Validaciones en tiempo real:**
- Plazo en días debe ser > 0
- Meses se calculan automáticamente (días ÷ 30)
- Supervisor es opcional pero recomendado

#### **Paso 3: Confirmación**

Muestra resumen completo antes de crear:
- Información del contrato
- Documentos que se generarán (si checkbox activado):
  - Estudio Previo (BORRADOR)
  - Minuta de Contrato (BORRADOR)

### 4. Creación Automática

Al confirmar, el sistema ejecuta **automáticamente**:

1. **Crea ProcesoContratacion:**
   - Asociado al RP
   - Estado: BORRADOR

2. **Crea Contrato:**
   - Número: Generado automáticamente
   - Datos pre-poblados del RP (70-80%)
   - Datos adicionales del formulario (20-30%)
   - Estado: BORRADOR

3. **Genera Documentos Iniciales** (si se seleccionó):
   - **Estudio Previo:** Template según tipo_contrato
   - **Minuta de Contrato:** Template según tipo_contrato
   - Estado: BORRADOR
   - Exportables a PDF/Word

4. **Redirección automática:**
   ```
   /dashboard/contratacion/contratos/{id}
   ```
   → Página de detalle del contrato recién creado

---

## Arquitectura Técnica

### Frontend

#### Componentes Clave

**1. CrearDesdeRPModal** (`src/modules/contratacion/contratos/components/CrearDesdeRPModal.tsx`)
- Wizard de 3 pasos con navegación fluida
- Validación con Zod + React Hook Form
- React Query para llamadas API
- Navegación automática al completar

**2. RPAcciones** (`src/modules/presupuestal/registros/components/RPAcciones.tsx`)
- Botón "Crear Contrato" condicional
- Integra CrearDesdeRPModal
- Solo visible si `rp.estado === 'EXPEDIDO' && !rp.anulado`

#### Servicios y Hooks

**ContratoService** (`src/modules/contratacion/contratos/services/contratoService.ts`)
```typescript
class ContratoService {
  async crearDesdeRP(data: CrearDesdeRPData): Promise<CrearDesdeRPResponse> {
    const response = await api.post<CrearDesdeRPResponse>(
      '/contratacion/contratos/crear_desde_rp/',
      data
    );
    return response.data;
  }

  async validarRP(rpId: number): Promise<ValidarRPResponse> {
    const response = await api.get<ValidarRPResponse>(
      '/contratacion/contratos/validar_rp/',
      { params: { rp_id: rpId } }
    );
    return response.data;
  }
}
```

**useCrearDesdeRP** (`src/modules/contratacion/contratos/hooks/useContratos.ts`)
```typescript
export function useCrearDesdeRP(): UseMutationResult<...> {
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  return useMutation({
    mutationFn: (data: CrearDesdeRPData) => contratoService.crearDesdeRP(data),
    onSuccess: (response) => {
      // Invalidar caché
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      // Notificación de éxito
      toast.success(response.message, {
        description: `Número: ${response.data.contrato.numero_contrato}`,
      });

      // Navegar a detalle del contrato
      navigate(`/contratacion/contratos/${response.data.contrato.id}`);
    },
    onError: (error) => {
      toast.error('Error al crear contrato', {
        description: error.message,
      });
    },
  });
}
```

#### Tipos TypeScript

**CrearDesdeRPData** (`src/modules/contratacion/contratos/types/contrato.types.ts`)
```typescript
export interface CrearDesdeRPData {
  rp_id: number;
  supervisor_id?: number;
  datos_adicionales?: {
    plazo_dias: number;
    plazo_meses: number;
    descripcion_necesidad?: string;
    lugar_ejecucion?: string;
    obligaciones_contratista?: string;
    obligaciones_contratante?: string;
    forma_pago?: string;
    cuenta_bancaria?: string;
  };
  generar_documentos?: boolean; // Default: true
}
```

**CrearDesdeRPResponse**
```typescript
export interface CrearDesdeRPResponse {
  success: true;
  message: string;
  data: {
    contrato: Contrato;
    proceso_contratacion: ProcesoContratacion;
    documentos_generados?: DocumentoContractual[];
  };
}
```

---

### Backend (Ya Implementado - Fases 1-5)

#### Endpoint Principal

**URL:** `POST /api/contratacion/contratos/crear_desde_rp/`

**ViewSet:** `ContratoViewSet` (`backend/apps/contratacion/presentation/api/views/contrato_viewset.py`)
```python
@action(detail=False, methods=['POST'])
def crear_desde_rp(self, request):
    """
    Crear contrato desde RP con pre-población automática de datos.

    Body:
        {
            "rp_id": 123,
            "supervisor_id": 456,
            "datos_adicionales": {...},
            "generar_documentos": true
        }

    Response:
        {
            "success": true,
            "message": "Contrato creado exitosamente desde RP",
            "data": {
                "contrato": {...},
                "proceso_contratacion": {...},
                "documentos_generados": [...]
            }
        }
    """
    serializer = CrearDesdeRPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    use_case = CrearContratoDesdeRPUseCase(
        contrato_repository=get_contrato_repository(),
        proceso_repository=get_proceso_repository(),
        rp_repository=get_rp_repository(),
        documento_repository=get_documento_repository(),
    )

    resultado = use_case.execute(
        rp_id=serializer.validated_data['rp_id'],
        supervisor_id=serializer.validated_data.get('supervisor_id'),
        datos_adicionales=serializer.validated_data.get('datos_adicionales'),
        generar_documentos=serializer.validated_data.get('generar_documentos', True),
        empresa=request.user.empresa,
        usuario=request.user,
    )

    return Response({
        'success': True,
        'message': 'Contrato creado exitosamente desde RP',
        'data': {
            'contrato': ContratoDetailSerializer(resultado.contrato).data,
            'proceso_contratacion': ProcesoSerializer(resultado.proceso).data,
            'documentos_generados': DocumentoSerializer(
                resultado.documentos, many=True
            ).data if resultado.documentos else [],
        }
    }, status=status.HTTP_201_CREATED)
```

#### Use Case

**CrearContratoDesdeRPUseCase** (`backend/apps/contratacion/application/use_cases/crear_contrato_desde_rp_use_case.py`)

**Flujo:**
1. **Validar RP:**
   - Existe y pertenece a la empresa
   - Estado = EXPEDIDO
   - No está anulado

2. **Crear/Obtener ProcesoContratacion:**
   - Asociado al RP
   - Estado: BORRADOR

3. **Construir Contexto de Datos:**
   - Extraer datos del RP (beneficiario, CDP, rubros, cronograma)
   - Mergear datos_adicionales del formulario
   - Usar DocumentoContextBuilder

4. **Crear Contrato:**
   - Número generado automáticamente (secuencial por empresa)
   - Valores del RP + datos adicionales
   - Estado: BORRADOR

5. **Generar Documentos (Opcional):**
   - Estudio Previo según tipo_contrato
   - Minuta de Contrato según tipo_contrato
   - Usar GenerarDocumentoUseCase

6. **Retornar Resultado:**
   - Contrato completo
   - Proceso asociado
   - Documentos generados

#### Generación de Documentos

**GenerarDocumentoUseCase** (`backend/apps/contratacion/application/use_cases/generar_documento_use_case.py`)

**Plantillas Jinja2:**
```
backend/apps/contratacion/application/templates/
├── estudios_previos/
│   ├── estudio_previo_obra_publica.html
│   ├── estudio_previo_prestacion_servicios.html
│   ├── estudio_previo_consultoria.html
│   └── estudio_previo_suministro.html
├── contratos/
│   ├── contrato_obra_publica.html
│   ├── contrato_prestacion_servicios.html
│   ├── contrato_consultoria.html
│   └── contrato_suministro.html
```

**Contexto de Datos (Ejemplo):**
```python
{
    'empresa': {
        'nit': '900123456-7',
        'razon_social': 'MUNICIPIO DE ...',
    },
    'contrato': {
        'numero': '2025-001',
        'objeto': 'Prestación de servicios...',
        'valor': '$4,200,000',
        'valor_letras': 'CUATRO MILLONES DOSCIENTOS MIL PESOS',
        'plazo_dias': 180,
        'fecha_inicio': '2025-02-01',
    },
    'contratista': {
        'nombre_completo': 'JUAN PEREZ GOMEZ',
        'identificacion': '1234567890',
        'tipo_identificacion': 'CC',
    },
    'presupuestal': {
        'numero_cdp': 'CDP-2025-001',
        'numero_rp': 'RP-2025-001',
        'rubro': '2.3.1.01.02.001',
    },
    'cronograma_pagos': [
        {
            'numero_cuota': 1,
            'concepto': 'ANTICIPO',
            'valor': '$1,000,000',
            'porcentaje': '23.81%',
        },
        # ...más cuotas
    ],
}
```

---

## Cumplimiento Normativo

### Marco Legal

La integración cumple con:

1. **Ley 80 de 1993** (Estatuto General de Contratación Pública)
2. **Ley 1150 de 2007** (Medidas de eficiencia y transparencia)
3. **Decreto 1082 de 2015** (Decreto Único Reglamentario)
4. **Resolución 6485 de 2016** (Contraloría General de la Nación - SIA OBSERVA)

### Tipos de Contratación Soportados

- ✅ OBRA_PUBLICA: Obra Pública (Ley 80/1993 Art. 32 numeral 1)
- ✅ CONSULTORIA: Consultoría (Ley 80/1993 Art. 32 numeral 2)
- ✅ PRESTACION_SERVICIOS: Prestación de Servicios (Ley 80/1993 Art. 32 numeral 3)
- ✅ SUMINISTRO: Suministro (Ley 80/1993 Art. 32 numeral 4)
- ✅ COMPRAVENTA: Compraventa
- ✅ ARRENDAMIENTO: Arrendamiento
- ✅ SEGUROS: Seguros
- ✅ COMODATO: Comodato
- ✅ ENCARGO_FIDUCIARIO: Encargo Fiduciario
- ✅ INTERADMINISTRATIVO: Contrato Interadministrativo

### Modalidades de Selección Soportadas

- ✅ LICITACION_PUBLICA: Licitación Pública
- ✅ SELECCION_ABREVIADA: Selección Abreviada
- ✅ CONCURSO_MERITOS: Concurso de Méritos
- ✅ MINIMA_CUANTIA: Mínima Cuantía
- ✅ CONTRATACION_DIRECTA: Contratación Directa

---

## Datos Pre-Poblados vs Datos Adicionales

### Datos del RP (70-80% - Automático)

| Campo                    | Fuente                    | Ejemplo                              |
|--------------------------|---------------------------|--------------------------------------|
| `numero_contrato`        | Auto-generado             | "2025-001"                           |
| `tipo_contratacion`      | `rp.tipo_contrato`        | "PRESTACION_SERVICIOS"               |
| `modalidad_seleccion`    | `rp.modalidad_seleccion`  | "CONTRATACION_DIRECTA"               |
| `objeto_contractual`     | `rp.objeto_contractual`   | "Prestación de servicios..."         |
| `contratista`            | `rp.beneficiario`         | ID del beneficiario                  |
| `valor_total`            | `rp.valor_contrato`       | 4200000                              |
| `numero_rp`              | `rp.numero_rp`            | "RP-2025-001"                        |
| `numero_cdp`             | `rp.cdp.numero_cdp`       | "CDP-2025-001"                       |
| `rubro`                  | `rp.cdp.rubro_...`        | "2.3.1.01.02.001"                    |
| `cronograma_pagos`       | `rp.cronograma_pagos`     | [anticipo, cuotas...]                |

### Datos Adicionales (20-30% - Manual)

| Campo                      | Tipo      | Requerido | Ejemplo                              |
|----------------------------|-----------|-----------|--------------------------------------|
| `supervisor_id`            | Number    | No        | 456                                  |
| `plazo_dias`               | Number    | Sí        | 180                                  |
| `plazo_meses`              | Number    | Auto      | 6 (calculado: plazo_dias ÷ 30)      |
| `descripcion_necesidad`    | Text      | No        | "Se requiere..."                     |
| `lugar_ejecucion`          | String    | Sí        | "Municipio de Bogotá D.C."           |
| `obligaciones_contratista` | Text      | Sí        | "1. Prestar servicios...\n2. ..."   |
| `obligaciones_contratante` | Text      | Sí        | "1. Pagar oportunamente...\n2. ..." |
| `forma_pago`               | String    | Sí        | "Transferencia electrónica"          |
| `cuenta_bancaria`          | String    | No        | "1234567890 - Banco XYZ"             |

---

## Documentos Generados Automáticamente

### Estudio Previo

**Nombre:** `Estudio Previo - {tipo_contrato} - {objeto[:50]}`

**Plantilla:** Según `tipo_contratacion`:
- `estudio_previo_obra_publica.html`
- `estudio_previo_prestacion_servicios.html`
- `estudio_previo_consultoria.html`
- `estudio_previo_suministro.html`

**Contenido:**
- Descripción de la necesidad
- Objeto a contratar
- Modalidad de selección y su justificación
- Valor estimado del contrato
- Criterios de evaluación
- Análisis de riesgo
- Garantías exigidas
- Forma de pago

**Estado inicial:** `BORRADOR`

### Minuta de Contrato

**Nombre:** `Minuta de Contrato - {numero_contrato} - {contratista}`

**Plantilla:** Según `tipo_contratacion`:
- `contrato_obra_publica.html`
- `contrato_prestacion_servicios.html`
- `contrato_consultoria.html`
- `contrato_suministro.html`

**Contenido:**
- Partes del contrato (contratante/contratista)
- Objeto del contrato
- Valor y forma de pago
- Plazo de ejecución
- Obligaciones de las partes
- Cláusulas contractuales
- Cronograma de pagos
- Garantías
- Supervisión/Interventoría

**Estado inicial:** `BORRADOR`

---

## Exportación de Documentos

Desde la página de detalle del contrato (tab "Documentos"), el usuario puede:

### Exportar a PDF

- **Formato:** PDF con estilos corporativos
- **Biblioteca:** WeasyPrint 61.2
- **Características:**
  - Encabezado/pie de página automático
  - Foliación
  - Marca de agua opcional
  - Resolución print-ready (300 DPI)

### Exportar a Word

- **Formato:** DOCX editable
- **Biblioteca:** python-docx 1.1.2
- **Características:**
  - Estilos corporativos predefinidos
  - Tablas para cronogramas
  - 100% editable
  - Compatible con Microsoft Word 2016+

### Vista Previa HTML

- **Renderizado:** Jinja2 → HTML
- **Iframe:** Sandboxed (`allow-same-origin`)
- **Actualización:** En tiempo real al cambiar datos

---

## Casos de Uso

### Caso 1: Contrato de Prestación de Servicios

**Contexto:** Municipio necesita contratar servicios de asesoría jurídica

**Flujo:**
1. Crear CDP por $5.000.000
2. Crear RP por $5.000.000 asociado al CDP
3. Expedir RP
4. Click en botón "Crear Contrato" (icono FileSignature)
5. Wizard valida RP automáticamente
6. Completar formulario:
   - Supervisor: "CARLOS SANCHEZ - Profesional Jurídico"
   - Plazo: 90 días (3 meses)
   - Lugar: "Alcaldía Municipal"
   - Obligaciones: [completar]
7. Generar documentos: ✅ Sí
8. Confirmar
9. **Resultado:**
   - Contrato "2025-001" creado
   - Estudio Previo (BORRADOR) generado
   - Minuta de Contrato (BORRADOR) generada
   - Redirección a detalle del contrato

### Caso 2: Contrato de Obra Pública

**Contexto:** Municipio necesita construir vía terciaria

**Flujo:**
1. Crear CDP multirrubro por $450.000.000
2. Crear RP por $450.000.000 con cronograma de anticipo + 3 cuotas
3. Expedir RP
4. Crear contrato desde RP
5. Completar datos adicionales:
   - Supervisor: "INGENIERO CIVIL"
   - Plazo: 180 días (6 meses)
   - Lugar: "Vereda El Progreso, Municipio X"
   - Obligaciones del contratista (detalladas)
6. **Resultado:**
   - Contrato complejo con cronograma de 4 pagos
   - Estudio Previo de Obra Pública generado
   - Minuta de Contrato con cláusulas específicas de obra

---

## Troubleshooting

### Error: "RP no encontrado o no pertenece a su empresa"

**Causa:** Multi-tenant isolation. El RP no existe o pertenece a otra empresa.

**Solución:** Verificar que el usuario tenga acceso al RP. Revisar `request.user.empresa`.

### Error: "RP debe estar en estado EXPEDIDO"

**Causa:** El RP aún está en BORRADOR.

**Solución:** Expedir el RP primero usando el botón verde (CheckCircle).

### Error: "RP está anulado y no se puede usar"

**Causa:** El RP fue anulado previamente.

**Solución:** Crear un nuevo RP.

### Documentos no se generan

**Causa:** Checkbox "Generar documentos iniciales" desmarcado.

**Solución:** Asegurar que el checkbox esté marcado en el formulario. Alternativamente, generar documentos manualmente desde el tab "Documentos" del contrato.

### Supervisor no aparece en el listado

**Causa:** El beneficiario no existe o no tiene tipo PERSONA_NATURAL.

**Solución:** Crear el beneficiario primero en el módulo Beneficiarios.

---

## Próximas Mejoras (Roadmap)

### Corto Plazo
- [ ] Notificación automática al usuario cuando se crea un contrato
- [ ] Envío de correo al supervisor designado
- [ ] Validación de completitud de obligaciones (mínimo 3)

### Mediano Plazo
- [ ] Generación de garantías automáticas (pólizas)
- [ ] Integración con SECOP II (publicación automática)
- [ ] Firma electrónica de documentos

### Largo Plazo
- [ ] IA para sugerir obligaciones según tipo de contrato
- [ ] Análisis de riesgos contractuales automático
- [ ] Dashboard de seguimiento de contratos

---

## Referencias

- **Backend README:** `backend/apps/contratacion/README.md`
- **Plan de Contratación:** `~/.claude/plans/hazy-forging-quokka.md`
- **CLAUDE.md:** `CLAUDE.md` (raíz del proyecto)
- **Normativa Colombiana:**
  - Ley 80 de 1993: https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=304
  - SIA OBSERVA: https://www.contraloria.gov.co/

---

## Contacto y Soporte

**Desarrollado por:** Claude Code (Anthropic)
**Fecha de implementación:** Enero 2025
**Versión:** 1.0.0

Para reportar bugs o solicitar mejoras, contactar al administrador del sistema.
