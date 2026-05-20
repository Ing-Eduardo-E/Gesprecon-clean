/**
 * ResumenNomina - Card con resumen de cálculos de nómina
 * Muestra devengos, deducciones, neto a pagar y provisiones
 */
import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { TrendingUp, TrendingDown, DollarSign, Info } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { cn } from '@/lib/utils'
import type { NominaEmpleado } from '../types/nomina.types'

interface ResumenNominaProps {
  nomina: NominaEmpleado | null
  className?: string
  mostrarProvisiones?: boolean
  mostrarAportesPatronales?: boolean
}

export const ResumenNomina: React.FC<ResumenNominaProps> = ({
  nomina,
  className,
  mostrarProvisiones = true,
  mostrarAportesPatronales = true,
}) => {
  if (!nomina) {
    return (
      <Card className={className}>
        <CardHeader>
          <CardTitle className="text-lg">Resumen de Nómina</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            No hay información de nómina disponible
          </p>
        </CardContent>
      </Card>
    )
  }

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(value)
  }

  const totalProvisiones = mostrarProvisiones
    ? nomina.cesantias + nomina.intereses_cesantias + nomina.prima_servicios + nomina.vacaciones
    : 0

  const totalAportesPatronales = mostrarAportesPatronales
    ? nomina.aporte_salud + nomina.aporte_pension + nomina.aporte_arl + 
      nomina.aporte_caja + nomina.aporte_icbf + nomina.aporte_sena +
      (nomina.aporte_esap || 0) + (nomina.aporte_min_educacion || 0)
    : 0

  const costoTotal = nomina.total_devengado + totalProvisiones + totalAportesPatronales

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="text-lg flex items-center gap-2">
          <DollarSign className="h-5 w-5" />
          Resumen de Nómina
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Devengos */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-green-600" />
              <span className="font-semibold text-green-700">Total Devengado</span>
            </div>
            <span className="font-bold text-green-700">
              {formatCurrency(nomina.total_devengado)}
            </span>
          </div>
          <div className="ml-6 space-y-1 text-sm text-muted-foreground">
            <div className="flex justify-between">
              <span>Salario Básico</span>
              <span>{formatCurrency(nomina.salario_basico)}</span>
            </div>
            {nomina.auxilio_transporte > 0 && (
              <div className="flex justify-between">
                <span>Auxilio de Transporte</span>
                <span>{formatCurrency(nomina.auxilio_transporte)}</span>
              </div>
            )}
            {nomina.horas_extras > 0 && (
              <div className="flex justify-between">
                <span>Horas Extras</span>
                <span>{formatCurrency(nomina.horas_extras)}</span>
              </div>
            )}
            {nomina.recargos > 0 && (
              <div className="flex justify-between">
                <span>Recargos</span>
                <span>{formatCurrency(nomina.recargos)}</span>
              </div>
            )}
            {nomina.comisiones > 0 && (
              <div className="flex justify-between">
                <span>Comisiones</span>
                <span>{formatCurrency(nomina.comisiones)}</span>
              </div>
            )}
            {nomina.bonificaciones > 0 && (
              <div className="flex justify-between">
                <span>Bonificaciones</span>
                <span>{formatCurrency(nomina.bonificaciones)}</span>
              </div>
            )}
            {nomina.otros_devengos > 0 && (
              <div className="flex justify-between">
                <span>Otros Devengos</span>
                <span>{formatCurrency(nomina.otros_devengos)}</span>
              </div>
            )}
          </div>
        </div>

        <Separator />

        {/* Deducciones */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-red-600" />
              <span className="font-semibold text-red-700">Total Deducciones</span>
            </div>
            <span className="font-bold text-red-700">
              -{formatCurrency(nomina.total_deducciones)}
            </span>
          </div>
          <div className="ml-6 space-y-1 text-sm text-muted-foreground">
            {nomina.salud > 0 && (
              <div className="flex justify-between">
                <span>Salud (4%)</span>
                <span>-{formatCurrency(nomina.salud)}</span>
              </div>
            )}
            {nomina.pension > 0 && (
              <div className="flex justify-between">
                <span>Pensión (4%)</span>
                <span>-{formatCurrency(nomina.pension)}</span>
              </div>
            )}
            {nomina.fsp > 0 && (
              <div className="flex justify-between">
                <span>FSP</span>
                <span>-{formatCurrency(nomina.fsp)}</span>
              </div>
            )}
            {nomina.retencion_fuente > 0 && (
              <div className="flex justify-between">
                <span>Retención en la Fuente</span>
                <span>-{formatCurrency(nomina.retencion_fuente)}</span>
              </div>
            )}
            {nomina.libranzas > 0 && (
              <div className="flex justify-between">
                <span>Libranzas</span>
                <span>-{formatCurrency(nomina.libranzas)}</span>
              </div>
            )}
            {nomina.embargos > 0 && (
              <div className="flex justify-between">
                <span>Embargos</span>
                <span>-{formatCurrency(nomina.embargos)}</span>
              </div>
            )}
            {nomina.otras_deducciones > 0 && (
              <div className="flex justify-between">
                <span>Otras Deducciones</span>
                <span>-{formatCurrency(nomina.otras_deducciones)}</span>
              </div>
            )}
          </div>
        </div>

        <Separator className="my-4 border-2" />

        {/* Neto a Pagar */}
        <div className="bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10/20 p-4 rounded-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Badge variant="default" className="bg-nomin-accent-copper">
                Neto a Pagar
              </Badge>
            </div>
            <span className="text-2xl font-bold text-nomina-text">
              {formatCurrency(nomina.neto_pagar)}
            </span>
          </div>
        </div>

        {/* Provisiones */}
        {mostrarProvisiones && totalProvisiones > 0 && (
          <>
            <Separator />
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <Info className="h-4 w-4 text-amber-600" />
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>Provisiones informativas (no se descuentan de la nómina)</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                  <span className="font-semibold text-amber-700">Provisiones (Informativo)</span>
                </div>
                <span className="font-bold text-amber-700">
                  {formatCurrency(totalProvisiones)}
                </span>
              </div>
              <div className="ml-6 space-y-1 text-sm text-muted-foreground">
                <div className="flex justify-between">
                  <span>Cesantías (8.33%)</span>
                  <span>{formatCurrency(nomina.cesantias)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Intereses Cesantías (1%)</span>
                  <span>{formatCurrency(nomina.intereses_cesantias)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Prima de Servicios (8.33%)</span>
                  <span>{formatCurrency(nomina.prima_servicios)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Vacaciones (4.17%)</span>
                  <span>{formatCurrency(nomina.vacaciones)}</span>
                </div>
              </div>
            </div>
          </>
        )}

        {/* Aportes Patronales */}
        {mostrarAportesPatronales && totalAportesPatronales > 0 && (
          <>
            <Separator />
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <Info className="h-4 w-4 text-purple-600" />
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>Aportes a cargo del empleador (no se descuentan de la nómina)</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                  <span className="font-semibold text-purple-700">Aportes Patronales (Informativo)</span>
                </div>
                <span className="font-bold text-purple-700">
                  {formatCurrency(totalAportesPatronales)}
                </span>
              </div>
              <div className="ml-6 space-y-1 text-sm text-muted-foreground">
                <div className="flex justify-between">
                  <span>Salud (8.5%)</span>
                  <span>{formatCurrency(nomina.aporte_salud)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Pensión (12%)</span>
                  <span>{formatCurrency(nomina.aporte_pension)}</span>
                </div>
                <div className="flex justify-between">
                  <span>ARL</span>
                  <span>{formatCurrency(nomina.aporte_arl)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Caja Compensación (4%)</span>
                  <span>{formatCurrency(nomina.aporte_caja)}</span>
                </div>
                <div className="flex justify-between">
                  <span>ICBF (3%)</span>
                  <span>{formatCurrency(nomina.aporte_icbf)}</span>
                </div>
                <div className="flex justify-between">
                  <span>SENA (2%)</span>
                  <span>{formatCurrency(nomina.aporte_sena)}</span>
                </div>
                {(nomina.aporte_esap || 0) > 0 && (
                  <div className="flex justify-between">
                    <span>ESAP (0.5%)</span>
                    <span>{formatCurrency(nomina.aporte_esap)}</span>
                  </div>
                )}
                {(nomina.aporte_min_educacion || 0) > 0 && (
                  <div className="flex justify-between">
                    <span>Min. Educación (1%)</span>
                    <span>{formatCurrency(nomina.aporte_min_educacion)}</span>
                  </div>
                )}
              </div>
            </div>
          </>
        )}

        {/* Costo Total */}
        {(mostrarProvisiones || mostrarAportesPatronales) && (
          <>
            <Separator className="my-4 border-2" />
            <div className="bg-purple-50 dark:bg-purple-950/20 p-4 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Badge variant="default" className="bg-purple-600">
                    Costo Total
                  </Badge>
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <Info className="h-4 w-4 text-muted-foreground" />
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>Neto a Pagar + Provisiones + Aportes Patronales</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                </div>
                <span className="text-2xl font-bold text-purple-700">
                  {formatCurrency(costoTotal)}
                </span>
              </div>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}
