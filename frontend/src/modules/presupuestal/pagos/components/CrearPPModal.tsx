/**
 * Modal para crear nuevo Pago Presupuestal (PP) desde una OP
 */
import React, { useState, useEffect, useMemo } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, AlertCircle, Search, Check, ChevronsUpDown } from 'lucide-react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { MedioPago } from '../types/pp.types'
import { useCrearPP, useOPsCausadasParaPago } from '../hooks/usePagos'
import type { CrearPPData } from '../types/pp.types'
import type { OPParaPago } from '../services/pp.service'
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { Badge } from '@/components/ui/badge'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { BANCOS_COLOMBIA } from '../constants/bancos-colombia'
import { logger } from '@/utils/logger'

// Labels para medios de pago
const LABELS_MEDIO_PAGO: Record<MedioPago, string> = {
  [MedioPago.TRANSFERENCIA]: 'Transferencia',
  [MedioPago.CHEQUE]: 'Cheque',
  [MedioPago.EFECTIVO]: 'Efectivo',
  [MedioPago.CONSIGNACION]: 'Consignación',
  [MedioPago.NOTA_CREDITO]: 'Nota Crédito'
}

const pagoColors = getWorkflowColors('pago')

// Schema de validación
const crearPPSchema = z.object({
  op_id: z.number({ message: 'Debe seleccionar una OP' }),
  numero_op: z.string().min(1, 'Número de OP es requerido'),
  beneficiario_nombre: z.string().min(1, 'Nombre del beneficiario es requerido'),
  beneficiario_documento: z.string().min(1, 'Documento del beneficiario es requerido'),
  valor_pago: z.string()
    .min(1, 'El valor es requerido')
    .refine((val) => !isNaN(Number(val)) && Number(val) > 0, 'Debe ser un valor mayor a cero'),
  concepto_pago: z.string()
    .min(10, 'El concepto debe tener al menos 10 caracteres')
    .max(2000, 'El concepto no puede exceder 2000 caracteres'),
  medio_pago: z.nativeEnum(MedioPago, { message: 'Debe seleccionar un medio de pago' }),
  banco: z.string().optional(),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE']).optional(),
  numero_cuenta: z.string().optional(),
  titular_cuenta: z.string().optional(),
  numero_cheque: z.string().optional(),
  observaciones: z.string().optional(),
}).refine((data) => {
  // Si el medio de pago es TRANSFERENCIA o CONSIGNACIÓN, validar campos bancarios
  if (data.medio_pago === MedioPago.TRANSFERENCIA || data.medio_pago === MedioPago.CONSIGNACION) {
    return !!(data.banco && data.tipo_cuenta && data.numero_cuenta)
  }
  return true
}, {
  message: 'Para transferencias debe proporcionar información bancaria completa',
  path: ['banco'],
}).refine((data) => {
  // Si el medio de pago es CHEQUE, validar banco, número de cuenta y número de cheque
  if (data.medio_pago === MedioPago.CHEQUE) {
    return !!(data.banco && data.numero_cuenta && data.numero_cheque)
  }
  return true
}, {
  message: 'Para cheques debe proporcionar banco, número de cuenta y número de cheque',
  path: ['numero_cheque'],
})

type FormData = z.infer<typeof crearPPSchema>

interface CrearPPModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  // Datos pre-cargados de la OP seleccionada (opcional, ahora se selecciona en el modal)
  opData?: {
    op_id: number
    numero_op: string
    beneficiario_nombre: string
    beneficiario_documento: string
    valor_disponible: number
    banco?: string
    tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
    numero_cuenta?: string
    titular_cuenta?: string
  }
}

export const CrearPPModal: React.FC<CrearPPModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  opData,
}) => {
  const crearPPMutation = useCrearPP()
  const [mostrarCuentaBancaria, setMostrarCuentaBancaria] = useState(false)
  const [mostrarCamposCheque, setMostrarCamposCheque] = useState(false)
  const [searchOP, setSearchOP] = useState('')
  const [openOPSelector, setOpenOPSelector] = useState(false)
  const [selectedOP, setSelectedOP] = useState<OPParaPago | null>(null)
  
  // Obtener la vigencia fiscal del contexto
  const { vigenciaActual } = useVigenciaContext()
  const vigenciaFiscal = vigenciaActual?.anio
  
  // Hook para obtener OPs causadas disponibles para pago (usando la vigencia del contexto)
  const { data: opsCausadas, isLoading: loadingOPs } = useOPsCausadasParaPago(searchOP, vigenciaFiscal)

  const {
    register,
    control,
    handleSubmit,
    watch,
    reset,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(crearPPSchema),
    defaultValues: {
      op_id: opData?.op_id,
      numero_op: opData?.numero_op || '',
      beneficiario_nombre: opData?.beneficiario_nombre || '',
      beneficiario_documento: opData?.beneficiario_documento || '',
      valor_pago: opData?.valor_disponible?.toString() || '',
      banco: opData?.banco || '',
      tipo_cuenta: opData?.tipo_cuenta || undefined,
      numero_cuenta: opData?.numero_cuenta || '',
      titular_cuenta: opData?.titular_cuenta || '',
      numero_cheque: '',
      medio_pago: MedioPago.TRANSFERENCIA,
      concepto_pago: '',
      observaciones: '',
    },
  })

  const medioPago = watch('medio_pago')

  // Actualizar visibilidad de campos según medio de pago
  useEffect(() => {
    // Transferencia y Consignación: mostrar banco, tipo cuenta, número cuenta, titular
    setMostrarCuentaBancaria(
      medioPago === MedioPago.TRANSFERENCIA ||
      medioPago === MedioPago.CONSIGNACION
    )
    // Cheque: mostrar banco, número cuenta, número cheque
    setMostrarCamposCheque(medioPago === MedioPago.CHEQUE)
  }, [medioPago])

  // Cuando se selecciona una OP, llenar automáticamente todos los campos
  const handleSelectOP = (op: OPParaPago) => {
    setSelectedOP(op)
    setOpenOPSelector(false)
    
    // Llenar todos los campos del formulario
    setValue('op_id', op.id)
    setValue('numero_op', op.numero_op)
    setValue('beneficiario_nombre', op.beneficiario_nombre)
    setValue('beneficiario_documento', op.beneficiario_documento)
    setValue('valor_pago', op.saldo_disponible.toString())
    
    // Auto-completar concepto con información de la OP
    setValue('concepto_pago', op.objeto_obligacion)
    
    // Llenar información bancaria si existe
    if (op.banco) {
      setValue('banco', op.banco)
    }
    if (op.tipo_cuenta) {
      setValue('tipo_cuenta', op.tipo_cuenta as 'AHORROS' | 'CORRIENTE')
    }
    if (op.numero_cuenta) {
      setValue('numero_cuenta', op.numero_cuenta)
    }
    if (op.titular_cuenta) {
      setValue('titular_cuenta', op.titular_cuenta)
    }
  }

  // Formatear valor para mostrar
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  const onSubmit = async (data: FormData) => {
    try {
      const payload: CrearPPData = {
        op_id: data.op_id,
        numero_op: data.numero_op,
        beneficiario_nombre: data.beneficiario_nombre,
        beneficiario_documento: data.beneficiario_documento,
        valor_pago: Number(data.valor_pago),
        concepto_pago: data.concepto_pago,
        medio_pago: data.medio_pago,
        observaciones: data.observaciones,
      }

      // Agregar datos bancarios si aplica (Transferencia o Consignación)
      if (
        data.medio_pago === MedioPago.TRANSFERENCIA ||
        data.medio_pago === MedioPago.CONSIGNACION
      ) {
        payload.banco = data.banco
        payload.tipo_cuenta = data.tipo_cuenta
        payload.numero_cuenta = data.numero_cuenta
        payload.titular_cuenta = data.titular_cuenta
      }

      // Agregar datos del cheque si aplica
      if (data.medio_pago === MedioPago.CHEQUE) {
        payload.banco = data.banco
        payload.numero_cuenta = data.numero_cuenta
        payload.numero_cheque = data.numero_cheque
      }

      await crearPPMutation.mutateAsync(payload)
      reset()
      setSelectedOP(null)
      onSuccess?.()
      onClose()
    } catch (error) {
      logger.error('Error al crear PP:', error)
    }
  }

  const handleClose = () => {
    reset()
    setSelectedOP(null)
    setSearchOP('')
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
        <DialogHeader>
          <DialogTitle className="text-pres-text transition-colors">Crear Pago Presupuestal</DialogTitle>
          <DialogDescription>
            Seleccione una Obligación Presupuestal (OP) causada para crear el pago
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Selector de OP */}
          <div className="border rounded-lg p-4 bg-pres-bg-inset border-pres-border">
            <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Seleccionar Obligación Presupuestal (OP)</h3>
            
            <div className="space-y-3">
              <Label>Número OP *</Label>
              <Popover open={openOPSelector} onOpenChange={setOpenOPSelector}>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    role="combobox"
                    aria-expanded={openOPSelector}
                    aria-controls="op-selector-list"
                    className="w-full justify-between"
                  >
                    {selectedOP ? (
                      <span className="flex items-center gap-2">
                        <span className="font-medium">{selectedOP.numero_op}</span>
                        <span className="text-muted-foreground">-</span>
                        <span className="text-sm text-muted-foreground truncate max-w-[200px]">
                          {selectedOP.beneficiario_nombre}
                        </span>
                      </span>
                    ) : (
                      "Seleccione una OP causada..."
                    )}
                    <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                  </Button>
                </PopoverTrigger>
                <PopoverContent id="op-selector-list" className="w-[500px] p-0 bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700" align="start">
                  <Command shouldFilter={false} className="bg-transparent">
                    <CommandInput 
                      placeholder="Buscar por número OP, beneficiario..." 
                      value={searchOP}
                      onValueChange={setSearchOP}
                      className="border-slate-200 dark:border-slate-700"
                    />
                    <CommandList className="bg-white dark:bg-slate-800">
                      {loadingOPs ? (
                        <div className="flex items-center justify-center py-6">
                          <Loader2 className="h-4 w-4 animate-spin mr-2" />
                          <span className="text-sm text-muted-foreground">Cargando OPs...</span>
                        </div>
                      ) : !opsCausadas || opsCausadas.length === 0 ? (
                        <CommandEmpty className="text-slate-500 dark:text-slate-400">
                          No se encontraron OPs causadas disponibles para pago.
                        </CommandEmpty>
                      ) : (
                        <CommandGroup heading={`${opsCausadas.length} OP(s) disponibles`} className="text-slate-500 dark:text-slate-400">
                          {opsCausadas.map((op) => (
                            <CommandItem
                              key={op.id}
                              value={op.numero_op}
                              onSelect={() => handleSelectOP(op)}
                              className={cn(
                                "flex flex-col items-start py-3 cursor-pointer",
                                selectedOP?.id === op.id 
                                ? "bg-teal-100 dark:bg-teal-900/40" 
                                  : "hover:bg-slate-100 dark:hover:bg-slate-700"
                              )}
                            >
                              <div className="flex items-center w-full justify-between">
                                <div className="flex items-center gap-2">
                                  <Check
                                    className={cn(
                                      "h-4 w-4 text-teal-600 dark:text-teal-400",
                                      selectedOP?.id === op.id ? "opacity-100" : "opacity-0"
                                    )}
                                  />
                                  <span className="font-medium text-pres-text transition-colors">{op.numero_op}</span>
                                  <Badge variant="outline" className="text-xs bg-green-50 dark:bg-green-900/30 text-green-700 dark:text-green-300 border-green-200 dark:border-green-700">
                                    {formatCurrency(op.saldo_disponible)}
                                  </Badge>
                                </div>
                              </div>
                              <div className="ml-6 text-sm text-slate-600 dark:text-slate-300">
                                <div>{op.beneficiario_nombre}</div>
                                <div className="text-xs text-slate-500 dark:text-slate-400">
                                  Doc: {op.beneficiario_documento} | RP: {op.rp_numero}
                                </div>
                              </div>
                            </CommandItem>
                          ))}
                        </CommandGroup>
                      )}
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
              {errors.op_id && (
                <p className="text-sm text-red-600 mt-1">{errors.op_id.message}</p>
              )}
            </div>

            {/* Datos de la OP seleccionada */}
            {selectedOP && (
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-xs text-muted-foreground">Beneficiario</Label>
                  <p className="font-medium text-pres-text transition-colors">{selectedOP.beneficiario_nombre}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Documento</Label>
                  <p className="font-medium text-pres-text transition-colors">{selectedOP.beneficiario_documento}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">RP Asociado</Label>
                  <p className="font-medium text-pres-text transition-colors">{selectedOP.rp_numero}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Contrato</Label>
                  <p className="font-medium text-pres-text transition-colors">{selectedOP.contrato_numero || 'N/A'}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Valor Total OP</Label>
                  <p className="font-medium text-pres-text transition-colors">{formatCurrency(selectedOP.valor_total)}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Saldo Disponible</Label>
                  <p className="font-medium text-green-600 dark:text-green-400">{formatCurrency(selectedOP.saldo_disponible)}</p>
                </div>
              </div>
            )}
          </div>

          {/* Datos del pago */}
          <div className="space-y-4">
            <h3 className="font-semibold text-sm text-pres-text transition-colors">Datos del Pago</h3>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="valor_pago">Valor a Pagar *</Label>
                <Input
                  id="valor_pago"
                  type="number"
                  step="0.01"
                  {...register('valor_pago')}
                  placeholder="0.00"
                />
                {errors.valor_pago && (
                  <p className="text-sm text-red-600 mt-1">{errors.valor_pago.message}</p>
                )}
                {selectedOP && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Máximo disponible: {formatCurrency(selectedOP.saldo_disponible)}
                  </p>
                )}
              </div>

              <div>
                <Label htmlFor="medio_pago">Medio de Pago *</Label>
                <Controller
                  name="medio_pago"
                  control={control}
                  render={({ field }) => (
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Seleccione medio de pago" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.values(MedioPago).map((medio) => (
                          <SelectItem key={medio} value={medio}>
                            {LABELS_MEDIO_PAGO[medio]}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />
                {errors.medio_pago && (
                  <p className="text-sm text-red-600 mt-1">{errors.medio_pago.message}</p>
                )}
              </div>
            </div>

            <div>
              <Label htmlFor="concepto_pago">Concepto del Pago *</Label>
              <Textarea
                id="concepto_pago"
                {...register('concepto_pago')}
                placeholder="Describa el concepto del pago..."
                rows={3}
              />
              {errors.concepto_pago && (
                <p className="text-sm text-red-600 mt-1">{errors.concepto_pago.message}</p>
              )}
            </div>

            <div>
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                id="observaciones"
                {...register('observaciones')}
                placeholder="Observaciones adicionales (opcional)..."
                rows={2}
              />
            </div>
          </div>

          {/* Información bancaria (condicional) */}
          {mostrarCuentaBancaria && (
            <div className="border rounded-lg p-4 bg-blue-50 dark:bg-blue-900/20 dark:border-blue-800">
              <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Información Bancaria</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="banco">Banco *</Label>
                  <Controller
                    name="banco"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value || ''}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccione el banco" />
                        </SelectTrigger>
                        <SelectContent className="max-h-[300px]">
                          {BANCOS_COLOMBIA.map((banco) => (
                            <SelectItem key={banco} value={banco}>
                              {banco}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.banco && (
                    <p className="text-sm text-red-600 mt-1">{errors.banco.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="tipo_cuenta">Tipo de Cuenta *</Label>
                  <Controller
                    name="tipo_cuenta"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value || ''}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Tipo de cuenta" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="AHORROS">Ahorros</SelectItem>
                          <SelectItem value="CORRIENTE">Corriente</SelectItem>
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.tipo_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.tipo_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cuenta">Número de Cuenta *</Label>
                  <Input
                    id="numero_cuenta"
                    {...register('numero_cuenta')}
                    placeholder="Número de cuenta bancaria"
                  />
                  {errors.numero_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="titular_cuenta">Titular de la Cuenta</Label>
                  <Input
                    id="titular_cuenta"
                    {...register('titular_cuenta')}
                    placeholder="Nombre del titular"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Información de Cheque (condicional) */}
          {mostrarCamposCheque && (
            <div className="border rounded-lg p-4 bg-amber-50 dark:bg-amber-900/20 dark:border-amber-800">
              <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Información del Cheque</h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <Label htmlFor="banco_cheque">Banco *</Label>
                  <Controller
                    name="banco"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value || ''}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccione el banco" />
                        </SelectTrigger>
                        <SelectContent className="max-h-[300px]">
                          {BANCOS_COLOMBIA.map((banco) => (
                            <SelectItem key={banco} value={banco}>
                              {banco}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.banco && (
                    <p className="text-sm text-red-600 mt-1">{errors.banco.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cuenta_cheque">Número de Cuenta *</Label>
                  <Input
                    id="numero_cuenta_cheque"
                    {...register('numero_cuenta')}
                    placeholder="Número de cuenta del cheque"
                  />
                  {errors.numero_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cheque">Número de Cheque *</Label>
                  <Input
                    id="numero_cheque"
                    {...register('numero_cheque')}
                    placeholder="Número del cheque"
                  />
                  {errors.numero_cheque && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cheque.message}</p>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Error general */}
          {crearPPMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                {crearPPMutation.error?.message || 'Error al crear el PP'}
              </AlertDescription>
            </Alert>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={handleClose}
              disabled={isSubmitting}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting || !selectedOP}
              className={cn('bg-gradient-to-r text-white transition-all', pagoColors.gradient)}
            >
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Crear PP
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
