import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Download, Loader2, DollarSign, Briefcase, Shield, PiggyBank } from 'lucide-react';
import { nominaEmpleadoService } from '../services';

interface NominaDetalleModalProps {
  nominaId: number | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};

function LineaDetalle({ label, valor, bold }: { label: string; valor: number; bold?: boolean }) {
  if (valor === 0) return null;
  return (
    <TableRow>
      <TableCell className={bold ? 'font-semibold' : ''}>{label}</TableCell>
      <TableCell className={`text-right ${bold ? 'font-semibold' : ''}`}>
        {formatCurrency(valor)}
      </TableCell>
    </TableRow>
  );
}

export function NominaDetalleModal({ nominaId, open, onOpenChange }: NominaDetalleModalProps) {
  const { data: nomina, isLoading, error } = useQuery({
    queryKey: ['nomina-empleado-detalle', nominaId],
    queryFn: () => nominaEmpleadoService.obtener(nominaId!),
    enabled: open && nominaId !== null,
  });

  const handleDescargarDesprendible = async () => {
    if (!nominaId) return;
    try {
      const blob = await nominaEmpleadoService.descargarDesprendible(nominaId);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `desprendible_${nomina?.empleado_nombre ?? nominaId}.pdf`;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch {
      // silently fail - could add toast here
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <DollarSign className="h-5 w-5" />
            Detalle de Nómina
          </DialogTitle>
          <DialogDescription>
            {nomina ? `${nomina.empleado_nombre} — ${nomina.cargo}` : 'Cargando…'}
          </DialogDescription>
        </DialogHeader>

        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-6 w-6 animate-spin mr-2" />
            Cargando detalle…
          </div>
        )}

        {error && (
          <div className="text-sm text-red-600 bg-red-50 rounded p-3">
            Error al cargar el detalle de nómina.
          </div>
        )}

        {nomina && (
          <div className="space-y-4">
            {/* Header info */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <InfoCard label="Salario Base" value={formatCurrency(nomina.salario_base ?? nomina.salario_basico ?? 0)} />
              <InfoCard label="Días Trabajados" value={String(nomina.dias_trabajados)} />
              <InfoCard label="Neto a Pagar" value={formatCurrency(nomina.neto_pagar)} highlight />
              <InfoCard label="Estado" value={<Badge variant="outline">{nomina.estado}</Badge>} />
            </div>

            <Separator />

            {/* Tabs with breakdown */}
            <Tabs defaultValue="devengados" className="w-full">
              <TabsList className="grid w-full grid-cols-4">
                <TabsTrigger value="devengados" className="text-xs sm:text-sm">
                  <Briefcase className="h-3.5 w-3.5 mr-1 hidden sm:inline" />
                  Devengados
                </TabsTrigger>
                <TabsTrigger value="deducciones" className="text-xs sm:text-sm">
                  <Shield className="h-3.5 w-3.5 mr-1 hidden sm:inline" />
                  Deducciones
                </TabsTrigger>
                <TabsTrigger value="aportes" className="text-xs sm:text-sm">
                  <DollarSign className="h-3.5 w-3.5 mr-1 hidden sm:inline" />
                  Aportes
                </TabsTrigger>
                <TabsTrigger value="provisiones" className="text-xs sm:text-sm">
                  <PiggyBank className="h-3.5 w-3.5 mr-1 hidden sm:inline" />
                  Provisiones
                </TabsTrigger>
              </TabsList>

              {/* Devengados */}
              <TabsContent value="devengados">
                <Card>
                  <CardContent className="pt-4">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Concepto</TableHead>
                          <TableHead className="text-right">Valor</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {nomina.devengados ? (
                          <>
                            <LineaDetalle label="Sueldo" valor={nomina.devengados.sueldo} />
                            <LineaDetalle label="Auxilio de Transporte" valor={nomina.devengados.auxilio_transporte} />
                            <LineaDetalle label="Auxilio de Alimentación" valor={nomina.devengados.auxilio_alimentacion} />
                            <LineaDetalle label="Bonificaciones" valor={nomina.devengados.bonificaciones} />
                            <LineaDetalle label="Comisiones" valor={nomina.devengados.comisiones} />
                            <LineaDetalle label="Viáticos" valor={nomina.devengados.viaticos} />
                            {/* Horas extras */}
                            <LineaDetalle label="Horas Extras Diurnas" valor={nomina.devengados.horas_extras?.diurnas ?? 0} />
                            <LineaDetalle label="Horas Extras Nocturnas" valor={nomina.devengados.horas_extras?.nocturnas ?? 0} />
                            <LineaDetalle label="Horas Extras Diurnas Festivas" valor={nomina.devengados.horas_extras?.diurnas_festivas ?? 0} />
                            <LineaDetalle label="Horas Extras Nocturnas Festivas" valor={nomina.devengados.horas_extras?.nocturnas_festivas ?? 0} />
                            {/* Recargos */}
                            <LineaDetalle label="Recargo Nocturno" valor={nomina.devengados.recargos?.nocturno ?? 0} />
                            <LineaDetalle label="Recargo Nocturno Festivo" valor={nomina.devengados.recargos?.nocturno_festivo ?? 0} />
                            <LineaDetalle label="Recargo Dominical/Festivo" valor={nomina.devengados.recargos?.dominical_festivo ?? 0} />
                            {/* Otros */}
                            <LineaDetalle label="Incapacidades" valor={nomina.devengados.incapacidades} />
                            <LineaDetalle label="Licencias Remuneradas" valor={nomina.devengados.licencias_remuneradas} />
                            <LineaDetalle label="Vacaciones" valor={nomina.devengados.vacaciones} />
                            {/* Primas */}
                            <LineaDetalle label="Prima de Servicios" valor={nomina.devengados.primas?.servicios ?? 0} />
                            <LineaDetalle label="Prima de Navidad" valor={nomina.devengados.primas?.navidad ?? 0} />
                            <LineaDetalle label="Prima Técnica" valor={nomina.devengados.primas?.tecnica ?? 0} />
                            <LineaDetalle label="Prima de Vacaciones" valor={nomina.devengados.primas?.vacaciones ?? 0} />
                            <LineaDetalle label="Otros Devengados" valor={nomina.devengados.otros} />
                            <TableRow><TableCell colSpan={2}><hr className="border-border" /></TableCell></TableRow>
                            <LineaDetalle label="TOTAL DEVENGADOS" valor={nomina.devengados.total} bold />
                          </>
                        ) : (
                          <TableRow>
                            <TableCell colSpan={2} className="text-center text-muted-foreground">
                              Sin desglose disponible — Total: {formatCurrency(nomina.total_devengados ?? nomina.total_devengado ?? 0)}
                            </TableCell>
                          </TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Deducciones */}
              <TabsContent value="deducciones">
                <Card>
                  <CardContent className="pt-4">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Concepto</TableHead>
                          <TableHead className="text-right">Valor</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {nomina.deducciones ? (
                          <>
                            <LineaDetalle label="Salud (4%)" valor={nomina.deducciones.salud} />
                            <LineaDetalle label="Pensión (4%)" valor={nomina.deducciones.pension} />
                            <LineaDetalle label="FSP - Solidaridad" valor={nomina.deducciones.fsp_solidaridad} />
                            <LineaDetalle label="FSP - Subsistencia" valor={nomina.deducciones.fsp_subsistencia} />
                            <LineaDetalle label="Retención en la Fuente" valor={nomina.deducciones.retencion_fuente} />
                            <LineaDetalle label="Aporte Voluntario Pensión" valor={nomina.deducciones.aporte_voluntario_pension} />
                            <LineaDetalle label="Aporte AFC" valor={nomina.deducciones.aporte_afc} />
                            <LineaDetalle label="Libranzas" valor={nomina.deducciones.libranzas} />
                            <LineaDetalle label="Préstamos" valor={nomina.deducciones.prestamos} />
                            <LineaDetalle label="Anticipos" valor={nomina.deducciones.anticipos} />
                            <LineaDetalle label="Embargos" valor={nomina.deducciones.embargos} />
                            <LineaDetalle label="Sindicato" valor={nomina.deducciones.sindicato} />
                            <LineaDetalle label="Cooperativa" valor={nomina.deducciones.cooperativa} />
                            <LineaDetalle label="Fondo de Empleados" valor={nomina.deducciones.fondo_empleados} />
                            <LineaDetalle label="Otras Deducciones" valor={nomina.deducciones.otros} />
                            <TableRow><TableCell colSpan={2}><hr className="border-border" /></TableCell></TableRow>
                            <LineaDetalle label="TOTAL DEDUCCIONES" valor={nomina.deducciones.total} bold />
                          </>
                        ) : (
                          <TableRow>
                            <TableCell colSpan={2} className="text-center text-muted-foreground">
                              Sin desglose disponible — Total: {formatCurrency(nomina.total_deducciones ?? nomina.total_deducido ?? 0)}
                            </TableCell>
                          </TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Aportes Patronales */}
              <TabsContent value="aportes">
                <Card>
                  <CardContent className="pt-4">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Concepto</TableHead>
                          <TableHead className="text-right">Valor</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {nomina.aportes_patronales ? (
                          <>
                            <LineaDetalle label="Salud Patronal (8.5%)" valor={nomina.aportes_patronales.salud} />
                            <LineaDetalle label="Pensión Patronal (12%)" valor={nomina.aportes_patronales.pension} />
                            <LineaDetalle label="ARL" valor={nomina.aportes_patronales.arl} />
                            <LineaDetalle label="Caja de Compensación (4%)" valor={nomina.aportes_patronales.caja_compensacion} />
                            <LineaDetalle label="ICBF (3%)" valor={nomina.aportes_patronales.icbf} />
                            <LineaDetalle label="SENA" valor={nomina.aportes_patronales.sena} />
                            <TableRow><TableCell colSpan={2}><hr className="border-border" /></TableCell></TableRow>
                            <LineaDetalle label="TOTAL APORTES PATRONALES" valor={nomina.aportes_patronales.total} bold />
                          </>
                        ) : (
                          <TableRow>
                            <TableCell colSpan={2} className="text-center text-muted-foreground">
                              Sin desglose disponible
                            </TableCell>
                          </TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Provisiones */}
              <TabsContent value="provisiones">
                <Card>
                  <CardContent className="pt-4">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Concepto</TableHead>
                          <TableHead className="text-right">Valor</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {nomina.provisiones ? (
                          <>
                            <LineaDetalle label="Cesantías" valor={nomina.provisiones.cesantias} />
                            <LineaDetalle label="Intereses sobre Cesantías (12%)" valor={nomina.provisiones.intereses_cesantias} />
                            <LineaDetalle label="Prima de Servicios" valor={nomina.provisiones.prima_servicios} />
                            <LineaDetalle label="Vacaciones" valor={nomina.provisiones.vacaciones} />
                            <LineaDetalle label="Prima de Navidad" valor={nomina.provisiones.prima_navidad} />
                            <TableRow><TableCell colSpan={2}><hr className="border-border" /></TableCell></TableRow>
                            <LineaDetalle label="TOTAL PROVISIONES" valor={nomina.provisiones.total} bold />
                          </>
                        ) : (
                          <TableRow>
                            <TableCell colSpan={2} className="text-center text-muted-foreground">
                              Sin desglose disponible
                            </TableCell>
                          </TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>

            {/* Resumen final */}
            {nomina.resumen && (
              <>
                <Separator />
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">Resumen General</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                      <ResumenItem label="Total Devengados" valor={nomina.resumen.total_devengados} color="text-green-600" />
                      <ResumenItem label="Total Deducciones" valor={nomina.resumen.total_deducciones} color="text-red-600" />
                      <ResumenItem label="Neto a Pagar" valor={nomina.resumen.neto_pagar} color="text-blue-600" bold />
                      <ResumenItem label="Aportes Patronales" valor={nomina.resumen.total_aportes_patronales} />
                      <ResumenItem label="Provisiones" valor={nomina.resumen.total_provisiones} />
                      <ResumenItem label="Costo Total Empleado" valor={nomina.resumen.costo_total_empleado} color="text-purple-600" bold />
                    </div>
                  </CardContent>
                </Card>
              </>
            )}

            {/* Botón descargar desprendible */}
            <div className="flex justify-end">
              <Button variant="outline" onClick={handleDescargarDesprendible}>
                <Download className="h-4 w-4 mr-2" />
                Descargar Desprendible
              </Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

function InfoCard({ label, value, highlight }: { label: string; value: React.ReactNode; highlight?: boolean }) {
  return (
    <div className={`rounded-lg border p-3 ${highlight ? 'bg-primary/5 border-primary/20' : ''}`}>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={`text-sm font-semibold mt-0.5 ${highlight ? 'text-primary' : ''}`}>{value}</p>
    </div>
  );
}

function ResumenItem({ label, valor, color, bold }: { label: string; valor: number; color?: string; bold?: boolean }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={`text-sm ${bold ? 'font-bold' : 'font-medium'} ${color ?? ''}`}>
        {formatCurrency(valor)}
      </p>
    </div>
  );
}
