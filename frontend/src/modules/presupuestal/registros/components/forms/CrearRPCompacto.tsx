/**
 * Formulario compacto para creación de RPs (Registros Presupuestales)
 * Incluye clasificación automática de nómina con tooltips explicativos
 */
import { useState } from 'react'
import { getTodayISO } from '@/utils/dateUtils'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import {
  FileText,
  DollarSign,
  Users,
  HelpCircle,
  CheckCircle2,
  X
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Switch } from '@/components/ui/switch'
import { 
  Tooltip, 
  TooltipContent, 
  TooltipProvider, 
  TooltipTrigger 
} from '@/components/ui/tooltip'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'

// Esquema de validación
const rpSchema = z.object({
  numero_rp: z.string().min(1, 'Número de RP requerido'),
  fecha_expedicion: z.string().min(1, 'Fecha de expedición requerida'),
  objeto: z.string().min(10, 'El objeto debe tener al menos 10 caracteres'),
  valor: z.number().positive('El valor debe ser positivo'),
  beneficiario: z.string().min(1, 'Beneficiario requerido'),
  es_nomina: z.boolean(),
  observaciones: z.string().optional(),
  cdp_id: z.string().min(1, 'CDP asociado requerido')
})

type RPFormData = z.infer<typeof rpSchema>

interface CrearRPCompactoProps {
  onSubmit: (data: RPFormData) => void
  onCancel: () => void
  cdpsDisponibles?: Array<{ id: string; numero: string; saldo: number }>
}

// Criterios para determinar si es nómina
const criteriosNomina = {
  esNomina: [
    'Salarios y sueldos',
    'Prestaciones sociales (cesantías, primas, vacaciones)', 
    'Aportes parafiscales y seguridad social',
    'Auxilios (alimentación, transporte, conectividad)',
    'Bonificaciones e incentivos al personal',
    'Capacitación y bienestar del personal',
    'Gastos médicos del personal'
  ],
  noEsNomina: [
    'Servicios generales (mantenimiento, vigilancia, aseo)',
    'Adquisición de bienes y suministros',
    'Servicios públicos (energía, agua, telefonía)', 
    'Arrendamientos de inmuebles o equipos',
    'Inversión en infraestructura'
  ]
}

export function CrearRPCompacto({ onSubmit, onCancel, cdpsDisponibles = [] }: CrearRPCompactoProps) {
  const [mostrarAyuda, setMostrarAyuda] = useState(false)
  
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting }
  } = useForm<RPFormData>({
    resolver: zodResolver(rpSchema),
    defaultValues: {
      es_nomina: false,
      fecha_expedicion: getTodayISO()
    }
  })

  const esNomina = watch('es_nomina')
  const valorRP = watch('valor')

  // Sugerir automáticamente si es nómina basado en el objeto
  const sugerirNomina = (objeto: string) => {
    const objetoLower = objeto.toLowerCase()
    const palabrasNomina = [
      'salario', 'sueldo', 'prestacion', 'cesantia', 'prima', 'vacacion',
      'aporte', 'seguridad social', 'salud', 'pension', 'riesgo', 'auxilio',
      'alimentacion', 'transporte', 'bonificacion', 'incentivo', 'capacitacion',
      'bienestar', 'nomina', 'personal', 'empleado', 'funcionario', 'pasante'
    ]
    
    return palabrasNomina.some(palabra => objetoLower.includes(palabra))
  }

  const handleObjetoChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const objeto = e.target.value
    if (objeto.length > 10 && sugerirNomina(objeto) && !esNomina) {
      setValue('es_nomina', true)
    }
  }

  const handleFormSubmit = (data: RPFormData) => {
    onSubmit(data)
  }

  return (
    <TooltipProvider>
      <Card className="w-full max-w-2xl mx-auto">
        <CardHeader className="pb-4">
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-lg">
              <FileText className="h-5 w-5 text-gesprecon-anakiwa" />
              Crear Registro Presupuestal
            </CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={onCancel}
              className="h-8 w-8 p-0 hover:bg-red-50 hover:border-red-300"
              title="Cerrar formulario"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
        
        <CardContent className="space-y-4">
          <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
            
            {/* Información básica */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="numero_rp">Número RP</Label>
                <Input
                  id="numero_rp"
                  placeholder="RP-2024-001"
                  {...register('numero_rp')}
                  className={errors.numero_rp ? 'border-red-500' : ''}
                />
                {errors.numero_rp && (
                  <span className="text-xs text-red-600">{errors.numero_rp.message}</span>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="fecha_expedicion">Fecha Expedición</Label>
                <Input
                  id="fecha_expedicion"
                  type="date"
                  {...register('fecha_expedicion')}
                  className={errors.fecha_expedicion ? 'border-red-500' : ''}
                />
                {errors.fecha_expedicion && (
                  <span className="text-xs text-red-600">{errors.fecha_expedicion.message}</span>
                )}
              </div>
            </div>

            {/* CDP Asociado */}
            <div className="space-y-2">
              <Label htmlFor="cdp_id">CDP Asociado</Label>
              <Select onValueChange={(value) => setValue('cdp_id', value)}>
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar CDP disponible" />
                </SelectTrigger>
                <SelectContent>
                  {cdpsDisponibles.map((cdp) => (
                    <SelectItem key={cdp.id} value={cdp.id}>
                      <div className="flex items-center justify-between w-full">
                        <span>{cdp.numero}</span>
                        <Badge variant="secondary" className="ml-2">
                          ${cdp.saldo.toLocaleString('es-CO')}
                        </Badge>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.cdp_id && (
                <span className="text-xs text-red-600">{errors.cdp_id.message}</span>
              )}
            </div>

            {/* Objeto del RP */}
            <div className="space-y-2">
              <Label htmlFor="objeto">Objeto del RP</Label>
              <Textarea
                id="objeto"
                placeholder="Describe detalladamente el objeto del registro presupuestal..."
                rows={3}
                {...register('objeto')}
                onChange={handleObjetoChange}
                className={errors.objeto ? 'border-red-500' : ''}
              />
              {errors.objeto && (
                <span className="text-xs text-red-600">{errors.objeto.message}</span>
              )}
            </div>

            {/* Valor y Beneficiario */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="valor">Valor del RP</Label>
                <div className="relative">
                  <DollarSign className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
                  <Input
                    id="valor"
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    className={`pl-9 ${errors.valor ? 'border-red-500' : ''}`}
                    {...register('valor', { valueAsNumber: true })}
                  />
                </div>
                {errors.valor && (
                  <span className="text-xs text-red-600">{errors.valor.message}</span>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="beneficiario">Beneficiario</Label>
                <div className="relative">
                  <Users className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
                  <Input
                    id="beneficiario"
                    placeholder="Nombre del beneficiario"
                    className={`pl-9 ${errors.beneficiario ? 'border-red-500' : ''}`}
                    {...register('beneficiario')}
                  />
                </div>
                {errors.beneficiario && (
                  <span className="text-xs text-red-600">{errors.beneficiario.message}</span>
                )}
              </div>
            </div>

            {/* Clasificación de Nómina */}
            <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Label htmlFor="es_nomina" className="text-sm font-medium">
                    ¿Este RP corresponde a nómina?
                  </Label>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button 
                        type="button"
                        variant="ghost" 
                        size="sm" 
                        className="h-6 w-6 p-0"
                        onClick={() => setMostrarAyuda(!mostrarAyuda)}
                      >
                        <HelpCircle className="h-4 w-4 text-blue-600" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent className="max-w-sm">
                      <p className="text-sm">
                        Incluye salarios, prestaciones sociales, aportes parafiscales, 
                        auxilios, capacitación del personal y todos los gastos 
                        derivados de relaciones laborales.
                      </p>
                    </TooltipContent>
                  </Tooltip>
                </div>
                
                <div className="flex items-center gap-2">
                  <Switch
                    id="es_nomina"
                    checked={esNomina}
                    onCheckedChange={(checked) => setValue('es_nomina', checked)}
                  />
                  {esNomina && (
                    <Badge variant="secondary" className="bg-green-100 text-green-800">
                      <CheckCircle2 className="h-3 w-3 mr-1" />
                      Nómina
                    </Badge>
                  )}
                </div>
              </div>

              {mostrarAyuda && (
                <div className="text-sm space-y-2">
                  <div>
                    <p className="font-medium text-green-700 mb-1">✅ SÍ es nómina:</p>
                    <ul className="list-disc list-inside text-green-600 space-y-0.5">
                      {criteriosNomina.esNomina.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </div>
                  
                  <div>
                    <p className="font-medium text-red-700 mb-1">❌ NO es nómina:</p>
                    <ul className="list-disc list-inside text-red-600 space-y-0.5">
                      {criteriosNomina.noEsNomina.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>

            {/* Observaciones */}
            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones (Opcional)</Label>
              <Textarea
                id="observaciones"
                placeholder="Observaciones adicionales..."
                rows={2}
                {...register('observaciones')}
              />
            </div>

            {/* Resumen */}
            {valorRP > 0 && (
              <div className="p-3 bg-gray-50 rounded-lg border">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-600">Valor total:</span>
                  <span className="font-semibold text-lg">
                    ${valorRP?.toLocaleString('es-CO')} COP
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm mt-1">
                  <span className="text-gray-600">Clasificación:</span>
                  <Badge variant={esNomina ? "default" : "secondary"}>
                    {esNomina ? "Gastos de Nómina" : "Gastos Operacionales"}
                  </Badge>
                </div>
              </div>
            )}

            {/* Botones */}
            <div className="flex gap-2 pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={onCancel}
                className="flex-1"
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                disabled={isSubmitting}
                className="flex-1 bg-gesprecon-anakiwa hover:bg-gesprecon-anakiwa/90"
              >
                {isSubmitting ? 'Creando...' : 'Crear RP'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </TooltipProvider>
  )
}
