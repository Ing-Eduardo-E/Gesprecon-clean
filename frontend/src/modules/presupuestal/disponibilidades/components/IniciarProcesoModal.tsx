/**
 * Modal para Iniciar Proceso de Contratación desde CDP
 * 
 * Según SIA OBSERVA (Contraloría General de la República de Colombia):
 * - Los procesos de contratación se inician con CDP certificado (etapa pre-contractual)
 * - Este modal permite crear el proceso + estudio previo desde un CDP certificado
 */

import React, { useState, memo } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import {
    Loader2,
    FileText,
    CheckCircle,
    AlertCircle,
    ArrowRight,
    Building2,
} from 'lucide-react'
import { formatCurrency } from '@/utils/format'
import { DisponibilidadPresupuestal } from '../types/cdp.types'
import api from '@/services/api'


// Tipos para la respuesta del servidor
interface ProcesoCreado {
    id: number
    numero_proceso: string
    objeto_contrato: string
    estado: string
}

interface EstudioCreado {
    id: number
    numero_estudio: string
    objeto_estudio: string
    estado: string
}

interface CrearProcesoDesdeСDPResponse {
    success: boolean
    message: string
    data: {
        proceso: ProcesoCreado
        estudio: EstudioCreado
        cdp: {
            id: number
            numero_cdp: string
        }
        documentos_generados: Array<{
            id: number | null
            tipo: string
        }>
    }
}

// Tipos de contratación disponibles
const TIPOS_CONTRATACION = [
    { value: 'PRESTACION_SERVICIOS', label: 'Prestación de Servicios' },
    { value: 'OBRA_PUBLICA', label: 'Obra Pública' },
    { value: 'CONSULTORIA', label: 'Consultoría' },
    { value: 'SUMINISTRO', label: 'Suministro' },
    { value: 'COMPRAVENTA', label: 'Compraventa' },
    { value: 'ARRENDAMIENTO', label: 'Arrendamiento' },
    { value: 'INTERADMINISTRATIVO', label: 'Contrato Interadministrativo' },
    { value: 'CONVENIO_ASOCIACION', label: 'Convenio de Asociación' },
]

// Modalidades de selección disponibles
const MODALIDADES_SELECCION = [
    { value: 'MINIMA_CUANTIA', label: 'Mínima Cuantía' },
    { value: 'CONTRATACION_DIRECTA', label: 'Contratación Directa' },
    { value: 'SELECCION_ABREVIADA', label: 'Selección Abreviada' },
    { value: 'CONCURSO_MERITOS', label: 'Concurso de Méritos' },
    { value: 'LICITACION_PUBLICA', label: 'Licitación Pública' },
]


interface IniciarProcesoModalProps {
    cdp: DisponibilidadPresupuestal
    open: boolean
    onClose: () => void
}

const IniciarProcesoModal: React.FC<IniciarProcesoModalProps> = ({
    cdp,
    open,
    onClose
}) => {
    const navigate = useNavigate()
    const queryClient = useQueryClient()

    // Estados del formulario
    const [paso, setPaso] = useState<1 | 2 | 3>(1)
    const [tipoContratacion, setTipoContratacion] = useState('')
    const [modalidadSeleccion, setModalidadSeleccion] = useState('MINIMA_CUANTIA')
    const [descripcion, setDescripcion] = useState('')
    const [justificacion, setJustificacion] = useState('')
    const [especificacionesTecnicas, setEspecificacionesTecnicas] = useState('')
    const [generarDocumentos, setGenerarDocumentos] = useState(true)

    // Mutation para crear proceso
    const crearProcesoMutation = useMutation({
        mutationFn: async () => {
            const response = await api.post<CrearProcesoDesdeСDPResponse>(
                '/contratacion/procesos/crear_desde_cdp/',
                {
                    cdp_id: cdp.id,
                    datos_proceso: {
                        tipo_contratacion: tipoContratacion,
                        modalidad_seleccion: modalidadSeleccion,
                        descripcion: descripcion,
                    },
                    datos_estudio: {
                        justificacion: justificacion || `Se requiere contratar ${cdp.objeto_gasto}`,
                        especificaciones_tecnicas: especificacionesTecnicas,
                    },
                    generar_documentos: generarDocumentos,
                }
            )
            return response.data
        },
        onSuccess: (data) => {
            toast.success('Proceso de contratación creado exitosamente', {
                description: `Número: ${data.data.proceso.numero_proceso}`
            })
            // Invalidar queries
            queryClient.invalidateQueries({ queryKey: ['cdps'] })
            queryClient.invalidateQueries({ queryKey: ['procesos-contratacion'] })
            // Cerrar modal
            onClose()
            // Navegar al proceso creado
            navigate(`/dashboard/contratacion/procesos/${data.data.proceso.id}`)
        },
        onError: (error: Error) => {
            toast.error('Error al crear el proceso', {
                description: error.message
            })
        }
    })

    // Reset estados al cerrar
    const handleClose = () => {
        setPaso(1)
        setTipoContratacion('')
        setModalidadSeleccion('MINIMA_CUANTIA')
        setDescripcion('')
        setJustificacion('')
        setEspecificacionesTecnicas('')
        setGenerarDocumentos(true)
        onClose()
    }

    // Validar paso actual
    const puedeAvanzar = () => {
        if (paso === 1) return true // CDP ya validado
        if (paso === 2) return tipoContratacion !== '' && modalidadSeleccion !== ''
        return true
    }

    // Renderizar paso 1: Validación del CDP
    const renderPaso1 = () => (
        <div className="space-y-4">
            <div className="flex items-center gap-3 mb-4">
                <div className="h-10 w-10 rounded-full bg-green-100 dark:bg-green-900/30 flex items-center justify-center">
                    <CheckCircle className="h-6 w-6 text-green-600 dark:text-green-400" />
                </div>
                <div>
                    <h3 className="font-semibold text-pres-text">CDP Válido para Contratación</h3>
                    <p className="text-sm text-pres-text-secondary">
                        El CDP cumple con los requisitos para iniciar un proceso de contratación
                    </p>
                </div>
            </div>

            <Card className="bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800">
                <CardContent className="p-4">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                            <span className="text-pres-text-secondary">Número CDP:</span>
                            <p className="font-semibold text-pres-text">{cdp.numero_cdp}</p>
                        </div>
                        <div>
                            <span className="text-pres-text-secondary">Estado:</span>
                            <Badge variant="default" className="bg-green-600 ml-2">
                                {cdp.estado}
                            </Badge>
                        </div>
                        <div className="col-span-2">
                            <span className="text-pres-text-secondary">Objeto del Gasto:</span>
                            <p className="font-medium text-pres-text mt-1">{cdp.objeto_gasto}</p>
                        </div>
                        <div>
                            <span className="text-pres-text-secondary">Valor Total:</span>
                            <p className="font-bold text-lg text-blue-700 dark:text-blue-400">
                                {formatCurrency(cdp.valor_solicitado)}
                            </p>
                        </div>
                        <div>
                            <span className="text-pres-text-secondary">Tipo de Operación:</span>
                            <p className="font-semibold text-pres-text">{cdp.tipo_operacion}</p>
                        </div>
                    </div>
                </CardContent>
            </Card>

            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
                <div className="flex gap-3">
                    <AlertCircle className="h-5 w-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                    <div className="text-sm text-amber-800 dark:text-amber-200">
                        <p className="font-semibold">Importante - Flujo SIA OBSERVA</p>
                        <p className="mt-1">
                            Al iniciar el proceso se creará:
                        </p>
                        <ul className="list-disc ml-4 mt-1 space-y-1">
                            <li>Proceso de Contratación vinculado al CDP</li>
                            <li>Estudio Previo de Conveniencia y Oportunidad</li>
                            <li>Documento de Estudio Previo (si selecciona la opción)</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    )

    // Renderizar paso 2: Datos del Proceso
    const renderPaso2 = () => (
        <div className="space-y-4">
            <div>
                <Label htmlFor="tipo_contratacion">Tipo de Contratación *</Label>
                <Select value={tipoContratacion} onValueChange={setTipoContratacion}>
                    <SelectTrigger id="tipo_contratacion" className="mt-1.5">
                        <SelectValue placeholder="Seleccione el tipo de contratación" />
                    </SelectTrigger>
                    <SelectContent>
                        {TIPOS_CONTRATACION.map((tipo) => (
                            <SelectItem key={tipo.value} value={tipo.value}>
                                {tipo.label}
                            </SelectItem>
                        ))}
                    </SelectContent>
                </Select>
            </div>

            <div>
                <Label htmlFor="modalidad_seleccion">Modalidad de Selección *</Label>
                <Select value={modalidadSeleccion} onValueChange={setModalidadSeleccion}>
                    <SelectTrigger id="modalidad_seleccion" className="mt-1.5">
                        <SelectValue placeholder="Seleccione la modalidad" />
                    </SelectTrigger>
                    <SelectContent>
                        {MODALIDADES_SELECCION.map((modalidad) => (
                            <SelectItem key={modalidad.value} value={modalidad.value}>
                                {modalidad.label}
                            </SelectItem>
                        ))}
                    </SelectContent>
                </Select>
            </div>

            <div>
                <Label htmlFor="descripcion">Descripción Adicional</Label>
                <Textarea
                    id="descripcion"
                    value={descripcion}
                    onChange={(e) => setDescripcion(e.target.value)}
                    placeholder="Descripción adicional del proceso (opcional)"
                    className="mt-1.5"
                    rows={2}
                />
            </div>

            <Separator />

            <div>
                <Label htmlFor="justificacion">Justificación de la Necesidad</Label>
                <Textarea
                    id="justificacion"
                    value={justificacion}
                    onChange={(e) => setJustificacion(e.target.value)}
                    placeholder={`Se requiere contratar ${cdp.objeto_gasto}...`}
                    className="mt-1.5"
                    rows={3}
                />
                <p className="text-xs text-pres-text-muted mt-1">
                    Si deja vacío, se generará una justificación automática
                </p>
            </div>

            <div>
                <Label htmlFor="especificaciones">Especificaciones Técnicas</Label>
                <Textarea
                    id="especificaciones"
                    value={especificacionesTecnicas}
                    onChange={(e) => setEspecificacionesTecnicas(e.target.value)}
                    placeholder="Especificaciones técnicas del bien o servicio a contratar..."
                    className="mt-1.5"
                    rows={3}
                />
            </div>

            <div className="flex items-center space-x-2">
                <Checkbox
                    id="generar_documentos"
                    checked={generarDocumentos}
                    onCheckedChange={(checked) => setGenerarDocumentos(checked as boolean)}
                />
                <Label htmlFor="generar_documentos" className="text-sm font-normal cursor-pointer">
                    Generar documento de Estudio Previo automáticamente
                </Label>
            </div>
        </div>
    )

    // Renderizar paso 3: Confirmación
    const renderPaso3 = () => (
        <div className="space-y-4">
            <div className="flex items-center gap-3 mb-4">
                <div className="h-10 w-10 rounded-full bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
                    <FileText className="h-6 w-6 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                    <h3 className="font-semibold text-pres-text">Confirmar Creación del Proceso</h3>
                    <p className="text-sm text-pres-text-secondary">
                        Revise la información antes de continuar
                    </p>
                </div>
            </div>

            <Card className="bg-pres-bg-card border-pres-border">
                <CardContent className="p-4 space-y-3">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                            <span className="text-pres-text-muted">CDP:</span>
                            <p className="font-semibold text-pres-text">{cdp.numero_cdp}</p>
                        </div>
                        <div>
                            <span className="text-pres-text-muted">Valor:</span>
                            <p className="font-semibold text-blue-700 dark:text-blue-400">
                                {formatCurrency(cdp.valor_solicitado)}
                            </p>
                        </div>
                        <div>
                            <span className="text-pres-text-muted">Tipo de Contratación:</span>
                            <p className="font-semibold text-pres-text">
                                {TIPOS_CONTRATACION.find(t => t.value === tipoContratacion)?.label}
                            </p>
                        </div>
                        <div>
                            <span className="text-pres-text-muted">Modalidad:</span>
                            <p className="font-semibold text-pres-text">
                                {MODALIDADES_SELECCION.find(m => m.value === modalidadSeleccion)?.label}
                            </p>
                        </div>
                    </div>

                    <Separator />

                    <div>
                        <span className="text-pres-text-muted text-sm">Objeto del Proceso:</span>
                        <p className="text-sm mt-1 text-pres-text">{cdp.objeto_gasto}</p>
                    </div>

                    {descripcion && (
                        <div>
                            <span className="text-pres-text-muted text-sm">Descripción:</span>
                            <p className="text-sm mt-1 text-pres-text">{descripcion}</p>
                        </div>
                    )}
                </CardContent>
            </Card>

            <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
                <div className="flex gap-3">
                    <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400 flex-shrink-0" />
                    <div className="text-sm text-green-800 dark:text-green-200">
                        <p className="font-semibold">Se creará:</p>
                        <ul className="list-disc ml-4 mt-1 space-y-1">
                            <li>Proceso de Contratación</li>
                            <li>Estudio Previo de Conveniencia</li>
                            {generarDocumentos && (
                                <li>Documento de Estudio Previo (PDF/Word)</li>
                            )}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    )

    return (
        <Dialog open={open} onOpenChange={handleClose}>
            <DialogContent className="sm:max-w-[600px]">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Building2 className="h-5 w-5 text-purple-600" />
                        Iniciar Proceso de Contratación
                    </DialogTitle>
                    <DialogDescription>
                        Paso {paso} de 3 - {paso === 1 ? 'Validación del CDP' : paso === 2 ? 'Datos del Proceso' : 'Confirmación'}
                    </DialogDescription>
                </DialogHeader>

                {/* Indicador de pasos */}
                <div className="flex items-center justify-center gap-2 py-2">
                    {[1, 2, 3].map((p) => (
                        <React.Fragment key={p}>
                            <div
                                className={`h-8 w-8 rounded-full flex items-center justify-center text-sm font-medium
                                    ${paso >= p ? 'bg-purple-600 text-white' : 'bg-pres-border text-pres-text-secondary'}`}
                            >
                                {p}
                            </div>
                            {p < 3 && (
                                <div className={`h-0.5 w-12 ${paso > p ? 'bg-purple-600' : 'bg-pres-border'}`} />
                            )}
                        </React.Fragment>
                    ))}
                </div>

                <div className="py-4">
                    {paso === 1 && renderPaso1()}
                    {paso === 2 && renderPaso2()}
                    {paso === 3 && renderPaso3()}
                </div>

                <DialogFooter className="flex justify-between gap-2">
                    {paso > 1 && (
                        <Button
                            variant="outline"
                            onClick={() => setPaso((p) => (p - 1) as 1 | 2 | 3)}
                            disabled={crearProcesoMutation.isPending}
                        >
                            Atrás
                        </Button>
                    )}
                    <div className="flex gap-2 ml-auto">
                        <Button
                            variant="ghost"
                            onClick={handleClose}
                            disabled={crearProcesoMutation.isPending}
                        >
                            Cancelar
                        </Button>
                        {paso < 3 ? (
                            <Button
                                onClick={() => setPaso((p) => (p + 1) as 1 | 2 | 3)}
                                disabled={!puedeAvanzar()}
                            >
                                Continuar
                                <ArrowRight className="ml-2 h-4 w-4" />
                            </Button>
                        ) : (
                            <Button
                                onClick={() => crearProcesoMutation.mutate()}
                                disabled={crearProcesoMutation.isPending}
                                className="bg-purple-600 hover:bg-purple-700"
                            >
                                {crearProcesoMutation.isPending ? (
                                    <>
                                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                        Creando...
                                    </>
                                ) : (
                                    <>
                                        Crear Proceso
                                        <CheckCircle className="ml-2 h-4 w-4" />
                                    </>
                                )}
                            </Button>
                        )}
                    </div>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}

export default memo(IniciarProcesoModal)
